"use client";

import { alpha, createTheme } from "@mui/material/styles";

const riskPalette = {
  green: "#2e7d32",
  yellow: "#f9a825",
  orange: "#ef6c00",
  red: "#c62828",
};

const theme = createTheme({
  palette: {
    mode: "dark",
    primary: {
      main: "#7cb75f",
      light: "#9acd83",
      dark: "#4f8a36",
      contrastText: "#0b1710",
    },
    secondary: {
      main: "#7f9bc0",
    },
    success: {
      main: riskPalette.green,
    },
    warning: {
      main: riskPalette.yellow,
    },
    error: {
      main: riskPalette.red,
    },
    info: {
      main: "#6588b5",
    },
    background: {
      default: "#070f1d",
      paper: "#0f1d36",
    },
    divider: alpha("#8bb576", 0.2),
    text: {
      primary: "#e1eaf5",
      secondary: "#a4b5cd",
    },
  },
  shape: {
    borderRadius: 12,
  },
  typography: {
    fontFamily: "var(--font-ibm-plex-sans), 'Segoe UI', sans-serif",
    h1: {
      fontWeight: 700,
      fontSize: "2rem",
      letterSpacing: "-0.02em",
    },
    h2: {
      fontWeight: 700,
      fontSize: "1.75rem",
      letterSpacing: "-0.02em",
    },
    h3: {
      fontWeight: 700,
      fontSize: "1.5rem",
      letterSpacing: "-0.01em",
    },
    h4: {
      fontWeight: 700,
      fontSize: "1.25rem",
      letterSpacing: "-0.01em",
    },
    h5: {
      fontWeight: 700,
      fontSize: "1.125rem",
      letterSpacing: "-0.01em",
    },
    h6: {
      fontWeight: 700,
      fontSize: "1rem",
    },
    subtitle1: {
      fontWeight: 600,
      fontSize: "0.9375rem",
    },
    subtitle2: {
      fontWeight: 600,
      fontSize: "0.8125rem",
    },
    body1: {
      fontSize: "0.9375rem",
      lineHeight: 1.55,
    },
    body2: {
      fontSize: "0.875rem",
      lineHeight: 1.55,
    },
    caption: {
      fontSize: "0.75rem",
      letterSpacing: "0.01em",
    },
    button: {
      fontWeight: 600,
      letterSpacing: "0.01em",
    },
    overline: {
      letterSpacing: "0.12em",
      fontWeight: 700,
      fontSize: "0.6875rem",
    },
  },
  shadows: [
    "none",
    "0 2px 8px rgba(0, 0, 0, 0.25)",
    "0 4px 12px rgba(0, 0, 0, 0.28)",
    "0 6px 18px rgba(0, 0, 0, 0.30)",
    "0 8px 20px rgba(0, 0, 0, 0.32)",
    "0 10px 24px rgba(0, 0, 0, 0.33)",
    "0 12px 28px rgba(0, 0, 0, 0.34)",
    "0 14px 30px rgba(0, 0, 0, 0.36)",
    "0 16px 34px rgba(0, 0, 0, 0.37)",
    "0 18px 38px rgba(0, 0, 0, 0.38)",
    "0 20px 42px rgba(0, 0, 0, 0.40)",
    "0 22px 46px rgba(0, 0, 0, 0.41)",
    "0 24px 50px rgba(0, 0, 0, 0.42)",
    "0 26px 54px rgba(0, 0, 0, 0.43)",
    "0 28px 58px rgba(0, 0, 0, 0.44)",
    "0 30px 62px rgba(0, 0, 0, 0.45)",
    "0 32px 66px rgba(0, 0, 0, 0.46)",
    "0 34px 70px rgba(0, 0, 0, 0.47)",
    "0 36px 74px rgba(0, 0, 0, 0.48)",
    "0 38px 78px rgba(0, 0, 0, 0.49)",
    "0 40px 82px rgba(0, 0, 0, 0.50)",
    "0 42px 86px rgba(0, 0, 0, 0.51)",
    "0 44px 90px rgba(0, 0, 0, 0.52)",
    "0 46px 94px rgba(0, 0, 0, 0.53)",
    "0 48px 98px rgba(0, 0, 0, 0.54)",
  ],
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: {
          backgroundColor: "#070f1d",
          backgroundImage:
            "radial-gradient(circle at 9% 14%, rgba(115,168,84,0.10), transparent 42%), radial-gradient(circle at 88% 0%, rgba(61,93,138,0.12), transparent 40%)",
          minHeight: "100vh",
          colorScheme: "dark",
        },
        "*::-webkit-scrollbar": { width: 10, height: 10 },
        "*::-webkit-scrollbar-thumb": {
          backgroundColor: alpha("#8bb576", 0.22),
          borderRadius: 8,
        },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: {
          backgroundImage: "none",
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          borderRadius: 12,
          border: `1px solid ${alpha("#8bb576", 0.16)}`,
          boxShadow: "0 8px 20px rgba(2, 8, 20, 0.35)",
          backgroundImage: "none",
        },
      },
    },
    MuiButton: {
      defaultProps: {
        variant: "contained",
        disableElevation: true,
      },
      styleOverrides: {
        root: {
          borderRadius: 8,
          textTransform: "none",
          fontWeight: 600,
          paddingInline: 16,
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: {
          borderRadius: 7,
          fontWeight: 600,
        },
      },
    },
    MuiTabs: {
      styleOverrides: {
        root: {
          minHeight: 44,
        },
        indicator: {
          height: 2.5,
          borderRadius: 4,
        },
      },
    },
    MuiTab: {
      styleOverrides: {
        root: {
          textTransform: "none",
          fontWeight: 600,
          fontSize: "0.875rem",
          minHeight: 44,
          paddingInline: 16,
          color: alpha("#e1eaf5", 0.62),
          "&.Mui-selected": {
            color: "#e1eaf5",
          },
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: {
          borderColor: alpha("#8bb576", 0.12),
        },
        head: {
          fontWeight: 700,
          fontSize: "0.7rem",
          letterSpacing: "0.06em",
          textTransform: "uppercase",
          color: alpha("#a4b5cd", 0.9),
        },
      },
    },
    MuiTooltip: {
      styleOverrides: {
        tooltip: {
          backgroundColor: "#132340",
          border: `1px solid ${alpha("#8bb576", 0.24)}`,
          fontSize: "0.72rem",
          borderRadius: 8,
        },
      },
    },
  },
});

export function riskColor(level) {
  const normalized = String(level || "").toLowerCase();
  if (normalized.includes("record") || normalized.includes("low")) return riskPalette.green;
  if (normalized.includes("review") || normalized.includes("medium")) return riskPalette.yellow;
  if (normalized.includes("escalate") || normalized.includes("high")) return riskPalette.orange;
  if (normalized.includes("alert") || normalized.includes("critical")) return riskPalette.red;
  return "#90a4ae";
}

// Maps a 0-100 numeric risk score to a semantic colour. Used for the hero
// risk-score focal element. Display-only; does not affect scoring logic.
export function riskScoreColor(score) {
  const n = Number(score);
  if (!Number.isFinite(n)) return "#90a4ae";
  if (n >= 75) return "#e5544b";
  if (n >= 50) return "#efa53b";
  if (n >= 25) return "#e6c645";
  return "#5bb872";
}

export default theme;
