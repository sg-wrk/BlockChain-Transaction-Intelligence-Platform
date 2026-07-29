import GavelRoundedIcon from "@mui/icons-material/GavelRounded";
import { Card, CardContent, Chip, Stack, Typography } from "@mui/material";

import { riskColor } from "../app/theme";

export default function TriggeredRules({ rules, audienceProfile }) {
  const visibility = audienceProfile?.information_visibility || {};
  const terminology = audienceProfile?.terminology || {};

  if (!visibility.show_triggered_rules) {
    return (
      <Card>
        <CardContent>
          <Typography variant="h6" sx={{ mb: 1.2 }}>
            {terminology.rules_title || "Triggered Rules"}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Rule-level control details are restricted for this audience.
          </Typography>
        </CardContent>
      </Card>
    );
  }

  if (!rules || rules.length === 0) {
    return (
      <Card>
        <CardContent>
          <Typography variant="h6" sx={{ mb: 1.2 }}>
            {terminology.rules_title || "Triggered Rules"}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            No rules triggered for this transaction.
          </Typography>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardContent>
      <Typography variant="h6" sx={{ mb: 1.2 }}>
        {terminology.rules_title || "Triggered Rules"}
      </Typography>
      <Stack spacing={1}>
        {rules.map((rule) => (
          <Card key={rule.code} variant="outlined" sx={{ bgcolor: "background.default" }}>
            <CardContent sx={{ p: 1.3, "&:last-child": { pb: 1.3 } }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center" spacing={1}>
                <Stack direction="row" spacing={0.8} alignItems="center">
                  <GavelRoundedIcon fontSize="small" color="primary" />
                  <Typography variant="body2" sx={{ fontWeight: 700 }}>
                    {rule.code}
                  </Typography>
                </Stack>
                <Chip size="small" label={rule.severity} sx={{ bgcolor: riskColor(rule.severity), color: "#fff", fontWeight: 700 }} />
              </Stack>
              <Typography variant="body2" sx={{ mt: 0.6 }}>
                {rule.name}
              </Typography>
              <Typography variant="body2" sx={{ mt: 0.4, fontWeight: 700, color: "success.main" }}>
                +{rule.score}
              </Typography>
            </CardContent>
          </Card>
        ))}
      </Stack>
      </CardContent>
    </Card>
  );
}
