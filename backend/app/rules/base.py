"""Shared contracts, metadata loading, and helpers for rule plugins."""

from pathlib import Path
from typing import Any, Dict, Optional, Protocol

import yaml


RuleOutput = Dict[str, Any]
RuleMetadata = Dict[str, Any]


class RulePlugin(Protocol):
    """A single deterministic rule that may emit one standard rule output."""

    code: str
    stage: str

    def evaluate(
        self,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
        metadata: RuleMetadata,
    ) -> Optional[RuleOutput]: ...


class RuleMetadataLoader:
    """Loads rule metadata from YAML for each registry evaluation."""

    def __init__(self, config_path: Optional[Path] = None) -> None:
        self._config_path = config_path or Path(__file__).with_name("rules.yaml")

    def load(self) -> Dict[str, RuleMetadata]:
        with self._config_path.open("r", encoding="utf-8") as config_file:
            document = yaml.safe_load(config_file) or {}

        rules = document.get("rules", {})
        if not isinstance(rules, dict):
            raise ValueError("Rule metadata YAML must contain a 'rules' mapping")
        if not all(isinstance(metadata, dict) for metadata in rules.values()):
            raise ValueError("Each rule metadata entry must be a mapping")
        return rules


def rule_output(
    code: str,
    metadata: RuleMetadata,
    evidence: Dict[str, Any],
) -> RuleOutput:
    """Construct the stable rule payload consumed by the API and warehouse."""
    return {
        "code": code,
        "name": metadata["title"],
        "description": metadata.get("description", ""),
        "score": metadata["score"],
        "severity": metadata["severity"],
        "source": metadata["source"],
        "evidence": evidence,
    }
