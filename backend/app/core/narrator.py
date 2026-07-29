"""Audience-aware AI narrative generation.

The deterministic rule engine produces the *facts* (risk score, severities,
triggered rules). This module turns those fixed facts into a written narrative
tailored to one of four reader types, without ever changing the numbers.

Design:
  - Prompts are loaded from reusable template files under app/prompts.
    - The user prompt context is formatted into stable named sections.
    - When Gemini is unavailable (or AI is disabled) we fall back to an
    audience-specific template so the four voices still differ meaningfully.
"""

import asyncio
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import google.generativeai as genai

from app.core.audience_profiles import get_audience_profile, normalize_audience


PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts" / "narrator"

USER_TEMPLATE_FILE = "user_payload.template.txt"
# Upper bound for a single Gemini call. Newer "thinking" models (e.g. Gemini 3
# flash/pro previews) can take noticeably longer than 2.x flash, so allow the
# window to be widened via GEMINI_TIMEOUT_SECONDS. The frontend investigation
# timeout is 60s, so keep this comfortably under that.
GEMINI_REQUEST_TIMEOUT_SECONDS = float(os.getenv("GEMINI_TIMEOUT_SECONDS", "40"))
# Output-token budget for a single Gemini call. Newer "thinking" models spend
# part of this budget on internal reasoning before emitting the visible
# narrative, so keep it generous (and overridable) to avoid the response being
# cut off mid-sentence. Truncation is still detected explicitly below.
GEMINI_MAX_OUTPUT_TOKENS = int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "8192"))
logger = logging.getLogger("uvicorn.error")


class GeminiTruncatedError(Exception):
    """Raised when Gemini stops on the token budget (finish_reason=MAX_TOKENS).

    On "thinking" models the internal reasoning is drawn from the same
    max_output_tokens budget as the answer. When that budget is exhausted the
    API returns only a partial narrative that ends mid-sentence. Surfacing this
    as its own error lets callers fall back to the complete deterministic
    narrative instead of rendering a truncated fragment.
    """


@lru_cache(maxsize=None)
def _load_template(filename: str) -> str:
    path = PROMPTS_DIR / filename
    return path.read_text(encoding="utf-8").strip()


def build_system_prompt(audience: str) -> str:
    profile = get_audience_profile(audience)
    try:
        base_prompt = _load_template(profile["system_template"])
        style = ", ".join(profile.get("narrative_style", []))
        refs = profile.get("regulatory_references", [])
        refs_text = ", ".join(refs) if refs else "No regulatory references requested for this audience."
        guardrails = (
            "\n\nUniversal guardrails:\n"
            "- Use only facts available in InvestigationContext.\n"
            "- Clearly separate facts from observations.\n"
            "- Do not invent facts.\n"
            "- Do not assume criminal intent.\n"
            "- Do not predict future behavior.\n"
            "- Do not provide legal conclusions.\n"
            "- Do not recommend account closure.\n"
            "- Do not recommend Suspicious Activity Reports unless explicitly supported by deterministic results in context.\n"
            "- Never speculate; if evidence is missing, state that explicitly."
        )
        profile_block = (
            "\n\nAudience profile:\n"
            f"- Purpose: {profile.get('purpose', '')}\n"
            f"- Narrative style: {style}\n"
            f"- Recommendation style: {profile.get('recommendation_style', '')}\n"
            f"- Regulatory references: {refs_text}"
        )
        return f"{base_prompt}{profile_block}{guardrails}"
    except Exception:
        # Safety fallback when template files are unavailable.
        return (
            "You ONLY explain facts supplied in JSON. Never invent risks. "
            "Never fabricate transactions. If evidence is missing say \"Insufficient evidence.\""
        )


# --- Fact formatting ---------------------------------------------------------
# Tokenised deposits are pegged 1:1 to their underlying fiat currency, so the
# on-chain token amount and its fiat representation share the same number. The
# fiat figure is a *representation* of the same on-chain value, never an FX/
# oracle conversion.
TOKEN_FIAT_SYMBOL = {
    "GBPT": "\u00a3",
}


def _format_amount(amount: Any) -> str:
    try:
        return f"{float(amount):,.0f}"
    except (TypeError, ValueError):
        return str(amount) if amount not in (None, "") else "n/a"


def _fiat_equivalent(amount: Any, token: Optional[str]) -> Optional[str]:
    """Return the pegged fiat representation of a tokenised-deposit amount.

    Example: (499000, "GBPT") -> "\u00a3499,000". Returns None when the token has
    no known 1:1 fiat peg or the amount is not numeric.
    """
    symbol = TOKEN_FIAT_SYMBOL.get((token or "").upper())
    if not symbol:
        return None
    formatted = _format_amount(amount)
    if formatted == "n/a":
        return None
    return f"{symbol}{formatted}"


def _format_token_amount(amount: Any, token: Optional[str]) -> str:
    """Render an on-chain value as tokenised-deposit units with fiat equivalence.

    Example: "499,000 GBPT (\u2248 \u00a3499,000)". No conversion is applied - a
    tokenised deposit is pegged 1:1 to its currency, so the fiat figure simply
    represents the same on-chain amount.
    """
    base = _format_amount(amount)
    if base == "n/a":
        return base
    token_part = f" {token}" if token else ""
    fiat = _fiat_equivalent(amount, token)
    fiat_part = f" (\u2248 {fiat})" if fiat else ""
    return f"{base}{token_part}{fiat_part}"


def _transaction_descriptor(transaction_summary: Dict[str, Any]) -> str:
    """Build a plain-English descriptor of the on-chain action from decoded facts.

    On-chain the value is denominated in tokenised deposits (e.g. GBPT), not raw
    fiat, so the descriptor names the token explicitly and shows the pegged fiat
    figure as a representation.

    Example: "a deposit of 100,000 GBPT tokenised deposits (\u2248 \u00a3100,000)
    on the Hyperledger Fabric network (settlement SET-...)". Falls back
    gracefully when individual fields are missing.
    """
    method = transaction_summary.get("method") or "transaction"
    token = transaction_summary.get("token")
    network = transaction_summary.get("network")
    amount = transaction_summary.get("amount")
    settlement = transaction_summary.get("settlement_reference")
    counterparty = transaction_summary.get("counterparty")

    phrase = f"a {method}"
    if amount not in (None, ""):
        amount_str = _format_amount(amount)
        token_str = f" {token}" if token else ""
        phrase += f" of {amount_str}{token_str} tokenised deposits"
        fiat = _fiat_equivalent(amount, token)
        if fiat:
            phrase += f" (\u2248 {fiat})"
    elif token:
        phrase += f" of {token} tokenised deposits"
    if network:
        phrase += f" on the {network} network"
    if counterparty:
        phrase += f" with counterparty {counterparty}"
    if settlement:
        phrase += f" (settlement {settlement})"
    return phrase


def _evidence_phrase(evidence: Dict[str, Any]) -> str:
    if not evidence:
        return "no additional evidence recorded"
    return ", ".join(f"{key}={value}" for key, value in evidence.items())


def _format_triggered_rules(rules: List[Dict[str, Any]]) -> str:
    if not rules:
        return "- Insufficient evidence."
    lines = []
    for rule in rules:
        lines.append(
            "- {code}: {name} | severity={severity} | score={score}".format(
                code=rule.get("code", "R-??"),
                name=rule.get("name", "Unnamed rule"),
                severity=rule.get("severity", "UNKNOWN"),
                score=rule.get("score", 0),
            )
        )
    return "\n".join(lines)


def _format_evidence(rules: List[Dict[str, Any]]) -> str:
    if not rules:
        return "- Insufficient evidence."
    lines: List[str] = []
    for rule in rules:
        details = rule.get("evidence", {}) or {}
        if not details:
            lines.append(f"- {rule.get('code', 'R-??')}: Insufficient evidence.")
            continue
        lines.append(f"- {rule.get('code', 'R-??')}: {_evidence_phrase(details)}")
    return "\n".join(lines)


def _format_customer_profile(
    customer_summary: Dict[str, Any],
    reconciliation: Dict[str, Any],
) -> str:
    lines: List[str] = []

    customer_risk = customer_summary.get("customer_risk", {}) or {}

    name = customer_summary.get("name")
    if name:
        lines.append(f"- Customer: {name}")
    kyc_status = customer_summary.get("kyc_status")
    if kyc_status:
        lines.append(f"- KYC status: {kyc_status}")
    risk_tier = customer_summary.get("risk_tier")
    if risk_tier:
        lines.append(f"- Risk tier: {risk_tier}")
    segment = customer_summary.get("segment")
    if segment:
        lines.append(f"- Segment: {segment}")
    relationship_manager = customer_summary.get("relationship_manager")
    if relationship_manager:
        lines.append(f"- Relationship manager: {relationship_manager}")
    window = customer_summary.get("expected_window", {}) or {}
    if window.get("start") is not None and window.get("end") is not None:
        lines.append(f"- Expected activity window: {window['start']:02d}:00-{window['end']:02d}:00 UTC")

    customer_score = customer_risk.get("score", customer_risk.get("customer_risk_score"))
    if customer_score is not None:
        lines.append(
            "- Customer risk: {score}/100 ({level})".format(
                score=customer_score,
                level=customer_risk.get("level", customer_risk.get("customer_risk_level", "n/a")),
            )
        )

    if reconciliation:
        recon_severity = reconciliation.get("severity")
        recon_delta = reconciliation.get("recon_delta")
        if recon_severity:
            if recon_delta:
                lines.append(f"- Reconciliation: {recon_severity} (delta={recon_delta})")
            else:
                lines.append(f"- Reconciliation: {recon_severity}")

    if not lines:
        return "- Insufficient evidence."
    return "\n".join(lines)


def _format_previous_incidents(customer_risk: Dict[str, Any], rules: List[Dict[str, Any]]) -> str:
    incident_lines: List[str] = []

    for key in ("tx_count_window", "duplicate_po_count_window", "recon_break_count_window"):
        value = customer_risk.get(key)
        if value not in (None, "", 0):
            incident_lines.append(f"- {key}: {value}")

    for rule in rules:
        details = rule.get("evidence", {}) or {}
        for detail_key, detail_value in details.items():
            if "prior" in str(detail_key) and detail_value not in (None, "", 0):
                incident_lines.append(f"- {rule.get('code', 'R-??')} {detail_key}: {detail_value}")

    if not incident_lines:
        return "- Insufficient evidence."
    return "\n".join(incident_lines)


def build_formatted_context(
    *,
    ai_context: Dict[str, Any],
) -> str:
    transaction_summary = ai_context.get("transaction_summary", {}) or {}
    behaviour_summary = ai_context.get("behaviour_summary", {}) or {}
    customer_summary = ai_context.get("customer_summary", {}) or {}
    rules = ai_context.get("triggered_rules", []) or []
    evidence = ai_context.get("evidence", []) or []
    timeline = ai_context.get("timeline", []) or []
    recommendations = ai_context.get("recommendations", []) or []
    risk_breakdown = ai_context.get("risk_breakdown", {}) or {}

    tx_hash = transaction_summary.get("hash", "unknown")
    summary = transaction_summary.get("summary", "Insufficient evidence.")
    overall = transaction_summary.get("overall_investigation_risk", {}) or {}
    risk_score = overall.get("score", "n/a")
    risk_level = overall.get("level", "Insufficient evidence.")

    customer_risk = customer_summary.get("customer_risk", {}) or {}
    reconciliation = ai_context.get("reconciliation", {}) or {}

    evidence_lines = []
    for item in evidence:
        evidence_lines.append(
            f"- {item.get('rule_code', 'R-??')}: {item.get('field', 'field')}={item.get('observed_value')}"
        )
    timeline_lines = [
        f"- {event.get('timestamp') or 'n/a'} | {event.get('event', 'event')} | {event.get('details', {})}"
        for event in timeline
    ]
    recommendation_lines = [
        f"- {entry.get('audience', 'general')}: {entry.get('action', 'No recommendation')} ({entry.get('urgency', 'N/A')})"
        for entry in recommendations
    ]

    sections = [
        "Transaction Summary",
        f"- Hash: {tx_hash}",
        f"- On-chain action: {_transaction_descriptor(transaction_summary)}",
        f"- Amount (tokenised deposits): {_format_token_amount(transaction_summary.get('amount'), transaction_summary.get('token'))}",
        f"- Method: {transaction_summary.get('method_signature') or transaction_summary.get('method') or 'n/a'}",
        f"- Timestamp: {transaction_summary.get('datetime') or 'n/a'}",
        f"- Summary: {summary or 'Insufficient evidence.'}",
        f"- Risk Level: {risk_level or 'Insufficient evidence.'}",
        "",
        "Risk Score",
        f"- {risk_score}/100",
        "",
        "Triggered Rules",
        _format_triggered_rules(rules),
        "",
        "Evidence",
        "\n".join(evidence_lines) if evidence_lines else _format_evidence(rules),
        "",
        "Timeline",
        "\n".join(timeline_lines) if timeline_lines else "- Insufficient evidence.",
        "",
        "Customer Profile",
        _format_customer_profile(customer_summary, reconciliation),
        "",
        "Behaviour Summary",
        f"- Window: {behaviour_summary.get('window_days', 'n/a')} days",
        f"- Transactions: {behaviour_summary.get('tx_count', 'n/a')}",
        f"- Cycling Count: {behaviour_summary.get('cycling_count', 'n/a')}",
        "",
        "Risk Breakdown",
        f"- Overall: {risk_breakdown.get('overall', {}).get('score', 'n/a')} ({risk_breakdown.get('overall', {}).get('level', 'n/a')})",
        "",
        "Recommendations",
        "\n".join(recommendation_lines) if recommendation_lines else "- Insufficient evidence.",
        "",
        "Previous Incidents",
        _format_previous_incidents(customer_risk, rules),
    ]
    return "\n".join(sections)


def build_prompt(formatted_context: str) -> str:
    template = _load_template(USER_TEMPLATE_FILE)
    return template.replace("{{formatted_context}}", formatted_context)


def _invoke_gemini_sync(*, system_prompt: str, user_prompt: str, model: str, api_key: str) -> str:
    """Blocking Gemini call. Runs inside asyncio.to_thread.

    Forces the REST transport: the default gRPC transport binds its async
    channel to the event loop of the worker thread where it is first created;
    because we run each call inside asyncio.to_thread (a fresh pool worker each
    time), the first request succeeds but every subsequent request hangs forever
    on a completion queue serviced by a dead loop. REST uses plain, thread-safe
    HTTP with no loop affinity.
    """
    genai.configure(api_key=api_key, transport="rest")
    client = genai.GenerativeModel(model_name=model, system_instruction=system_prompt)
    response = client.generate_content(
        user_prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=0.2,  # Keep narrative faithful to facts
            max_output_tokens=GEMINI_MAX_OUTPUT_TOKENS,
            top_p=0.9,
        ),
        # Hard-cap the underlying HTTP call so a slow/unreachable endpoint cannot
        # pin a worker thread beyond the intended window.
        request_options={"timeout": GEMINI_REQUEST_TIMEOUT_SECONDS},
    )
    # Detect a truncated response before reading .text. "Thinking" models can
    # exhaust the output-token budget on internal reasoning and return
    # finish_reason=MAX_TOKENS with a narrative that stops mid-sentence. Treat
    # that as a failure so the caller can fall back to a complete narrative
    # rather than surfacing the fragment to the user.
    candidates = getattr(response, "candidates", None) or []
    if candidates:
        finish_reason = getattr(candidates[0], "finish_reason", None)
        finish_name = getattr(finish_reason, "name", None)
        if finish_name == "MAX_TOKENS" or (isinstance(finish_reason, int) and finish_reason == 2):
            raise GeminiTruncatedError("max_output_tokens")
    return (response.text or "").strip()


async def _run_gemini(*, system_prompt: str, user_prompt: str, model: str, api_key: str) -> str:
    return await asyncio.wait_for(
        asyncio.to_thread(
            _invoke_gemini_sync,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model,
            api_key=api_key,
        ),
        timeout=GEMINI_REQUEST_TIMEOUT_SECONDS,
    )


# --- Audience-specific offline fallback -------------------------------------
def _plain_risk(risk_level: str) -> str:
    return {
        "Immediate Investigation": "a serious concern that needs urgent attention",
        "High Review": "a notable concern our specialist team needs to review",
        "Monitor": "a minor irregularity we are keeping an eye on",
        "Record Only": "routine activity with nothing concerning flagged",
    }.get(risk_level, "an item flagged for review")


def _rule_bullets(rules: List[Dict[str, Any]]) -> str:
    if not rules:
        return "  - No deterministic rule was triggered."
    return "\n".join(
        f"  - {rule.get('code', 'R-??')} {rule.get('name', 'rule')} "
        f"({rule.get('severity', 'UNKNOWN')}): {_evidence_phrase(rule.get('evidence', {}))}"
        for rule in rules
    )


def render_template_narrative(
    *,
    audience: str,
    ai_context: Dict[str, Any],
) -> str:
    """Deterministic, audience-specific narrative used when the LLM is unavailable.
    
    Explains why recommendations were made based on triggered rules and risk assessment.
    Never generates new recommendations; only explains the ones provided by RecommendationEngine.
    """
    transaction_summary = ai_context.get("transaction_summary", {}) or {}
    tx_hash = transaction_summary.get("hash", "unknown")
    summary = transaction_summary.get("summary", "Insufficient evidence.")
    descriptor = _transaction_descriptor(transaction_summary)
    overall = transaction_summary.get("overall_investigation_risk", {}) or {}
    risk_score = overall.get("score", "n/a")
    risk_level = overall.get("level", "Record Only")
    rules = ai_context.get("triggered_rules", []) or []
    recommendations = ai_context.get("recommendations", []) or []
    customer_summary = ai_context.get("customer_summary", {}) or {}
    customer_risk = customer_summary.get("customer_risk", {}) or {}
    reconciliation = ai_context.get("reconciliation", {}) or {}

    audience_key = normalize_audience(audience)
    profile = get_audience_profile(audience_key)
    rule_count = len(rules)
    has_critical = any(rule.get("severity") == "CRITICAL" for rule in rules)
    recon_sev = reconciliation.get("severity", "NONE")
    customer_score = customer_risk.get("score", customer_risk.get("customer_risk_score"))

    # Find the recommendation for this audience
    audience_recommendation = None
    for rec in recommendations:
        if rec.get("audience") == audience_key:
            audience_recommendation = rec
            break

    def block(section_map: Dict[str, str]) -> str:
        return "\n\n".join(f"{heading}\n{body}" for heading, body in section_map.items())

    if audience_key == "relationship_manager":
        impact = (
            "This may require us to pause or query the transaction, which could delay "
            "settlement for the client."
            if risk_level in {"Immediate Investigation", "High Review"}
            else "There is no expected impact on the client's normal service at this stage."
        )

        recommendation_text = (
            f"**{audience_recommendation.get('action')}** (Urgency: {audience_recommendation.get('urgency')})\n"
            f"Rationale: {audience_recommendation.get('rationale', 'See rule analysis above.')}"
            if audience_recommendation
            else "No specific action recommended at this time."
        )

        return block(
            {
                "What this means": (
                    f"Routine monitoring flagged {_plain_risk(risk_level)} on {descriptor} "
                    f"(transaction {tx_hash}). In short: {summary}."
                ),
                "Client impact": impact,
                "Recommendation": recommendation_text,
                "Suggested next step": (
                    "Have a normal servicing conversation to confirm the purpose and expected "
                    "pattern of this payment. Do not suggest the client is under review; simply "
                    "gather context and pass it to compliance."
                ),
            }
        )

    if audience_key == "internal_auditor":
        control_state = (
            "The detective control operated as designed and produced a reproducible result."
            if rule_count
            else "No control exception was raised; the transaction is within tolerance."
        )

        recommendation_text = (
            f"**{audience_recommendation.get('action')}** (Urgency: {audience_recommendation.get('urgency')})\n"
            f"Rationale: {audience_recommendation.get('rationale', 'See rule analysis above.')}"
            if audience_recommendation
            else "Routine monitoring; no escalation required."
        )

        return block(
            {
                "Audit observation": (
                    f"Transaction {tx_hash} ({descriptor}) was scored {risk_score}/100 ({risk_level}) "
                    f"by the automated rule engine, with {rule_count} control exception(s) recorded."
                ),
                "Evidence and control mapping": _rule_bullets(rules)
                + (
                    f"\n  - Ledger reconciliation control: {recon_sev}."
                    if recon_sev != "NONE"
                    else ""
                ),
                "Verification notes": (
                    f"{control_state} The score is the deterministic sum of the rule weights above "
                    "and can be re-derived from the same inputs."
                ),
                "Recommended action": recommendation_text,
            }
        )

    if audience_key == "fca_examiner":
        exposure = (
            "Controls identified elevated activity requiring internal financial crime escalation review."
            if has_critical or risk_level == "Immediate Investigation"
            else "Control outcomes remain within the monitored risk appetite at this stage."
        )

        recommendation_text = (
            f"**{audience_recommendation.get('action')}** (Urgency: {audience_recommendation.get('urgency')})\n"
            f"Rationale: {audience_recommendation.get('rationale', 'See rule analysis above.')}"
            if audience_recommendation
            else "Routine monitoring."
        )

        return block(
            {
                "Regulatory summary": (
                    f"Transaction {tx_hash} ({descriptor}) scored {risk_score}/100 ({risk_level}). {exposure}"
                ),
                "Systems and controls assessment": (
                    f"The firm's automated surveillance triggered {rule_count} control(s), "
                    "evidencing that SYSC monitoring detected the activity:\n" + _rule_bullets(rules)
                ),
                "Recommended action": recommendation_text,
                "Regulatory considerations": (
                    "Retain the evidence trail to demonstrate the adequacy of the firm's controls."
                ),
            }
        )

    # Default: compliance_officer
    customer_note = (
        f" The client's rolling behaviour risk is {customer_score}/100."
        if customer_score is not None
        else ""
    )

    recommendation_text = (
        f"**{audience_recommendation.get('action')}** (Urgency: {audience_recommendation.get('urgency')})\n"
        f"Rationale: {audience_recommendation.get('rationale', 'See rule analysis above.')}"
        if audience_recommendation
        else "No specific action recommended at this time."
    )

    what_to_verify = [
        "- Confirm customer due-diligence profile is current (KYC/CDD status, expected activity pattern and rationale for this payment).",
        "- Validate source-of-funds/source-of-wealth context against the observed amount, method and counterparty.",
        "- Reconcile payment details with settlement/oracle references and investigate any reconciliation delta.",
        "- Check prior incidents in the review window for repeat control triggers or escalation patterns.",
    ]
    if recon_sev and recon_sev != "NONE":
        what_to_verify.append(f"- Prioritise reconciliation break review (current severity: {recon_sev}).")

    return block(
        {
            "Assessment": (
                f"Transaction {tx_hash} ({descriptor}) scored {risk_score}/100 ({risk_level}) with "
                f"{rule_count} rule(s) triggered{' including a CRITICAL breach' if has_critical else ''}."
            ),
            "What happened": f"{summary}.{customer_note}",
            "Key findings": _rule_bullets(rules),
            "What to verify": "\n".join(what_to_verify),
            "Recommended action": recommendation_text,
        }
    )


# --- Public entry point ------------------------------------------------------
async def generate_narrative(
    *,
    ai_mode: str,
    gemini_api_key: str,
    audience: str,
    ai_context: Dict[str, Any],
    model: str = "gemini-flash-latest",
) -> Dict[str, Any]:
    """Generate an audience-specific narrative using the configured Gemini model.

    Behaviour:
      - AI OFF (provider not selected or no API key): return the deterministic
        audience template (mode="template_fallback"). This is the guardrail path.
      - AI ON and Gemini succeeds: return the LLM narrative (mode="gemini_flash").
      - AI ON but Gemini is unreachable/times out/returns nothing: return an
        explicit failure (mode="error", error=True). We do NOT silently fall back
        to the template, so operators can see AI is not actually running.
    """
    audience_key = normalize_audience(audience)

    def _result(
        text: str,
        mode: str,
        fallback_reason: str | None = None,
        error: bool = False,
    ) -> Dict[str, Any]:
        profile_dict = get_audience_profile(audience_key)
        return {
            "audience": audience_key,
            "audience_label": profile_dict["label"],
            "audience_profile": profile_dict,
            "text": text.strip(),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "mode": mode,
            "fallback_reason": fallback_reason,
            "error": error,
        }

    def _error_result(reason: str) -> Dict[str, Any]:
        """Explicit failure when AI is ON but the provider cannot be used.

        When Gemini is enabled we do NOT silently degrade to the deterministic
        template. A provider outage/timeout/auth error must surface as a failure
        so operators can see AI is not actually running.
        """
        message = (
            f"AI narrative generation failed ({reason}). The {model} provider could not be "
            "reached or did not return a valid response. The deterministic risk assessment, "
            "rules and evidence shown elsewhere remain valid. Retry the investigation, or turn "
            "AI off to fall back to the deterministic summary."
        )
        return _result(message, "error", fallback_reason=reason, error=True)

    # Deterministic template is ONLY used when AI is intentionally OFF (provider
    # not selected or no API key configured). This is the guardrail path.
    if ai_mode != "gemini_flash" or not gemini_api_key:
        reason = "ai_disabled" if ai_mode != "gemini_flash" else "missing_api_key"
        logger.info(
            "narrator.fallback reason=%s audience=%s ai_mode=%s",
            reason,
            audience_key,
            ai_mode,
        )
        fallback_text = render_template_narrative(
            audience=audience_key,
            ai_context=ai_context,
        )
        return _result(fallback_text, "template_fallback", fallback_reason=reason)

    # Use the configured Gemini model for narrative generation
    logger.info("narrator.gemini_attempt model=%s audience=%s", model, audience_key)
    formatted_context = build_formatted_context(ai_context=ai_context)
    system_prompt = build_system_prompt(audience_key)
    user_prompt = build_prompt(formatted_context)

    try:
        content = await _run_gemini(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model,
            api_key=gemini_api_key,
        )
        if not content:
            logger.warning("narrator.error reason=empty_gemini_response audience=%s", audience_key)
            return _error_result("empty_gemini_response")

        logger.info("narrator.gemini_success model=%s audience=%s", model, audience_key)
        return _result(content, "gemini_flash")

    except GeminiTruncatedError:
        # The model exhausted its output-token budget (typically on internal
        # "thinking") and returned only a partial narrative. Rendering a
        # mid-sentence fragment is worse than a complete, fact-grounded
        # narrative, so fall back to the deterministic template instead.
        logger.warning(
            "narrator.truncated audience=%s model=%s falling_back=template",
            audience_key,
            model,
        )
        fallback_text = render_template_narrative(
            audience=audience_key,
            ai_context=ai_context,
        )
        return _result(fallback_text, "template_fallback", fallback_reason="gemini_truncated")

    except TimeoutError:
        # Gemini request timed out; AI is ON so surface a failure, do not degrade.
        logger.warning("narrator.error reason=gemini_timeout audience=%s timeout_seconds=%s", audience_key, GEMINI_REQUEST_TIMEOUT_SECONDS)
        return _error_result("gemini_timeout")
    except Exception:
        # Gemini failed (auth/unreachable/etc); AI is ON so surface a failure.
        logger.exception("narrator.error reason=gemini_exception audience=%s", audience_key)
        return _error_result("gemini_exception")


# --- Aggregate / period narrative (Gemini-only) ------------------------------
def build_aggregate_context(
    *,
    client_id: str,
    scope_label: str,
    combined_risk: Dict[str, Any],
    faults: List[Dict[str, Any]],
    records: List[Dict[str, Any]],
) -> str:
    """Format a period-level (multi-transaction) context for the LLM.

    Unlike the single-transaction context, this summarises a customer's whole
    reporting window: the combined risk, the distribution of outcomes and the
    recurring faults with representative evidence.
    """
    dist = combined_risk.get("distribution", {}) or {}

    def classify_tx_type(record: Dict[str, Any]) -> str:
        summary = str(record.get("summary") or "").lower()
        rule_names = " ".join(str((rule or {}).get("name", "")) for rule in (record.get("triggered_rules") or []))
        text = f"{summary} {rule_names}".lower()
        if "withdraw" in text:
            return "Withdrawal"
        if "deposit" in text:
            return "Deposit"
        if "mint" in text:
            return "Minting"
        if "recon" in text or "oracle" in text:
            return "Reconciliation"
        if "duplicate" in text or "po" in text:
            return "Reference anomaly"
        if "off-hours" in text or "off hours" in text:
            return "Off-hours activity"
        return "Other"

    tx_types = Counter(classify_tx_type(record) for record in records)
    tx_type_lines = [f"- {kind}: {count}" for kind, count in tx_types.most_common(6)]

    severity_counter = Counter(str((fault or {}).get("severity") or "UNKNOWN").upper() for fault in faults)
    severity_lines = [f"- {sev}: {count}" for sev, count in severity_counter.items()]

    scores = [int(record.get("risk_score") or 0) for record in records]
    tx_count = max(1, len(scores))
    high_or_above = sum(1 for score in scores if score >= 40)
    immediate = sum(1 for score in scores if score >= 70)
    high_rate = round((high_or_above / tx_count) * 100)
    immediate_rate = round((immediate / tx_count) * 100)
    fault_lines: List[str] = []
    for fault in faults[:12]:
        fault_lines.append(
            "- {code}: {name} | severity={severity} | occurred in {count} transaction(s) | "
            "example evidence: {evidence}".format(
                code=fault.get("code", "RULE"),
                name=fault.get("name", ""),
                severity=fault.get("severity", "UNKNOWN"),
                count=fault.get("count", 0),
                evidence=_evidence_phrase(fault.get("sample_evidence", {})),
            )
        )

    top_tx_lines: List[str] = []
    ranked = sorted(records, key=lambda r: (r.get("risk_score") or 0), reverse=True)
    for record in ranked[:8]:
        top_tx_lines.append(
            "- {hash} | when={when} | amount={amount} | score={score} ({level}) | "
            "summary={summary}".format(
                hash=str(record.get("transaction_id") or record.get("tx_hash") or "unknown"),
                when=str(record.get("event_time") or record.get("timestamp") or "n/a")[:19],
                amount=_format_token_amount(record.get("amount"), record.get("token")),
                score=record.get("risk_score", "n/a"),
                level=record.get("risk_level", "n/a"),
                summary=str(record.get("summary") or "")[:120],
            )
        )

    sections = [
        f"Scope: {scope_label}",
        f"Customer / subject: {client_id}",
        "",
        "Combined Overall Investigation Risk (period)",
        f"- Combined score (worst-case in period): {combined_risk.get('score', 0)}/100 "
        f"({combined_risk.get('level', 'n/a')})",
        f"- Average transaction risk: {combined_risk.get('avg_score', 0)}/100",
        f"- Transactions in scope: {combined_risk.get('record_count', 0)}",
        "- Level distribution: Immediate {imm} | High {hi} | Monitor {mon} | Record only {rec}".format(
            imm=dist.get("immediate", 0),
            hi=dist.get("high", 0),
            mon=dist.get("monitor", 0),
            rec=dist.get("record_only", 0),
        ),
        f"- High-or-above risk incidence (>=40): {high_or_above}/{tx_count} ({high_rate}%)",
        f"- Immediate risk incidence (>=70): {immediate}/{tx_count} ({immediate_rate}%)",
        "",
        "Transaction Type Profile",
        "\n".join(tx_type_lines) if tx_type_lines else "- Insufficient evidence.",
        "",
        "Rule Engine Signal Summary",
        "\n".join(severity_lines) if severity_lines else "- Insufficient evidence.",
        "",
        "Recurring Faults (rules triggered across the period)",
        "\n".join(fault_lines) if fault_lines else "- Insufficient evidence.",
        "",
        "Highest-Risk Transactions",
        "\n".join(top_tx_lines) if top_tx_lines else "- Insufficient evidence.",
    ]
    return "\n".join(sections)


async def generate_aggregate_narrative(
    *,
    ai_mode: str,
    gemini_api_key: str,
    audience: str,
    client_id: str,
    scope_label: str,
    combined_risk: Dict[str, Any],
    faults: List[Dict[str, Any]],
    records: List[Dict[str, Any]],
    model: str = "gemini-flash-latest",
) -> Dict[str, Any]:
    """Generate an audience-specific narrative for a whole reporting period.

    This path is **Gemini-only**: there is no deterministic template fallback.
      - AI OFF: mode="disabled", text=None.
      - AI ON + success: mode="gemini_flash".
      - AI ON + provider failure: mode="error".
    """
    audience_key = normalize_audience(audience)

    def _recommended_action_hint() -> str:
        score = int(combined_risk.get("score") or 0)
        if audience_key == "relationship_manager":
            if score >= 70:
                return "Await Compliance Review"
            if score >= 40:
                return "Customer Contact Recommended"
            return "Monitor Future Activity"
        if audience_key == "internal_auditor":
            if score >= 70:
                return "Verify Escalation Governance"
            if score >= 40:
                return "Validate Evidence Traceability"
            return "Confirm Ongoing Monitoring Controls"
        if audience_key == "fca_examiner":
            if score >= 70:
                return "Escalate to Financial Crime Team"
            if score >= 40:
                return "Enhanced Due Diligence Review"
            return "Continue Ongoing Monitoring"
        # compliance_officer
        if score >= 70:
            return "Escalate to Financial Crime Team"
        if score >= 40:
            return "Enhanced Due Diligence"
        return "Continue Monitoring"

    def _structured_period_brief() -> str:
        dist = combined_risk.get("distribution", {}) or {}
        fault_lines = []
        for fault in faults[:5]:
            fault_lines.append(
                "- {code} ({severity}) occurred in {count} transaction(s).".format(
                    code=fault.get("code", "RULE"),
                    severity=fault.get("severity", "UNKNOWN"),
                    count=fault.get("count", 0),
                )
            )
        top_lines = []
        for record in sorted(records, key=lambda r: (r.get("risk_score") or 0), reverse=True)[:3]:
            top_lines.append(
                "- {hash}: score {score}/100 ({level}) | {summary}".format(
                    hash=record.get("transaction_id") or record.get("tx_hash") or "unknown",
                    score=record.get("risk_score", "n/a"),
                    level=record.get("risk_level", "n/a"),
                    summary=str(record.get("summary") or "Insufficient evidence."),
                )
            )

        return (
            "Period risk assessment\n"
            f"- Combined overall risk score: {combined_risk.get('score', 0)}/100 ({combined_risk.get('level', 'n/a')}).\n"
            f"- Average transaction risk: {combined_risk.get('avg_score', 0)}/100 across {combined_risk.get('record_count', 0)} transactions.\n"
            "- Distribution: Immediate {imm}, High {hi}, Monitor {mon}, Record only {rec}.\n\n"
            "Transaction behaviour pattern\n"
            "- Behaviour analysis is based on transaction summaries, repeated fault patterns and risk distribution over the selected window.\n"
            "- Highest-risk transaction examples:\n"
            f"{chr(10).join(top_lines) if top_lines else '- Insufficient evidence.'}\n\n"
            "Rule engine findings\n"
            f"{chr(10).join(fault_lines) if fault_lines else '- No recurring deterministic faults were found in this window.'}\n\n"
            "Overall risk interpretation\n"
            "- The period-level view reflects recurring deterministic control breaches and their concentration across the customer activity window.\n"
            "- Treat this as an aggregate risk-behaviour signal for review prioritisation.\n\n"
            "Recommended action\n"
            f"- { _recommended_action_hint() } (audience-aligned baseline action from period risk and fault concentration)."
        ).format(
            imm=dist.get("immediate", 0),
            hi=dist.get("high", 0),
            mon=dist.get("monitor", 0),
            rec=dist.get("record_only", 0),
        )

    def _normalize_period_narrative(text: str) -> str:
        required = [
            "period risk assessment",
            "transaction behaviour pattern",
            "rule engine findings",
            "overall risk interpretation",
            "recommended action",
        ]
        lower = text.lower()
        if all(heading in lower for heading in required):
            return text.strip()
        # If model output is too generic, prepend a deterministic structured
        # scaffold so the narrative remains clear and evidence-grounded.
        return _structured_period_brief() + "\n\nAI interpretation\n" + text.strip()

    def _error_with_structured_fallback(reason: str) -> Dict[str, Any]:
        text = (
            _structured_period_brief()
            + "\n\nAI provider status\n"
            + f"- Gemini response unavailable ({reason}). This structured period narrative is generated from deterministic rule-engine and risk data for continuity."
        )
        return _meta(text, "error", fallback_reason=reason, error=True)

    def _meta(text: str | None, mode: str, fallback_reason: str | None = None, error: bool = False):
        profile_dict = get_audience_profile(audience_key)
        return {
            "audience": audience_key,
            "audience_label": profile_dict["label"],
            "scope": scope_label,
            "text": (text or "").strip() or None,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "mode": mode,
            "model": model if mode == "gemini_flash" else None,
            "fallback_reason": fallback_reason,
            "error": error,
        }

    if ai_mode != "gemini_flash" or not gemini_api_key:
        reason = "ai_disabled" if ai_mode != "gemini_flash" else "missing_api_key"
        return _meta(None, "disabled", fallback_reason=reason)

    formatted_context = build_aggregate_context(
        client_id=client_id,
        scope_label=scope_label,
        combined_risk=combined_risk,
        faults=faults,
        records=records,
    )
    system_prompt = build_system_prompt(audience_key) + (
        "\n\nThis is a PERIOD-LEVEL review covering MULTIPLE transactions for one "
        "customer, not a single transaction. Assess the customer's overall conduct "
        "and behaviour across the window: the combined risk, recurring faults and "
        "the pattern of evidence. Keep the same fault -> what to check -> what to "
        "recommend structure, but apply it to the whole period.\n\n"
        "You MUST output these exact headings in this order:\n"
        "- Period risk assessment\n"
        "- Transaction behaviour pattern\n"
        "- Rule engine findings\n"
        "- Overall risk interpretation\n"
        "- Recommended action\n"
        "Under these headings, include specific numbers from context: combined score, "
        "average score, transaction count, risk-level distribution, and recurring rule codes/counts."
    )
    user_prompt = build_prompt(formatted_context)

    logger.info("narrator.aggregate_attempt model=%s audience=%s client=%s", model, audience_key, client_id)
    try:
        content = await _run_gemini(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model,
            api_key=gemini_api_key,
        )
        if not content:
            logger.warning("narrator.aggregate_error reason=empty_gemini_response audience=%s", audience_key)
            return _error_with_structured_fallback("empty_gemini_response")
        logger.info("narrator.aggregate_success model=%s audience=%s", model, audience_key)
        return _meta(_normalize_period_narrative(content), "gemini_flash")
    except GeminiTruncatedError:
        # Output-token budget exhausted mid-narrative; the structured fallback
        # gives a complete, deterministic period brief instead of a fragment.
        logger.warning("narrator.aggregate_error reason=gemini_truncated audience=%s", audience_key)
        return _error_with_structured_fallback("gemini_truncated")
    except TimeoutError:
        logger.warning("narrator.aggregate_error reason=gemini_timeout audience=%s", audience_key)
        return _error_with_structured_fallback("gemini_timeout")
    except Exception:
        logger.exception("narrator.aggregate_error reason=gemini_exception audience=%s", audience_key)
        return _error_with_structured_fallback("gemini_exception")
