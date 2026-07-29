import { Card, CardContent, Chip, Grid, Stack, Typography } from "@mui/material";

import { riskColor } from "../app/theme";

export default function RiskSummary({ result, audienceProfile }) {
  if (!result) return null;

  const visibility = audienceProfile?.information_visibility || {};
  const terminology = audienceProfile?.terminology || {};

  const txRisk = result.transaction_risk || {
    score: result.risk_score,
    level: result.risk_level,
  };
  const behaviourRisk = result.behaviour_risk || {
    score: 0,
    level: "Record Only",
  };
  const customerRisk = result.customer_risk;
  const reconciliation = result.reconciliation;

  const shouldShowReconciliation = Boolean(visibility.show_reconciliation_detail);

  return (
    <Card sx={{ height: "100%" }}>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 1.2 }}>
          {terminology.risk_summary_title || "Risk Summary"}
        </Typography>

        <Grid container spacing={1.2} sx={{ mb: 1.6 }}>
        <Grid item xs={12} md={4}>
          <ScoreCard
            heading="Transaction Risk"
            hint="This single transaction"
            score={txRisk.score ?? txRisk.risk_score ?? 0}
            level={txRisk.level ?? txRisk.risk_level ?? "Record Only"}
          />
        </Grid>
        <Grid item xs={12} md={4}>
          <ScoreCard
            heading="Behaviour Risk"
            hint="Merged customer history patterns"
            score={behaviourRisk.score ?? behaviourRisk.risk_score ?? 0}
            level={behaviourRisk.level ?? behaviourRisk.risk_level ?? "Record Only"}
          />
        </Grid>
        <Grid item xs={12} md={4}>
          <ScoreCard
            heading="Customer Risk"
            hint="Customer profile and prior incidents"
            score={customerRisk?.score ?? customerRisk?.customer_risk_score ?? 0}
            level={customerRisk?.level ?? customerRisk?.customer_risk_level ?? "Record Only"}
          />
        </Grid>
        </Grid>

        <Grid container spacing={1.2}>
        <Grid item xs={12} sm={6} md={3}>
          <Metric label="Lookup Hash" value={result.lookup_hash} mono />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Metric label="Scenario" value={result.transaction?.scenario_hash || "N/A"} mono />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Metric label="Client" value={result.customer?.client_id || "N/A"} />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Metric
            label="History Window"
            value={
              result.historical_transactions?.history_found
                ? `${result.historical_transactions.tx_count} tx / ${result.historical_transactions.window_days}d`
                : "Not applied"
            }
          />
        </Grid>
        </Grid>

      {reconciliation && shouldShowReconciliation && (
        <Card variant="outlined" sx={{ mt: 1.6, bgcolor: "background.default" }}>
          <CardContent sx={{ p: 1.5, "&:last-child": { pb: 1.5 } }}>
            <Stack direction={{ xs: "column", sm: "row" }} justifyContent="space-between" alignItems={{ sm: "center" }} spacing={1}>
              <Typography variant="body2" sx={{ fontWeight: 700 }}>
                On-chain vs Off-chain Reconciliation
              </Typography>
              <Chip
                size="small"
                sx={badgeStyle(reconciliation.reconciled)}
                label={reconciliation.reconciled ? "MATCHED" : `MISMATCH (${reconciliation.severity})`}
              />
            </Stack>
            <Grid container spacing={1.2} sx={{ mt: 0.2 }}>
            <Grid item xs={12} sm={4}>
                <Metric label="On-chain Total" value={formatAmount(reconciliation.on_chain_total)} />
            </Grid>
            <Grid item xs={12} sm={4}>
                <Metric label="Off-chain Total" value={formatAmount(reconciliation.off_chain_total)} />
            </Grid>
            <Grid item xs={12} sm={4}>
                <Metric label="Delta" value={formatAmount(reconciliation.delta ?? reconciliation.recon_delta)} />
            </Grid>
            </Grid>
          </CardContent>
        </Card>
      )}

      <Typography variant="body2" color="text.secondary" sx={{ mt: 1.5, mb: 0 }}>
        {result.summary}
      </Typography>
      </CardContent>
    </Card>
  );
}

function ScoreCard({ heading, hint, score, level }) {
  const tone = riskColor(level);

  return (
    <Card variant="outlined" sx={{ bgcolor: "background.default", height: "100%" }}>
      <CardContent sx={{ p: 1.4, "&:last-child": { pb: 1.4 } }}>
        <Typography variant="overline" color="text.secondary">
          {heading}
        </Typography>
        <Typography variant="h4" sx={{ mt: 0.2, color: tone }}>
          {score}
        </Typography>
        <Typography variant="body2" sx={{ fontWeight: 700 }}>
          {level}
        </Typography>
        <Typography variant="caption" color="text.secondary">
          {hint}
        </Typography>
      </CardContent>
    </Card>
  );
}

function formatAmount(value) {
  if (value === null || value === undefined) return "N/A";
  const num = Number(value);
  if (Number.isNaN(num)) return String(value);
  return num.toLocaleString(undefined, { maximumFractionDigits: 2 });
}

function badgeStyle(ok) {
  return {
    fontSize: 11,
    fontWeight: 700,
    backgroundColor: ok ? "#2e7d32" : "#c62828",
    color: "#fff",
  };
}

function Metric({ label, value, mono }) {
  return (
    <Card variant="outlined" sx={{ bgcolor: "background.default", height: "100%" }}>
      <CardContent sx={{ p: 1.2, "&:last-child": { pb: 1.2 } }}>
        <Typography variant="caption" color="text.secondary">
          {label}
        </Typography>
        <Typography
          variant="body2"
          sx={{
            mt: 0.5,
            fontWeight: 700,
            fontFamily: mono ? "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" : "inherit",
            wordBreak: mono ? "break-all" : "normal",
          }}
        >
          {value}
        </Typography>
      </CardContent>
    </Card>
  );
}

