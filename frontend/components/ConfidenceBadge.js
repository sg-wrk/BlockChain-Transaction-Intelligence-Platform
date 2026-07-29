import VerifiedRoundedIcon from "@mui/icons-material/VerifiedRounded";
import { Card, CardContent, Chip, Stack, Typography } from "@mui/material";

function countEvidenceItems(rules) {
  if (!Array.isArray(rules)) return 0;

  let total = 0;
  for (const rule of rules) {
    const evidence = rule?.evidence;
    if (evidence && typeof evidence === "object") {
      total += Object.keys(evidence).length;
    }
  }
  return total;
}

function findMissingData(result, rules) {
  const missing = [];

  if (!result?.transaction?.transaction_id) missing.push("transaction_id");
  if (!result?.customer?.client_id) missing.push("client_id");
  if (result?.transaction?.amount === null || result?.transaction?.amount === undefined) missing.push("amount");
  if (!result?.transaction?.datetime) missing.push("datetime");
  if (!result?.transaction?.summary) missing.push("summary");
  if (result?.overall_investigation_risk?.score === null || result?.overall_investigation_risk?.score === undefined) missing.push("risk_score");
  if (!result?.overall_investigation_risk?.level) missing.push("risk_level");

  if (Array.isArray(rules)) {
    rules.forEach((rule, idx) => {
      const evidence = rule?.evidence;
      if (!evidence || typeof evidence !== "object" || Object.keys(evidence).length === 0) {
        missing.push(`rule_${idx + 1}_evidence`);
      }
    });
  }

  return missing;
}

function computeConfidence(ruleCount, evidenceItemCount, missingCount) {
  let score = 0;

  if (ruleCount >= 3) score += 1;
  if (evidenceItemCount >= Math.max(3, ruleCount)) score += 1;
  if (missingCount === 0) score += 1;

  if (score >= 3) return "High";
  if (score === 2) return "Medium";
  return "Low";
}

function badgeStyle(level) {
  if (level === "High") {
    return { bgcolor: "success.main", color: "#fff" };
  }
  if (level === "Medium") {
    return { bgcolor: "warning.main", color: "#111" };
  }
  return { bgcolor: "error.main", color: "#fff" };
}

export default function ConfidenceBadge({ result }) {
  if (!result) return null;

  const rules = Array.isArray(result.triggered_rules) ? result.triggered_rules : [];
  const ruleCount = rules.length;
  const evidenceItemCount = countEvidenceItems(rules);
  const missing = findMissingData(result, rules);
  const missingCount = missing.length;
  const completenessLevel = computeConfidence(ruleCount, evidenceItemCount, missingCount);

  return (
    <Card sx={{ height: "100%" }}>
      <CardContent>
      <Typography variant="h6" sx={{ mb: 1.2 }}>
        Data Completeness
      </Typography>
      <Chip
        icon={<VerifiedRoundedIcon />}
        label={completenessLevel}
        sx={{ ...badgeStyle(completenessLevel), fontWeight: 700, mb: 1.2 }}
      />

      <Typography variant="caption" color="text.secondary" sx={{ display: "block", mb: 1.2 }}>
        Completeness of investigation input data based on rule count, evidence, and required fields.
      </Typography>

      <Typography variant="body2" sx={{ fontWeight: 700, mb: 0.8 }}>
        Based on
      </Typography>
      <Stack spacing={0.8}>
        <Metric value={`${ruleCount} Rules`} />
        <Metric value={`${evidenceItemCount} Evidence Items`} />
        <Metric value={missingCount === 0 ? "No Missing Data" : `${missingCount} Missing Data Points`} />
      </Stack>
      </CardContent>
    </Card>
  );
}

function Metric({ value }) {
  return (
    <Typography
      variant="body2"
      sx={{
        border: "1px solid",
        borderColor: "divider",
        borderRadius: 1.5,
        p: 1,
        bgcolor: "background.default",
        fontWeight: 600,
      }}
    >
      {value}
    </Typography>
  );
}
