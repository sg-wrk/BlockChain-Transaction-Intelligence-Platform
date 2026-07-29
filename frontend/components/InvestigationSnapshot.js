import CheckCircleRoundedIcon from "@mui/icons-material/CheckCircleRounded";
import ListRoundedIcon from "@mui/icons-material/ListRounded";
import TrendingUpRoundedIcon from "@mui/icons-material/TrendingUpRounded";
import VerifiedRoundedIcon from "@mui/icons-material/VerifiedRounded";
import { Card, CardContent, Chip, Grid, Stack, Typography } from "@mui/material";

import { recommendationForAudience } from "../app/audience-profile";

export default function InvestigationSnapshot({ result, audience, audienceProfile }) {
  if (!result) return null;

  // Helper: Get risk level color
  const getRiskColor = (level) => {
    if (!level) return "default";
    const normalized = level.toLowerCase();
    if (normalized.includes("immediate") || normalized.includes("critical")) return "error";
    if (normalized.includes("high")) return "warning";
    if (normalized.includes("medium")) return "info";
    return "success";
  };

  // Helper: Get investigation status
  const getInvestigationStatus = () => {
    if (result.requires_deep_investigation) return "Escalated";
    if (result.overall_investigation_risk?.score >= 70) return "Under Review";
    return "Completed";
  };

  // Helper: Get triggered rule codes
  const triggeredRuleCodes = (result.triggered_rules || [])
    .filter((rule) => rule.triggered)
    .map((rule) => rule.code);

  // Helper: Get evidence count
  const evidenceCount = (result.evidence || []).length;

  // Helper: Get recommendation for current audience
  const getRecommendationForAudience = () => {
    const recommendations = result.recommendations || [];
    const audienceRec = recommendationForAudience(recommendations, audience);
    return audienceRec?.action || "Continue Monitoring";
  };

  // Helper: Format timestamp
  const formatTimestamp = () => {
    if (!result.query_timestamp) return "N/A";
    try {
      const date = new Date(result.query_timestamp);
      return date.toLocaleString("en-GB", {
        year: "numeric",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return "N/A";
    }
  };

  const audienceLabel = audienceProfile?.label || audience || "Unknown";

  const overallRisk = result.overall_investigation_risk;
  const riskLevel = overallRisk?.level || "Unknown";
  const riskScore = overallRisk?.score ?? 0;

  return (
    <Card sx={{ borderRadius: 3 }}>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 2.5, fontWeight: 700 }}>
          Investigation Snapshot
        </Typography>

        <Grid container spacing={2}>
          {/* Overall Risk */}
          <Grid item xs={12} sm={6} md={3}>
            <Stack spacing={1}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, textTransform: "uppercase" }}>
                Overall Risk
              </Typography>
              <Stack direction="row" alignItems="center" spacing={1} sx={{ flexWrap: "wrap" }}>
                <Chip
                  label={riskLevel}
                  color={getRiskColor(riskLevel)}
                  size="small"
                  sx={{ fontWeight: 700 }}
                />
                <Typography variant="body2" color="text.secondary">
                  Score: {riskScore}
                </Typography>
              </Stack>
            </Stack>
          </Grid>

          {/* Investigation Status */}
          <Grid item xs={12} sm={6} md={3}>
            <Stack spacing={1}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, textTransform: "uppercase" }}>
                Investigation Status
              </Typography>
              <Chip
                icon={getInvestigationStatus() === "Escalated" ? <TrendingUpRoundedIcon /> : <CheckCircleRoundedIcon />}
                label={getInvestigationStatus()}
                color={getInvestigationStatus() === "Escalated" ? "error" : "success"}
                size="small"
                variant="outlined"
              />
            </Stack>
          </Grid>

          {/* Rules Triggered */}
          <Grid item xs={12} sm={6} md={3}>
            <Stack spacing={1}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, textTransform: "uppercase" }}>
                Rules Triggered
              </Typography>
              {triggeredRuleCodes.length > 0 ? (
                <Stack spacing={0.5}>
                  {triggeredRuleCodes.slice(0, 3).map((code) => (
                    <Typography key={code} variant="body2" sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
                      <CheckCircleRoundedIcon sx={{ fontSize: 16, color: "success.main" }} />
                      {code}
                    </Typography>
                  ))}
                  {triggeredRuleCodes.length > 3 && (
                    <Typography variant="caption" color="text.secondary">
                      +{triggeredRuleCodes.length - 3} more
                    </Typography>
                  )}
                </Stack>
              ) : (
                <Typography variant="body2" color="text.secondary">
                  No rules triggered
                </Typography>
              )}
            </Stack>
          </Grid>

          {/* Evidence Summary */}
          <Grid item xs={12} sm={6} md={3}>
            <Stack spacing={1}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, textTransform: "uppercase" }}>
                Evidence Summary
              </Typography>
              <Chip
                icon={<ListRoundedIcon />}
                label={`${evidenceCount} Item${evidenceCount !== 1 ? "s" : ""}`}
                color={evidenceCount > 0 ? "primary" : "default"}
                size="small"
                variant="outlined"
              />
            </Stack>
          </Grid>

          {/* Recommended Action */}
          <Grid item xs={12} sm={6} md={3}>
            <Stack spacing={1}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, textTransform: "uppercase" }}>
                Recommended Action
              </Typography>
              <Chip
                icon={<VerifiedRoundedIcon />}
                label={getRecommendationForAudience()}
                color="primary"
                size="small"
                variant="filled"
              />
            </Stack>
          </Grid>

          {/* Analysis Timestamp */}
          <Grid item xs={12} sm={6} md={3}>
            <Stack spacing={1}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, textTransform: "uppercase" }}>
                Analysis Timestamp
              </Typography>
              <Typography variant="body2" sx={{ wordBreak: "break-word" }}>
                {formatTimestamp()}
              </Typography>
            </Stack>
          </Grid>

          {/* Audience */}
          <Grid item xs={12} sm={6} md={3}>
            <Stack spacing={1}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, textTransform: "uppercase" }}>
                Audience
              </Typography>
              <Chip label={audienceLabel} size="small" variant="outlined" />
            </Stack>
          </Grid>
        </Grid>
      </CardContent>
    </Card>
  );
}
