import {
  Card,
  CardContent,
  Chip,
  Stack,
  Typography,
} from "@mui/material";

import { recommendationForAudience } from "../app/audience-profile";

export default function RecommendationsPanel({ result, audience, audienceProfile }) {
  if (!result) return null;

  const recommendations = result.recommendations || [];
  const terminology = audienceProfile?.terminology || {};

  const audienceRec = recommendationForAudience(recommendations, audience);

  if (!recommendations.length) {
    return (
      <Card>
        <CardContent>
          <Typography variant="h6" sx={{ mb: 1 }}>
            {terminology.recommended_action_label || "Recommendations"}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            No recommendations for this investigation.
          </Typography>
        </CardContent>
      </Card>
    );
  }

  const getUrgencyColor = (urgency) => {
    switch (urgency) {
      case "CRITICAL":
        return "#ff4444";
      case "HIGH":
        return "#ff8844";
      case "MEDIUM":
        return "#ffcc44";
      case "LOW":
        return "#12b886";
      default:
        return "#cbe8ff";
    }
  };

  return (
    <Card>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 1.2 }}>
          {terminology.recommended_action_label || "Recommendations"}
        </Typography>

        {audienceRec ? (
          <Card variant="outlined" sx={{ bgcolor: "background.default" }}>
            <CardContent sx={{ p: 1.5, "&:last-child": { pb: 1.5 } }}>
              <Stack direction={{ xs: "column", sm: "row" }} justifyContent="space-between" spacing={1} sx={{ mb: 1 }}>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  {audienceRec.action}
                </Typography>
                <Chip
                  size="small"
                  label={audienceRec.urgency}
                  sx={{
                    bgcolor: getUrgencyColor(audienceRec.urgency),
                    color: "#fff",
                    fontWeight: 700,
                  }}
                />
              </Stack>

              {audienceRec.rationale && (
                <Typography variant="body2" color="text.secondary">
                  <strong>Rationale:</strong> {audienceRec.rationale}
                </Typography>
              )}
            </CardContent>
          </Card>
        ) : (
          <Typography variant="body2" color="text.secondary">
            No recommendation available for {audience}.
          </Typography>
        )}
      </CardContent>
    </Card>
  );
}
