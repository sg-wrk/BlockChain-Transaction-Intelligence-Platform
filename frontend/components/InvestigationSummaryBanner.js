import FactCheckRoundedIcon from "@mui/icons-material/FactCheckRounded";
import TaskAltRoundedIcon from "@mui/icons-material/TaskAltRounded";
import { Card, CardContent, Chip, Grid, Stack, Typography } from "@mui/material";

import { riskColor } from "../app/theme";

export default function InvestigationSummaryBanner({ result, narrativeReady, rules, timeline }) {
  if (!result) return null;

  const isComplete = result && (rules?.length > 0 || timeline?.length > 0);
  const investigationStatus = isComplete ? "Complete" : "In Progress";

  // FE-UX3: Use the system's canonical overall_investigation_risk instead of custom mapping
  const overallRisk = result.overall_investigation_risk || {};
  const overallRiskLevel = overallRisk.level || "Record Only";
  const overallRiskScore = overallRisk.score || 0;

  const rulesTriggered = rules?.length || 0;
  const timelineEvents = timeline?.length || 0;
  const evidenceCount = rulesTriggered + timelineEvents;

  const getRecommendedAction = () => {
    switch (overallRiskLevel) {
      case "Immediate Investigation":
        return "Immediate Review Required";
      case "High Review":
        return "Escalate to Investigation";
      case "Medium Review":
        return "Further Analysis Recommended";
      case "Record Only":
        return "Record and Monitor";
      default:
        return "Monitor";
    }
  };

  return (
    <Card>
      <CardContent sx={{ p: { xs: 1.6, md: 2.2 }, "&:last-child": { pb: { xs: 1.6, md: 2.2 } } }}>
        <Stack
          direction={{ xs: "column", md: "row" }}
          justifyContent="space-between"
          alignItems={{ md: "center" }}
          spacing={1.2}
          sx={{ mb: 1.4 }}
        >
          <Stack direction="row" spacing={0.8} alignItems="center">
            <FactCheckRoundedIcon color="primary" />
            <Typography variant="h6" sx={{ fontSize: 19 }}>
              Investigation Summary
            </Typography>
          </Stack>
          <Chip
            icon={<TaskAltRoundedIcon />}
            label={investigationStatus}
            color={investigationStatus === "Complete" ? "success" : "primary"}
          />
        </Stack>

        <Grid container spacing={1.2}>
          <Metric label="Overall Investigation Risk" value={`${overallRiskLevel} (${overallRiskScore})`} valueColor={riskColor(overallRiskLevel)} />
          <Metric label="Rules Triggered" value={String(rulesTriggered)} />
          <Metric label="Evidence Count" value={String(evidenceCount)} />
          <Metric label="Timeline Events" value={String(timelineEvents)} />
          <Metric label="Recommended Action" value={getRecommendedAction()} />
          <Metric
            label="Narrative Ready"
            value={narrativeReady ? "Yes" : "No"}
            valueColor={narrativeReady ? "#2e7d32" : "#90a4ae"}
          />
        </Grid>
      </CardContent>
    </Card>
  );
}

function Metric({ label, value, valueColor }) {
  return (
    <Grid item xs={12} sm={6} md={4} lg={2}>
      <Stack
        spacing={0.3}
        sx={{
          p: 1.1,
          border: "1px solid",
          borderColor: "divider",
          borderRadius: 1.6,
          bgcolor: "background.default",
          height: "100%",
        }}
      >
        <Typography variant="caption" color="text.secondary" sx={{ textTransform: "uppercase", letterSpacing: 0.6 }}>
          {label}
        </Typography>
        <Typography variant="body2" sx={{ fontWeight: 700, color: valueColor || "text.primary" }}>
          {value}
        </Typography>
      </Stack>
    </Grid>
  );
}
