import DownloadRoundedIcon from "@mui/icons-material/DownloadRounded";
import PlayArrowRoundedIcon from "@mui/icons-material/PlayArrowRounded";
import { Button, Card, CardContent, Grid, Typography } from "@mui/material";

export default function QuickActions({ onLoadSample, onExportReport, exporting }) {
  const samples = [
    ["0xseed001", "Load Routine"],
    ["0xseed002", "Load Critical"],
    ["0xseed003", "Load Cycling"],
    ["0xseed004", "Load Recon Break"],
    ["0xseed005", "Load Near Threshold"],
  ];

  return (
    <Card sx={{ height: "100%" }}>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 1.5 }}>
          Quick Actions
        </Typography>
        <Grid container spacing={1}>
          {samples.map(([hash, label]) => (
            <Grid item xs={12} key={hash}>
              <Button
                fullWidth
                variant="outlined"
                startIcon={<PlayArrowRoundedIcon fontSize="small" />}
                onClick={() => onLoadSample(hash)}
                aria-label={label}
              >
                {label}
              </Button>
            </Grid>
          ))}
          <Grid item xs={12}>
            <Button
              fullWidth
              onClick={onExportReport}
              disabled={exporting}
              startIcon={<DownloadRoundedIcon fontSize="small" />}
            >
              {exporting ? "Exporting..." : "Export Report PDF"}
            </Button>
          </Grid>
        </Grid>
      </CardContent>
    </Card>
  );
}
