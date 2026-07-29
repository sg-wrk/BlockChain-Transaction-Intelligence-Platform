import AutoStoriesRoundedIcon from "@mui/icons-material/AutoStoriesRounded";
import { Box, Card, CardContent, Chip, Skeleton, Stack, Typography } from "@mui/material";
import MarkdownText from "./MarkdownText";

export default function NarrativePanel({ narrativeResponse, loading }) {
  return (
    <Card sx={{ height: "100%" }}>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 1.5 }}>
          Narrative
        </Typography>

        {loading && (
          <Stack spacing={1}>
            <Skeleton variant="text" width="30%" />
            <Skeleton variant="rounded" height={130} />
          </Stack>
        )}

        {!loading && !narrativeResponse && (
          <Stack spacing={1} alignItems="flex-start">
            <Chip icon={<AutoStoriesRoundedIcon />} label="Narrative not generated" variant="outlined" />
            <Typography variant="body2" color="text.secondary">
              Generate a narrative to see audience-specific output.
            </Typography>
          </Stack>
        )}

        {!loading && narrativeResponse && (
          <>
            <Stack direction="row" spacing={1} sx={{ mb: 1.2 }}>
              <Chip size="small" label={`Mode: ${narrativeResponse?.narrative?.mode || "unknown"}`} />
              <Chip size="small" color={narrativeResponse.cached ? "default" : "primary"} label={narrativeResponse.cached ? "Cached" : "Fresh"} />
            </Stack>
            <Box
              sx={{
                p: 1.5,
                borderRadius: 2,
                border: "1px solid",
                borderColor: "divider",
                bgcolor: "background.default",
              }}
            >
              <MarkdownText text={narrativeResponse?.narrative?.text || ""} color="text.primary" />
            </Box>
          </>
        )}
      </CardContent>
    </Card>
  );
}
