import CalendarTodayRoundedIcon from "@mui/icons-material/CalendarTodayRounded";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  FormControl,
  Grid,
  InputAdornment,
  Stack,
  TextField,
  Typography,
} from "@mui/material";

export default function HashLookup({
  txHash,
  onChange,
  dateFrom,
  dateTo,
  historyDays,
  onDateFromChange,
  onDateToChange,
  onHistoryDaysChange,
  onSearch,
  loading,
}) {
  function onKeyDown(event) {
    if (event.key === "Enter") {
      event.preventDefault();
      onSearch();
    }
  }

  function setPresetDays(days) {
    const now = new Date();
    const from = new Date(now);
    from.setDate(from.getDate() - days);

    onDateFromChange(from.toISOString().split("T")[0]);
    onDateToChange(now.toISOString().split("T")[0]);
    onHistoryDaysChange(days);
  }

  return (
    <Card sx={{ height: "100%" }}>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 1.5 }}>
          Transaction Lookup
        </Typography>

        <Stack direction={{ xs: "column", sm: "row" }} spacing={1.2}>
          <TextField
            fullWidth
            value={txHash}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Enter scenario hash or on-chain hash"
            aria-label="Transaction hash"
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchRoundedIcon fontSize="small" color="primary" />
                </InputAdornment>
              ),
            }}
          />
          <Button onClick={onSearch} disabled={loading} sx={{ minWidth: { sm: 118 } }}>
            {loading ? "Searching..." : "Search"}
          </Button>
        </Stack>

        <Box sx={{ mt: 2, pt: 2, borderTop: "1px solid", borderColor: "divider" }}>
          <Typography variant="overline" color="text.secondary">
            Quick Select
          </Typography>
          <Stack direction="row" spacing={1} sx={{ mt: 0.8, flexWrap: "wrap" }}>
            {[7, 30, 90].map((days) => (
              <Chip
                key={days}
                icon={<CalendarTodayRoundedIcon fontSize="small" />}
                label={`Last ${days} Days`}
                color={historyDays === days ? "primary" : "default"}
                variant={historyDays === days ? "filled" : "outlined"}
                onClick={() => setPresetDays(days)}
                clickable
              />
            ))}
          </Stack>
        </Box>

        <Grid container spacing={1.2} sx={{ mt: 0.5 }}>
          <Grid item xs={12} sm={4}>
            <FormControl fullWidth>
              <TextField
                type="date"
                label="From"
                value={dateFrom}
                onChange={(e) => onDateFromChange(e.target.value)}
                InputLabelProps={{ shrink: true }}
                aria-label="Start date"
              />
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={4}>
            <FormControl fullWidth>
              <TextField
                type="date"
                label="To"
                value={dateTo}
                onChange={(e) => onDateToChange(e.target.value)}
                InputLabelProps={{ shrink: true }}
                aria-label="End date"
              />
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={4}>
            <FormControl fullWidth>
              <TextField
                type="number"
                label="Custom Days"
                inputProps={{ min: 1, max: 365 }}
                value={historyDays}
                onChange={(e) => onHistoryDaysChange(Number(e.target.value) || 30)}
                aria-label="History days"
              />
            </FormControl>
          </Grid>
        </Grid>
      </CardContent>
    </Card>
  );
}
