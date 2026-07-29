"""Registration and ordered evaluation of rule plugins."""

from functools import lru_cache
from typing import Any, Dict, Iterable, List, Optional

from app.rules.base import RuleMetadataLoader, RulePlugin, RuleOutput


class RuleRegistry:
    """An ordered collection of independently deployable deterministic rules."""

    def __init__(
        self,
        rules: Optional[Iterable[RulePlugin]] = None,
        metadata_loader: Optional[RuleMetadataLoader] = None,
    ) -> None:
        self._rules: Dict[str, List[RulePlugin]] = {"base": [], "contextual": []}
        self._metadata_loader = metadata_loader or RuleMetadataLoader()
        for rule in rules or []:
            self.register(rule)

    def register(self, rule: RulePlugin) -> None:
        if rule.stage not in self._rules:
            raise ValueError(f"Unsupported rule stage: {rule.stage}")
        self._rules[rule.stage].append(rule)

    def evaluate_base(self, transaction: Dict[str, Any], client: Dict[str, Any]) -> List[RuleOutput]:
        return self._evaluate("base", transaction, client, None)

    def evaluate_contextual(self, transaction: Dict[str, Any], history: Dict[str, Any]) -> List[RuleOutput]:
        return self._evaluate("contextual", transaction, {}, history)

    def evaluate_base_with_trace(
        self, transaction: Dict[str, Any], client: Dict[str, Any]
    ) -> tuple[List[RuleOutput], List[Dict[str, Any]]]:
        return self._evaluate_with_trace("base", transaction, client, None)

    def evaluate_contextual_with_trace(
        self, transaction: Dict[str, Any], history: Dict[str, Any]
    ) -> tuple[List[RuleOutput], List[Dict[str, Any]]]:
        return self._evaluate_with_trace("contextual", transaction, {}, history)

    def describe_rules(self, stage: Optional[str] = None) -> List[Dict[str, Any]]:
        metadata_by_code = self._metadata_loader.load()
        stages = [stage] if stage else ["base", "contextual"]
        items: List[Dict[str, Any]] = []
        for stage_name in stages:
            for rule in self._rules[stage_name]:
                metadata = metadata_by_code.get(rule.code, {})
                items.append(
                    {
                        "code": rule.code,
                        "name": metadata.get("title", rule.code),
                        "stage": stage_name,
                    }
                )
        return items

    def _evaluate(
        self,
        stage: str,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
    ) -> List[RuleOutput]:
        outputs: List[RuleOutput] = []
        metadata_by_code = self._metadata_loader.load()
        for rule in self._rules[stage]:
            try:
                metadata = metadata_by_code[rule.code]
            except KeyError as error:
                raise ValueError(f"Missing metadata for registered rule {rule.code}") from error
            output = rule.evaluate(transaction, client, history, metadata)
            if output is not None:
                outputs.append(output)
        return outputs

    def _evaluate_with_trace(
        self,
        stage: str,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
    ) -> tuple[List[RuleOutput], List[Dict[str, Any]]]:
        outputs: List[RuleOutput] = []
        trace: List[Dict[str, Any]] = []
        metadata_by_code = self._metadata_loader.load()

        for rule in self._rules[stage]:
            try:
                metadata = metadata_by_code[rule.code]
            except KeyError as error:
                raise ValueError(f"Missing metadata for registered rule {rule.code}") from error

            output = rule.evaluate(transaction, client, history, metadata)
            passed = output is not None
            if passed:
                outputs.append(output)

            trace.append(
                {
                    "code": rule.code,
                    "name": metadata.get("title", rule.code),
                    "stage": stage,
                    "status": "FAIL" if passed else "PASS",
                    "score": int(metadata.get("score", 0)),
                    "severity": metadata.get("severity", "UNKNOWN"),
                    "triggered": passed,
                }
            )

        return outputs, trace


@lru_cache
def get_default_rule_registry() -> RuleRegistry:
    """Return the application rule set in its established response order."""
    from app.rules.r01_off_hours import OffHoursRule
    from app.rules.r02_full_balance import FullBalanceWithdrawalRule
    from app.rules.r03_cycling import MultiTransactionCyclingRule
    from app.rules.r04_reconciliation_break import ReconciliationBreakRule
    from app.rules.r05_unrecognised_oracle import UnrecognisedOracleRule
    from app.rules.r06_near_threshold import NearThresholdDepositRule
    from app.rules.r07_duplicate_po import DuplicatePurchaseOrderRule
    from app.rules.r08_mint_failure import MintFailureRule

    return RuleRegistry(
        [
            OffHoursRule(),
            FullBalanceWithdrawalRule(),
            UnrecognisedOracleRule(),
            NearThresholdDepositRule(),
            MintFailureRule(),
            MultiTransactionCyclingRule(),
            ReconciliationBreakRule(),
            DuplicatePurchaseOrderRule(),
        ]
    )
