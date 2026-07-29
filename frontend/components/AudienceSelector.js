import Groups2RoundedIcon from "@mui/icons-material/Groups2Rounded";
import { Card, CardContent, MenuItem, Stack, TextField, Typography } from "@mui/material";

import { audienceOptionsFromProfiles } from "../app/audience-profile";

export default function AudienceSelector({ value, onChange, options = [] }) {
  const audienceOptions = audienceOptionsFromProfiles(options);

  return (
    <Card sx={{ height: "100%" }}>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 1.5 }}>
          Audience
        </Typography>
        <Stack spacing={1.2}>
          <TextField
            select
            value={value}
            onChange={(e) => onChange(e.target.value)}
            aria-label="Narrative audience"
            helperText="Select your role to see customized narrative and recommendations"
            InputProps={{ startAdornment: <Groups2RoundedIcon sx={{ color: "primary.main", mr: 1 }} fontSize="small" /> }}
          >
            {audienceOptions.map((option) => (
              <MenuItem value={option.value} key={option.value}>
                {option.label}
              </MenuItem>
            ))}
          </TextField>
        </Stack>
      </CardContent>
    </Card>
  );
}
