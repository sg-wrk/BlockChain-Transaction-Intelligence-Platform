import ReportGmailerrorredRoundedIcon from "@mui/icons-material/ReportGmailerrorredRounded";
import { Card, CardContent, Chip, Skeleton, Stack, Typography } from "@mui/material";

export default function AnomaliesPanel({ anomalies, loading }) {
  return (
    <Card sx={{ height: "100%" }}>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 1.2 }}>
          Anomalies
        </Typography>

        {loading && (
          <Stack spacing={1}>
            {[1, 2, 3].map((item) => (
              <Skeleton key={item} variant="rounded" height={72} />
            ))}
          </Stack>
        )}

        {!loading && anomalies.length === 0 && (
          <Stack spacing={1} alignItems="flex-start">
            <Chip icon={<ReportGmailerrorredRoundedIcon />} label="No high-risk anomalies" variant="outlined" />
            <Typography variant="body2" color="text.secondary">
              The anomalies endpoint returned no current high-risk candidates.
            </Typography>
          </Stack>
        )}

        {!loading && anomalies.length > 0 && (
          <Stack spacing={1}>
            {anomalies.map((item) => (
              <Card key={item.hash} variant="outlined" sx={{ bgcolor: "background.default" }}>
                <CardContent sx={{ p: 1.2, "&:last-child": { pb: 1.2 } }}>
                  <Stack direction="row" justifyContent="space-between" spacing={1}>
                    <Typography
                      variant="caption"
                      sx={{
                        fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
                        wordBreak: "break-all",
                      }}
                    >
                      {item.hash}
                    </Typography>
                    <Chip size="small" label={item.risk_score} color="error" />
                  </Stack>
                  <Typography variant="body2" sx={{ mt: 0.5, fontWeight: 600 }}>
                    {item.risk_level}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {item.summary}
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
