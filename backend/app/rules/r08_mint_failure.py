"""R-08: flag failed minting for a transaction."""

from typing import Any, Dict, Optional

from app.rules.base import RuleMetadata, RuleOutput, rule_output


class MintFailureRule:
    code = "R-08"
    stage = "base"

    def evaluate(
        self,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
        metadata: RuleMetadata,
    ) -> Optional[RuleOutput]:
        if transaction.get("mint_status") == "failed":
            off_chain_amount = transaction.get("amount")
            onchain = transaction.get("onchain") or {}
            receipt = onchain.get("receipt") or {}
            # A failed mint means the tokens were never minted on the ledger, so
            # the on-chain balance for this operation is 0 while the off-chain
            # book still records the intended amount. That gap is the proof.
            amount_difference = (
                round(float(off_chain_amount), 2)
                if isinstance(off_chain_amount, (int, float))
                else None
            )
            return rule_output(
                self.code,
                metadata,
                {
                    "mint_status": transaction.get("mint_status"),
                    "off_chain_recorded_amount": off_chain_amount,
                    "on_chain_minted_amount": 0,
                    "amount_difference": amount_difference,
                    "token": transaction.get("token"),
                    "settlement_reference": transaction.get("settlement_reference"),
                    "receipt_status": receipt.get("status"),
                    "detail": (
                        "Off-chain ledger recorded this transaction, but the on-chain "
                        "mint operation failed, so no tokens were minted on the "
                        "Hyperledger Fabric ledger. The full amount remains "
                        "unreconciled between the off-chain book and the chain."
                    ),
                },
            )
        return None
