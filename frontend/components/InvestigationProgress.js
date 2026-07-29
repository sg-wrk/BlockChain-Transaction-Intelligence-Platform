import CheckCircleRoundedIcon from "@mui/icons-material/CheckCircleRounded";
import ErrorOutlineRoundedIcon from "@mui/icons-material/ErrorOutlineRounded";
import HourglassTopRoundedIcon from "@mui/icons-material/HourglassTopRounded";
import RadioButtonUncheckedRoundedIcon from "@mui/icons-material/RadioButtonUncheckedRounded";
import {
  Box,
  Card,
  CardContent,
  Chip,
  Fade,
  LinearProgress,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Typography,
} from "@mui/material";

const STEP_LABELS = {
  connecting_ledger: "Connecting to Ledger",
  fetching_transaction: "Fetching Transaction",
  running_rule_engine: "Running Rule Engine",
  calculating_risk: "Calculating Risk",
  preparing_evidence: "Preparing Evidence",
  generating_narrative: "Generating Narrative",
};

export default function InvestigationProgress({ steps, loading }) {
  if (!steps || steps.length === 0) {
    return null;
  }

  const completedCount = steps.filter((step) => step.status === "completed").length;
  const progress = Math.round((completedCount / steps.length) * 100);

  return (
    <Card sx={{ mb: 2 }} aria-live="polite" aria-label="Investigation progress">
      <CardContent>
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 1 }}>
          <Typography variant="h6">Investigation Progress</Typography>
          <Chip
            size="small"
            label={loading ? "Running" : `${completedCount}/${steps.length} complete`}
            color={loading ? "primary" : "default"}
          />
        </Box>

        <LinearProgress
          variant="determinate"
          value={progress}
          sx={{ mb: 2, height: 8, borderRadius: 10 }}
        />

        <List dense disablePadding>
          {steps.map((step, index) => {
            const label = STEP_LABELS[step.key] || step.label || `Step ${index + 1}`;
            const Icon = getStepIcon(step.status);
            const color = getStepColor(step.status);

            return (
              <Fade in key={step.key} timeout={300 + index * 90}>
                <ListItem
                  disableGutters
                  secondaryAction={
                    <Typography variant="caption" color="text.secondary">
                      {step.status.replace("_", " ")}
                    </Typography>
                  }
                  sx={{
                    borderRadius: 2,
                    px: 1,
                    py: 0.5,
                    mb: 0.5,
                    bgcolor: step.status === "in_progress" ? "rgba(45,108,223,0.12)" : "transparent",
                    transition: "background-color 240ms ease",
                  }}
                >
                  <ListItemIcon sx={{ minWidth: 34, color }}>
                    <Icon fontSize="small" />
                  </ListItemIcon>
                  <ListItemText
                    primary={label}
                    secondary={step.detail || null}
                    primaryTypographyProps={{
                      variant: "body2",
                      fontWeight: step.status === "completed" ? 600 : 500,
                    }}
                  />
                </ListItem>
              </Fade>
            );
          })}
        </List>
      </CardContent>
    </Card>
  );
}

function getStepIcon(status) {
  if (status === "completed") return CheckCircleRoundedIcon;
  if (status === "in_progress") return HourglassTopRoundedIcon;
  if (status === "failed") return ErrorOutlineRoundedIcon;
  return RadioButtonUncheckedRoundedIcon;
}

function getStepColor(status) {
  if (status === "completed") return "#2e7d32";
  if (status === "in_progress") return "#2d6cdf";
  if (status === "failed") return "#c62828";
  if (status === "skipped") return "#f9a825";
  return "#78909c";
}
