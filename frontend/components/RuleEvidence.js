"use client";

import { useState } from "react";
import { Box, Button, Collapse, Stack, Typography } from "@mui/material";
import LaunchRoundedIcon from "@mui/icons-material/LaunchRounded";
import { alpha } from "@mui/material/styles";

// Human-readable labels for known rule-evidence keys. Anything not listed here
// is title-cased on the fly so new evidence fields still render sensibly.
const EVIDENCE_LABELS = {
  hour: "Transaction hour",
  expected_window: "Expected window",
  amount: "Amount",
  balance: "Available balance",
  threshold: "Threshold",
  daily_limit: "Daily limit",
  off_chain_recorded_amount: "Off-chain recorded amount",
  on_chain_minted_amount: "On-chain minted amount",
  amount_difference: "Amount difference (unreconciled)",
  mint_status: "Mint status",
  receipt_status: "Receipt status",
  token: "Token",
  settlement_reference: "Settlement reference",
  po_reference: "PO reference",
  reference_type: "Reference type",
  prior_duplicate_po_count: "Prior duplicate PO count",
  window_days: "History window (days)",
  prior_recon_break_count: "Prior reconciliation breaks",
  ledger_recon_delta: "Ledger reconciliation delta",
  oracle: "Oracle",
};

function labelFor(key) {
  return EVIDENCE_LABELS[key] || key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatValue(value) {
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (Array.isArray(value)) return value.join(", ");
  if (typeof value === "number") return value.toLocaleString(undefined, { maximumFractionDigits: 2 });
  if (value == null) return "N/A";
  return String(value);
}

// Renders the deterministic evidence behind a triggered rule. Replaces the old
// dead "Evidence Link" button with an inline, auditable proof panel. Shows an
// on-chain vs off-chain comparison when the rule carries those amounts (e.g.
// mint failure, reconciliation break).
export default function RuleEvidence({ rule }) {
  const [open, setOpen] = useState(false);
  const evidence = rule?.evidence || {};
  const detail = evidence.detail;
  const entries = Object.entries(evidence).filter(([key]) => key !== "detail");
  const hasEvidence = entries.length > 0 || Boolean(detail);

  const hasChainCompare =
    evidence.off_chain_recorded_amount !== undefined || evidence.on_chain_minted_amount !== undefined;

  if (!hasEvidence) {
    return (
      <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 0.6 }}>
        No structured evidence recorded for this rule.
      </Typography>
    );
  }

  return (
    <Box>
      <Button
        size="small"
        endIcon={<LaunchRoundedIcon />}
        onClick={() => setOpen((prev) => !prev)}
        sx={{ mt: 0.6, px: 0 }}
      >
        {open ? "Hide Evidence" : "View Evidence"}
      </Button>
      <Collapse in={open} unmountOnExit>
        <Box
          sx={{
            mt: 0.8,
            p: 1,
            borderRadius: 2,
            border: "1px solid",
            borderColor: alpha("#88b973", 0.24),
            bgcolor: alpha("#081325", 0.7),
          }}
        >
          {detail && (
            <Typography variant="caption" color="text.secondary" sx={{ display: "block", mb: 1 }}>
              {detail}
            </Typography>
          )}

          {hasChainCompare && (
            <Stack direction="row" spacing={1} sx={{ mb: 1 }}>
              <Box sx={{ flex: 1, p: 0.8, borderRadius: 1.5, border: "1px solid", borderColor: alpha("#e05e5e", 0.4) }}>
                <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                  Off-chain (books)
                </Typography>
                <Typography variant="body2" sx={{ fontWeight: 700 }}>
                  {formatValue(evidence.off_chain_recorded_amount)} {evidence.token || ""}
                </Typography>
              </Box>
              <Box sx={{ flex: 1, p: 0.8, borderRadius: 1.5, border: "1px solid", borderColor: alpha("#4ca36d", 0.4) }}>
                <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                  On-chain (ledger)
                </Typography>
                <Typography variant="body2" sx={{ fontWeight: 700 }}>
                  {formatValue(evidence.on_chain_minted_amount)} {evidence.token || ""}
                </Typography>
              </Box>
            </Stack>
          )}

          <Stack spacing={0.4}>
            {entries.map(([key, value]) => (
              <Stack key={key} direction="row" justifyContent="space-between" spacing={1}>
                <Typography variant="caption" color="text.secondary">
                  {labelFor(key)}
                </Typography>
                <Typography variant="caption" sx={{ fontWeight: 620, maxWidth: "60%", textAlign: "right", wordBreak: "break-word" }}>
                  {formatValue(value)}
                </Typography>
              </Stack>
            ))}
          </Stack>
        </Box>
      </Collapse>
    </Box>
  );
}
