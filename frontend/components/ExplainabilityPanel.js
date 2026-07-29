import { Card, CardContent, Chip, Grid, Stack, Typography } from "@mui/material";

import { riskColor } from "../app/theme";

export default function ExplainabilityPanel({ result }) {
  if (!result) return null;

  const riskCards = [
    {
      key: "transaction",
      title: "Transaction Risk",
      risk: result.transaction_risk,
      fallbackScore: Number(result.overall_investigation_risk?.score ?? 0),
      fallbackLevel: result.overall_investigation_risk?.level ?? "Record Only",
    },
    {
      key: "behaviour",
      title: "Behaviour Risk",
      risk: result.behaviour_risk,
      fallbackScore: 0,
      fallbackLevel: "Record Only",
    },
    {
      key: "customer",
      title: "Customer Risk",
      risk: result.customer_risk,
      fallbackScore: Number(result.customer_risk?.score ?? 0),
      fallbackLevel: result.customer_risk?.level ?? "Record Only",
    },
  ];

  return (
    <Card sx={{ height: "100%" }}>
      <CardContent>
      <Typography variant="h6" sx={{ mb: 1.2 }}>
        Explainability Panel
      </Typography>

      <Grid container spacing={1.2}>
        {riskCards.map((section) => {
          const score = Number(section.risk?.score ?? section.fallbackScore ?? 0);
          const level = section.risk?.level ?? section.fallbackLevel;
          const contributors = normalizeContributors(section.risk);
          const tone = riskColor(level);

          return (
            <Grid item xs={12} md={4} key={section.key}>
              <Card variant="outlined" sx={{ bgcolor: "background.default", height: "100%" }}>
                <CardContent sx={{ p: 1.4, "&:last-child": { pb: 1.4 } }}>
                  <Typography variant="overline" color="text.secondary">
                    {section.title}
                  </Typography>
                  <Typography variant="h4" sx={{ color: tone, lineHeight: 1.1, mt: 0.3 }}>
                    {score}
                  </Typography>
                  <Chip size="small" sx={{ mt: 0.7 }} label={level} />

                  <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 1.2, mb: 0.8 }}>
                    Contributors
                  </Typography>

                  {contributors.length === 0 ? (
                    <Typography variant="body2" color="text.secondary">
                      No deterministic contributors recorded.
                    </Typography>
                  ) : (
                    <Stack spacing={0.8}>
                      {contributors.map((item) => (
                        <Stack
                          key={`${section.key}-${item.code}-${item.label}`}
                          direction="row"
                          justifyContent="space-between"
                          spacing={1}
                          sx={{
                            border: "1px solid",
                            borderColor: "divider",
                            borderRadius: 1.5,
                            p: 1,
                          }}
                        >
                          <BoxText
                            title={item.label}
                            subtitle={`${item.code} • ${item.severity}`}
                          />
                          <Typography variant="body2" sx={{ fontWeight: 700, color: item.points >= 0 ? "success.main" : "error.main" }}>
                            {item.points >= 0 ? `+${item.points}` : String(item.points)}
                          </Typography>
                        </Stack>
                      ))}
                    </Stack>
                  )}
                </CardContent>
              </Card>
            </Grid>
          );
        })}
      </Grid>

      {typeof result.overall_investigation_risk?.score === "number" && (
        <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 1.2 }}>
          Overall Investigation Risk: {result.overall_investigation_risk.score} ({result.overall_investigation_risk.level})
        </Typography>
      )}
      </CardContent>
    </Card>
  );
}

function BoxText({ title, subtitle }) {
  return (
    <div>
      <Typography variant="body2" sx={{ fontWeight: 700 }}>
        {title}
      </Typography>
      <Typography variant="caption" color="text.secondary">
        {subtitle}
      </Typography>
    </div>
  );
}

function normalizeContributors(risk) {
  const raw = risk?.contributors || risk?.contributing_rules || risk?.triggered_rules || [];
  return [...raw]
    .map((entry) => ({
      code: entry.code || "C-UNK",
      label: entry.label || entry.name || "Unnamed contributor",
      points: Number(entry.points ?? entry.score ?? 0),
      severity: entry.severity || "INFO",
    }))
    .sort((a, b) => b.points - a.points);
}

