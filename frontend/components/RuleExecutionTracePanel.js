import ExpandMoreRoundedIcon from "@mui/icons-material/ExpandMoreRounded";
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Card,
  CardContent,
  Chip,
  Stack,
  Typography,
} from "@mui/material";

export default function RuleExecutionTracePanel({ trace }) {
  if (!trace || trace.length === 0) {
    return null;
  }

  return (
    <Card>
      <CardContent>
        <Accordion disableGutters elevation={0} sx={{ bgcolor: "transparent" }}>
          <AccordionSummary expandIcon={<ExpandMoreRoundedIcon />}>
            <Stack direction="row" spacing={1.2} alignItems="center" sx={{ width: "100%", justifyContent: "space-between" }}>
              <Typography variant="h6" sx={{ fontSize: 18 }}>
                Rule Execution Trace
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {trace.length} rules evaluated
              </Typography>
            </Stack>
          </AccordionSummary>

          <AccordionDetails>
        <Stack spacing={1}>
          {trace.map((entry, index) => (
            <Stack
              key={`${entry.code}-${entry.stage}-${index}`}
              direction="row"
              justifyContent="space-between"
              alignItems="center"
              spacing={1}
              sx={{
                border: "1px solid",
                borderColor: "divider",
                borderRadius: 1.5,
                p: 1,
                bgcolor: "background.default",
              }}
            >
              <div>
                <Typography variant="body2" sx={{ fontWeight: 700 }}>
                  Rule {index + 1}: {entry.name}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {entry.code} • {entry.stage}
                </Typography>
              </div>
              <Chip size="small" sx={statusStyle(entry.status)} label={entry.status} />
            </Stack>
          ))}
        </Stack>
          </AccordionDetails>
        </Accordion>
      </CardContent>
    </Card>
  );
}

function statusStyle(status) {
  if (status === "FAIL") {
    return {
      backgroundColor: "#c62828",
      color: "#fff",
    };
  }

  if (status === "SKIPPED") {
    return {
      backgroundColor: "#f9a825",
      color: "#111",
    };
  }

  return {
    backgroundColor: "#2e7d32",
    color: "#fff",
  };
}
