import TimelineRoundedIcon from "@mui/icons-material/TimelineRounded";
import { Card, CardContent, Chip, Stack, Typography } from "@mui/material";

export default function InvestigationTimeline({ timeline, audienceProfile }) {
  const items = Array.isArray(timeline) ? timeline : [];
  const terminology = audienceProfile?.terminology || {};
  const visibility = audienceProfile?.information_visibility || {};
  const detailLevel = visibility.evidence_detail_level || "full";

  return (
    <Card>
      <CardContent>
      <Typography variant="h6" sx={{ mb: 1.2 }}>
        {terminology.timeline_title || "Investigation Timeline"}
      </Typography>
      {items.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No timeline events available.
        </Typography>
      ) : (
        <Stack spacing={1}>
          {items.map((item, index) => (
            <Card key={`${item.event || "event"}-${item.timestamp || "na"}-${index}`} variant="outlined" sx={{ bgcolor: "background.default" }}>
              <CardContent sx={{ p: 1.3, "&:last-child": { pb: 1.3 } }}>
                <Stack direction={{ xs: "column", sm: "row" }} justifyContent="space-between" spacing={1}>
                  <Stack direction="row" spacing={0.8} alignItems="center">
                    <TimelineRoundedIcon fontSize="small" color="primary" />
                    <Typography variant="body2" sx={{ fontWeight: 700 }}>
                      {item.event || "event"}
                    </Typography>
                  </Stack>
                  <Chip size="small" label={item.timestamp || "pending"} />
                </Stack>
                <Typography
                  component="pre"
                  sx={{
                    m: 0,
                    mt: 1,
                    p: 1,
                    borderRadius: 1.5,
                    border: "1px solid",
                    borderColor: "divider",
                    bgcolor: "#0a1020",
                    whiteSpace: "pre-wrap",
                    fontSize: 12,
                    lineHeight: 1.35,
                    overflowX: "auto",
                  }}
                >
                  {detailLevel === "full" || detailLevel === "detailed"
                    ? JSON.stringify(item.details || {}, null, 2)
                    : "Detail restricted for this audience profile."}
                </Typography>
              </CardContent>
            </Card>
          ))}
        </Stack>
      )}
      </CardContent>
    </Card>
  );
}
