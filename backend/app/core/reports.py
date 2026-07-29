"""30-day compliance report as PDF.

Uses reportlab (pure-Python, no system libraries) so it works in the slim
Docker image without extra apt packages. Reads from the reporting layer.
"""

import hashlib
import io
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from app.core.audience_profiles import get_audience_profile, normalize_audience
from app.core.rule_engine import _risk_level
from app.core.warehouse import fetch_reporting_records


def _client_display_name(records: List[Dict[str, Any]], client_id: str) -> str:
    return client_id


# Tokenised deposits are pegged 1:1 to their underlying fiat currency, so the
# fiat figure represents the same on-chain amount rather than an FX conversion.
_TOKEN_FIAT_SYMBOL: Dict[str, str] = {
    "GBPT": "\u00a3",
}


def _fiat_amount(amount: Any, token: str | None) -> str | None:
    """Return the pegged fiat representation of a tokenised-deposit amount."""
    symbol = _TOKEN_FIAT_SYMBOL.get((token or "").upper())
    if not symbol or not isinstance(amount, (int, float)):
        return None
    return f"{symbol}{amount:,.2f}"


# Human-readable labels for known rule-evidence keys. Anything not listed here
# is title-cased on the fly so new evidence fields still render sensibly.
_EVIDENCE_LABELS: Dict[str, str] = {
    "hour": "Transaction hour",
    "expected_window": "Expected window",
    "amount": "Amount",
    "balance": "Available balance",
    "threshold": "Threshold",
    "daily_limit": "Daily limit",
    "off_chain_recorded_amount": "Off-chain recorded amount",
    "on_chain_minted_amount": "On-chain minted amount",
    "amount_difference": "Amount difference (unreconciled)",
    "mint_status": "Mint status",
    "receipt_status": "Receipt status",
    "token": "Token",
    "settlement_reference": "Settlement reference",
    "po_reference": "PO reference",
    "reference_type": "Reference type",
    "prior_duplicate_po_count": "Prior duplicate PO count",
    "window_days": "History window (days)",
    "prior_recon_break_count": "Prior reconciliation breaks",
    "ledger_recon_delta": "Ledger reconciliation delta",
    "oracle": "Oracle",
}


def _fmt_evidence_value(value: Any) -> str:
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, float):
        return f"{value:,.2f}"
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value)
    if value is None:
        return "N/A"
    return str(value)


def _dedupe_latest(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep one row per transaction (the most recently ingested).

    The local warehouse appends a new row every time a transaction is
    investigated, so the same hash can appear many times. For a report we only
    want the latest deterministic outcome per transaction.
    """
    latest: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []
    for rec in records:
        key = str(rec.get("transaction_id") or rec.get("tx_hash") or id(rec))
        stamp = str(rec.get("ingested_at") or rec.get("event_time") or "")
        existing = latest.get(key)
        if existing is None:
            latest[key] = rec
            order.append(key)
        else:
            prev_stamp = str(existing.get("ingested_at") or existing.get("event_time") or "")
            if stamp >= prev_stamp:
                latest[key] = rec
    return [latest[k] for k in order]



def fetch_deduped_records(client_id: str, days: int = 30) -> List[Dict[str, Any]]:
    """Fetch the client's reporting records for the period, one row per tx."""
    return _dedupe_latest(fetch_reporting_records(client_id, days))


def _record_score(record: Dict[str, Any]) -> int:
    try:
        return int(record.get("risk_score") or 0)
    except (TypeError, ValueError):
        return 0


def combined_overall_risk(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate the per-transaction Overall Investigation Risk into one score.

    Each warehouse record's ``risk_score`` is already the deterministic Overall
    Investigation Risk for that transaction (transaction + behaviour + customer
    risk, weighted). For a period/portfolio view we surface the worst-case as the
    headline combined score (the compliance-defensible interpretation) and keep
    the average and the level distribution for context.
    """
    scores = [_record_score(r) for r in records]
    count = len(scores)
    if not count:
        return {
            "score": 0,
            "level": _risk_level(0),
            "max_score": 0,
            "avg_score": 0,
            "record_count": 0,
            "distribution": {"immediate": 0, "high": 0, "monitor": 0, "record_only": 0},
        }

    max_score = max(scores)
    avg_score = round(sum(scores) / count)
    distribution = {
        "immediate": sum(1 for s in scores if s >= 70),
        "high": sum(1 for s in scores if 40 <= s < 70),
        "monitor": sum(1 for s in scores if 20 <= s < 40),
        "record_only": sum(1 for s in scores if s < 20),
    }
    return {
        "score": max_score,
        "level": _risk_level(max_score),
        "max_score": max_score,
        "avg_score": avg_score,
        "record_count": count,
        "distribution": distribution,
    }


def aggregate_faults(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Roll up triggered rules across the period into a frequency-ranked list.

    Returns one entry per distinct rule code with how many transactions it fired
    on, its severity, and a representative piece of evidence — the raw material
    for an aggregate narrative about the customer's faults over the period.
    """
    faults: Dict[str, Dict[str, Any]] = {}
    for record in records:
        for rule in record.get("triggered_rules") or []:
            code = str(rule.get("code") or "RULE")
            entry = faults.get(code)
            if entry is None:
                entry = {
                    "code": code,
                    "name": rule.get("name", ""),
                    "severity": rule.get("severity", "UNKNOWN"),
                    "count": 0,
                    "sample_evidence": rule.get("evidence") or {},
                }
                faults[code] = entry
            entry["count"] += 1
            if not entry["sample_evidence"] and rule.get("evidence"):
                entry["sample_evidence"] = rule["evidence"]
    ranked = sorted(faults.values(), key=lambda item: item["count"], reverse=True)
    return ranked



def build_report_pdf(
    client_id: str,
    days: int = 30,
    audience: str | None = None,
    records: List[Dict[str, Any]] | None = None,
    ai_narrative: Dict[str, Any] | None = None,
) -> bytes:
    audience_key = normalize_audience(audience)
    profile = get_audience_profile(audience_key)
    if records is None:
        records = fetch_deduped_records(client_id, days)
    combined = combined_overall_risk(records)

    from reportlab.lib import colors  # type: ignore
    from reportlab.lib.pagesizes import A4  # type: ignore
    from reportlab.lib.styles import getSampleStyleSheet  # type: ignore
    from reportlab.lib.units import mm  # type: ignore
    from reportlab.platypus import (  # type: ignore
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"{profile.get('report_template', {}).get('title', 'Investigation Report')} - {client_id}",
    )
    styles = getSampleStyleSheet()
    story: List[Any] = []

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    period_end_dt = datetime.now(timezone.utc)
    period_start_dt = period_end_dt - timedelta(days=days)
    period_start = period_start_dt.strftime("%Y-%m-%d")
    period_end = period_end_dt.strftime("%Y-%m-%d")
    # Deterministic reference so the same client/period/audience always yields
    # the same submission identifier (reproducible for regulatory audit trails).
    ref_seed = f"{client_id}|{days}|{audience_key}|{period_end}"
    report_reference = "BTI-REG-" + hashlib.sha256(ref_seed.encode()).hexdigest()[:10].upper()
    total = len(records)
    high = sum(1 for r in records if (r.get("risk_score") or 0) >= 70)
    review = sum(1 for r in records if 40 <= (r.get("risk_score") or 0) < 70)
    focus_items = profile.get("report_template", {}).get("focus", [])

    tokens = sorted({str(r.get("token")) for r in records if r.get("token")})
    networks = sorted({str(r.get("network")) for r in records if r.get("network")})
    token_label = ", ".join(tokens) if tokens else "N/A"
    network_label = ", ".join(networks) if networks else "N/A"

    report_title = profile.get("report_template", {}).get("title", "Investigation Report")
    story.append(Paragraph("BlockVision", styles["Title"]))
    story.append(Paragraph(f"{days}-Day Regulatory Audit Report &mdash; {report_title}", styles["Heading2"]))
    story.append(Paragraph("Formatted for regulatory submission", styles["Heading4"]))
    story.append(Spacer(1, 8))

    # --- Regulatory submission metadata block -------------------------------
    submission_rows = [
        ["Report reference", report_reference],
        ["Reporting period", f"{period_start} to {period_end} ({days} days)"],
        ["Client / subject", client_id],
        ["Prepared for", profile.get("label", audience_key)],
        ["Token / network", f"{token_label} / {network_label}"],
        ["Transactions in scope", f"{total}"],
        ["Generated (UTC)", generated],
        ["Submission status", "Final - ready for regulatory submission"],
    ]
    submission_table = Table(submission_rows, colWidths=[46 * mm, 116 * mm])
    submission_table.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#374151")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2ff")),
                ("BACKGROUND", (1, 0), (1, -1), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c7cbd1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ]
        )
    )
    story.append(submission_table)
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "This audit report covers all blockchain transactions investigated for the "
            f"subject over the {days}-day reporting period stated above. Findings are "
            "produced by deterministic, reproducible rule logic and are suitable for "
            "regulatory submission and independent verification.",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 10))


    story.append(Paragraph("Purpose", styles["Heading3"]))
    story.append(Paragraph(profile.get("purpose", ""), styles["Normal"]))
    if focus_items:
        story.append(Spacer(1, 6))
        story.append(Paragraph("Report Focus", styles["Heading3"]))
        for item in focus_items:
            story.append(Paragraph(f"- {item}", styles["Normal"]))
    story.append(Spacer(1, 10))

    story.append(Paragraph("Summary", styles["Heading3"]))
    story.append(Paragraph(f"Transactions analysed: <b>{total}</b>", styles["Normal"]))
    story.append(Paragraph(f"Immediate investigation (score &ge; 70): <b>{high}</b>", styles["Normal"]))
    story.append(Paragraph(f"High review (40&ndash;69): <b>{review}</b>", styles["Normal"]))
    story.append(Spacer(1, 12))

    # --- Combined Overall Investigation Risk --------------------------------
    # Portfolio-level roll-up of the per-transaction Overall Investigation Risk
    # (transaction + behaviour + customer risk). Headline is the worst-case
    # across the period; average and distribution give supporting context.
    dist = combined.get("distribution", {})
    story.append(Paragraph("Combined Overall Investigation Risk", styles["Heading3"]))
    combined_rows = [
        ["Combined risk score (worst-case in period)", f"{combined.get('score', 0)}/100"],
        ["Combined risk level", str(combined.get("level", "N/A"))],
        ["Average transaction risk", f"{combined.get('avg_score', 0)}/100"],
        ["Transactions in scope", f"{combined.get('record_count', 0)}"],
        [
            "Level distribution",
            "Immediate {imm} | High {hi} | Monitor {mon} | Record only {rec}".format(
                imm=dist.get("immediate", 0),
                hi=dist.get("high", 0),
                mon=dist.get("monitor", 0),
                rec=dist.get("record_only", 0),
            ),
        ],
    ]
    combined_table = Table(combined_rows, colWidths=[70 * mm, 92 * mm])
    combined_table.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#374151")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2ff")),
                ("BACKGROUND", (1, 0), (1, -1), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c7cbd1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ]
        )
    )
    story.append(combined_table)
    story.append(
        Paragraph(
            "The combined score is the highest deterministic Overall Investigation "
            "Risk observed across all transactions in the reporting period. Each "
            "transaction score already combines its transaction, behaviour and "
            "customer risk dimensions.",
            styles["Italic"],
        )
    )
    story.append(Spacer(1, 12))

    # --- AI Regulatory Narrative (Gemini, FCA examiner only) ----------------
    if ai_narrative:
        story.append(Paragraph("AI Regulatory Narrative", styles["Heading3"]))
        mode = ai_narrative.get("mode")
        narrative_text = str(ai_narrative.get("text") or "").strip()
        if mode == "gemini_flash" and narrative_text:
            story.append(
                Paragraph(
                    "Generated by "
                    f"{ai_narrative.get('model', 'Gemini')} from the deterministic "
                    "findings above. It interprets — but never overrides — the rules, "
                    "regulations, faults and evidence in this report.",
                    styles["Italic"],
                )
            )
            story.append(Spacer(1, 4))
            for para in narrative_text.split("\n"):
                para = para.strip()
                if not para:
                    story.append(Spacer(1, 4))
                    continue
                # Bold simple markdown headings (lines with no trailing period).
                story.append(Paragraph(para.replace("**", "<b>", 1).replace("**", "</b>", 1), styles["Normal"]))
            story.append(Spacer(1, 8))
        else:
            reason = ai_narrative.get("fallback_reason") or mode or "unavailable"
            story.append(
                Paragraph(
                    f"AI narrative unavailable ({reason}). The deterministic findings "
                    "in this report remain complete and valid.",
                    styles["Italic"],
                )
            )
            story.append(Spacer(1, 8))

    if audience_key == "relationship_manager":
        story.append(Paragraph("Business Summary", styles["Heading3"]))
        story.append(
            Paragraph(
                "This report provides a customer-impact oriented view. Internal control logic and rule-level evidence are intentionally excluded.",
                styles["Normal"],
            )
        )
        story.append(Spacer(1, 8))
    elif audience_key == "internal_auditor":
        story.append(Paragraph("Traceability Notes", styles["Heading3"]))
        story.append(
            Paragraph(
                "Investigation outputs are deterministic and reproducible from the same seeded context. Timestamps are provided to support governance verification.",
                styles["Normal"],
            )
        )
        story.append(Spacer(1, 8))
    elif audience_key == "fca_examiner":
        story.append(Paragraph("Controls Assessment", styles["Heading3"]))
        story.append(
            Paragraph(
                "This report summarizes monitoring outcomes, supporting evidence, and risk-based actions aligned with internal financial crime procedures.",
                styles["Normal"],
            )
        )
        story.append(Spacer(1, 8))

    story.append(Paragraph("Transactions", styles["Heading3"]))
    story.append(Spacer(1, 6))

    if audience_key == "relationship_manager":
        header = ["Transaction", "When", "Amount", "Level", "Summary"]
    else:
        header = ["Transaction", "When", "Method", "Amount", "Score", "Level", "Rules"]
    table_data: List[List[str]] = [header]

    if not records:
        table_data.append(["No records in period", "-", "-", "-", "-"] if audience_key == "relationship_manager" else ["No records in period", "-", "-", "-", "-", "-", "-"])
    else:
        for r in records:
            tx = str(r.get("transaction_id") or r.get("tx_hash") or "")
            tx_short = (tx[:16] + "...") if len(tx) > 19 else tx
            when = str(r.get("event_time") or "")[:19]
            amount = r.get("amount")
            token = r.get("token")
            if isinstance(amount, (int, float)):
                amount_str = f"{amount:,.2f}" + (f" {token}" if token else "")
                fiat = _fiat_amount(amount, token)
                if fiat:
                    amount_str += f" (\u2248 {fiat})"
            else:
                amount_str = "-"
            method = str(r.get("method_signature") or r.get("method") or "-")
            if audience_key == "relationship_manager":
                table_data.append(
                    [
                        tx_short,
                        when,
                        amount_str,
                        str(r.get("risk_level", "")),
                        str(r.get("summary", ""))[:64],
                    ]
                )
            else:
                table_data.append(
                    [
                        tx_short,
                        when,
                        method,
                        amount_str,
                        str(r.get("risk_score", "")),
                        str(r.get("risk_level", "")),
                        str(r.get("rule_count", 0)),
                    ]
                )

    col_widths = [42 * mm, 34 * mm, 26 * mm, 32 * mm, 52 * mm] if audience_key == "relationship_manager" else [34 * mm, 30 * mm, 30 * mm, 28 * mm, 14 * mm, 24 * mm, 12 * mm]
    table = Table(table_data, repeatRows=1, colWidths=col_widths)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                ("TOPPADDING", (0, 0), (-1, 0), 6),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 14))

    # ------------------------------------------------------------------
    # Detailed findings: full hash + per-rule evidence for each transaction.
    # This is what makes the report an investigation artefact rather than a
    # vague summary table. Restricted for the relationship-manager audience.
    # ------------------------------------------------------------------
    if audience_key != "relationship_manager" and records:
        story.append(Paragraph("Detailed Findings", styles["Heading3"]))
        story.append(
            Paragraph(
                "Each transaction below lists its full on-chain hash and the "
                "deterministic evidence behind every triggered rule.",
                styles["Normal"],
            )
        )
        story.append(Spacer(1, 6))

        for r in records:
            full_hash = str(r.get("transaction_id") or r.get("tx_hash") or "N/A")
            when = str(r.get("event_time") or "")[:19] or "N/A"
            amount = r.get("amount")
            token = r.get("token")
            if isinstance(amount, (int, float)):
                amount_str = f"{amount:,.2f}" + (f" {token}" if token else "")
                fiat = _fiat_amount(amount, token)
                if fiat:
                    amount_str += f" (\u2248 {fiat})"
            else:
                amount_str = "N/A"
            method = str(r.get("method_signature") or r.get("method") or "N/A")
            score = r.get("risk_score", "N/A")
            level = r.get("risk_level", "N/A")

            story.append(Paragraph(f"Transaction Hash: <b>{full_hash}</b>", styles["Normal"]))
            story.append(
                Paragraph(
                    f"When: {when} &nbsp;|&nbsp; Amount: {amount_str} &nbsp;|&nbsp; "
                    f"Method: {method} &nbsp;|&nbsp; Risk: {score} ({level})",
                    styles["Normal"],
                )
            )
            if r.get("summary"):
                story.append(Paragraph(f"Summary: {r.get('summary')}", styles["Normal"]))

            rules = r.get("triggered_rules") or []
            if not rules:
                story.append(Paragraph("Triggered rules: none.", styles["Italic"]))
            else:
                for rule in rules:
                    code = rule.get("code", "RULE")
                    name = rule.get("name", "")
                    severity = rule.get("severity", "")
                    rule_score = rule.get("score", 0)
                    story.append(
                        Paragraph(
                            f"<b>{code} — {name}</b> "
                            f"(severity: {severity}, +{rule_score})",
                            styles["Normal"],
                        )
                    )
                    evidence = rule.get("evidence") or {}
                    detail = evidence.get("detail")
                    if detail:
                        story.append(Paragraph(detail, styles["Italic"]))
                    ev_rows = [
                        [
                            _EVIDENCE_LABELS.get(k, k.replace("_", " ").title()),
                            _fmt_evidence_value(v),
                        ]
                        for k, v in evidence.items()
                        if k != "detail"
                    ]
                    if ev_rows:
                        ev_table = Table(ev_rows, colWidths=[62 * mm, 100 * mm])
                        ev_table.setStyle(
                            TableStyle(
                                [
                                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                                    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#374151")),
                                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f3f4f6")),
                                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
                                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                                ]
                            )
                        )
                        story.append(ev_table)
                    story.append(Spacer(1, 4))
            story.append(Spacer(1, 10))

    if audience_key != "relationship_manager":
        settlements = sorted(
            {str(r.get("settlement_reference")) for r in records if r.get("settlement_reference")}
        )
        if settlements:
            story.append(Paragraph("Settlement References", styles["Heading3"]))
            for ref in settlements:
                story.append(Paragraph(f"- {ref}", styles["Normal"]))
            story.append(Spacer(1, 12))

    if audience_key == "compliance_officer":
        story.append(
            Paragraph(
                "Recommendations are aligned to deterministic rule outcomes and UK financial crime investigation controls.",
                styles["Italic"],
            )
        )
    elif audience_key == "relationship_manager":
        story.append(
            Paragraph(
                "Customer engagement recommendations must follow compliance workflow and avoid disclosing confidential monitoring controls.",
                styles["Italic"],
            )
        )
    elif audience_key == "internal_auditor":
        story.append(
            Paragraph(
                "Personal customer details are intentionally minimized in this audit-oriented output.",
                styles["Italic"],
            )
        )
    else:
        story.append(
            Paragraph(
                "This output is evidence-driven and intended for control assessment, not legal adjudication.",
                styles["Italic"],
            )
        )
    story.append(
        Paragraph(
            "Sensitive off-chain fields are encrypted at rest. The blockchain "
            "transaction hash is public and stored in clear for auditability.",
            styles["Italic"],
        )
    )
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            f"End of report {report_reference}. Reporting period {period_start} to "
            f"{period_end}. This document was generated deterministically and is "
            "suitable for regulatory submission.",
            styles["Italic"],
        )
    )

    doc.build(story)
    return buffer.getvalue()
