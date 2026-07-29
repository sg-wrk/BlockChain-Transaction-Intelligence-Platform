"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import AutoAwesomeRoundedIcon from "@mui/icons-material/AutoAwesomeRounded";
import CheckCircleRoundedIcon from "@mui/icons-material/CheckCircleRounded";
import RadioButtonUncheckedRoundedIcon from "@mui/icons-material/RadioButtonUncheckedRounded";
import ContentCopyRoundedIcon from "@mui/icons-material/ContentCopyRounded";
import DescriptionRoundedIcon from "@mui/icons-material/DescriptionRounded";
import DownloadRoundedIcon from "@mui/icons-material/DownloadRounded";
import ErrorOutlineRoundedIcon from "@mui/icons-material/ErrorOutlineRounded";
import FactCheckRoundedIcon from "@mui/icons-material/FactCheckRounded";
import GavelRoundedIcon from "@mui/icons-material/GavelRounded";
import HubRoundedIcon from "@mui/icons-material/HubRounded";
import IosShareRoundedIcon from "@mui/icons-material/IosShareRounded";
import LaunchRoundedIcon from "@mui/icons-material/LaunchRounded";
import PolicyRoundedIcon from "@mui/icons-material/PolicyRounded";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import ShieldRoundedIcon from "@mui/icons-material/ShieldRounded";
import VisibilityRoundedIcon from "@mui/icons-material/VisibilityRounded";
import TimelineRoundedIcon from "@mui/icons-material/TimelineRounded";
import TimerRoundedIcon from "@mui/icons-material/TimerRounded";
import DnsRoundedIcon from "@mui/icons-material/DnsRounded";
import MemoryRoundedIcon from "@mui/icons-material/MemoryRounded";
import LayersRoundedIcon from "@mui/icons-material/LayersRounded";
import WarningAmberRoundedIcon from "@mui/icons-material/WarningAmberRounded";
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Box,
  Button,
  Chip,
  Container,
  Divider,
  FormControlLabel,
  Grid,
  LinearProgress,
  MenuItem,
  Paper,
  Select,
  Stack,
  Switch,
  Tab,
  Tabs,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import { alpha } from "@mui/material/styles";

import { fetchAudienceProfiles, fetchReportPdf, fetchFabricStatus, toggleFabric, fetchAiStatus, toggleAi, fetchCustomerPeriodNarrative } from "../lib/api";
import { fetchInvestigationComplete } from "../lib/investigation-api";
import RuleEvidence from "../components/RuleEvidence";
import MarkdownText from "../components/MarkdownText";
import { normalizeAudience } from "./audience-profile";
import { riskScoreColor } from "./theme";

const TABS = ["Overview", "Risk Analysis", "Transactions", "Blockchain", "Evidence", "Timeline", "Reports"];

const AUDIENCE_ROLE_ORDER = [
  "compliance_officer",
  "relationship_manager",
  "internal_auditor",
  "fca_examiner",
];

const AUDIENCE_ROLE_LABELS = {
  compliance_officer: "Compliance Officer",
  relationship_manager: "Relationship Manager",
  internal_auditor: "Auditor",
  fca_examiner: "FCA Examiner",
};

const INVESTIGATION_STEPS = [
  { key: "connecting_ledger", label: "Connecting to Ledger" },
  { key: "fetching_transaction", label: "Fetching Transaction" },
  { key: "running_rule_engine", label: "Running Rule Engine" },
  { key: "calculating_risk", label: "Calculating Risk" },
  { key: "preparing_evidence", label: "Preparing Evidence" },
  { key: "generating_narrative", label: "Generating Narrative" },
];

const LOOKUP_WATCHDOG_MS = 65_000;

function buildInitialProgress() {
  return INVESTIGATION_STEPS.map((step) => ({ ...step, status: "pending", detail: "" }));
}

function applyProgressUpdate(currentSteps, update) {
  return currentSteps.map((step) =>
    step.key === update.key
      ? {
          ...step,
          status: update.status,
          detail: update.detail || step.detail,
          timestamp: update.timestamp,
        }
      : step
  );
}

function toLabel(value) {
  return String(value || "")
    .split("_")
    .map((token) => token.charAt(0).toUpperCase() + token.slice(1))
    .join(" ");
}

function severityTone(value) {
  const normalized = String(value || "").toLowerCase();
  if (normalized.includes("critical") || normalized.includes("immediate")) return "error";
  if (normalized.includes("high") || normalized.includes("escalate")) return "warning";
  if (normalized.includes("medium") || normalized.includes("review")) return "warning";
  return "success";
}

// Numeric risk score → MUI palette tone (aligned with riskScoreColor thresholds).
function riskTone(score) {
  const n = Number(score);
  if (!Number.isFinite(n)) return "default";
  if (n >= 75) return "error";
  if (n >= 50) return "warning";
  if (n >= 25) return "warning";
  return "success";
}

function formatNumber(value, fallback = "N/A") {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return fallback;
  return numeric.toLocaleString("en-GB");
}

// Tokenised deposits are pegged 1:1 to their underlying fiat currency.
const TOKEN_FIAT_SYMBOL = {
  GBPT: "\u00a3",
};

function formatAmount(value, token) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return "N/A";
  const base = numeric.toLocaleString("en-GB", { maximumFractionDigits: 4 });
  const tokenPart = token ? ` ${token}` : "";
  // Tokenised deposits are pegged 1:1 to their fiat currency, so the fiat
  // figure represents the same on-chain value rather than an FX conversion.
  const fiatSymbol = TOKEN_FIAT_SYMBOL[(token || "").toUpperCase()];
  const fiatPart = fiatSymbol ? ` (\u2248 ${fiatSymbol}${base})` : "";
  return `${base}${tokenPart}${fiatPart}`.trim();
}

function formatDateTime(value) {
  if (!value) return "N/A";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "N/A";
  return date.toLocaleString("en-GB", {
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function shortHash(value) {
  const text = String(value || "");
  if (!text) return "N/A";
  if (text.length < 16) return text;
  return `${text.slice(0, 10)}...${text.slice(-6)}`;
}

function formatExpectedWindow(start, end) {
  if (start === null || start === undefined || end === null || end === undefined) return "N/A";
  const pad = (n) => String(n).padStart(2, "0");
  return `${pad(start)}:00-${pad(end)}:00 UTC`;
}

function computeStatus(investigation) {
  if (!investigation) return "Idle";
  if (investigation.requires_deep_investigation) return "Escalated";
  if (Number(investigation.overall_investigation_risk?.score) >= 70) return "Under Review";
  return "Completed";
}

function WorkbenchCard({ title, action, children, icon, dense }) {
  return (
    <Paper
      sx={{
        p: dense ? { xs: 1.5, md: 1.75 } : { xs: 2, md: 2.5 },
        borderRadius: 3,
        border: `1px solid ${alpha("#88b76e", 0.16)}`,
        background: alpha("#0e1a2f", 0.55),
        backdropFilter: "blur(10px)",
        boxShadow: "0 8px 24px rgba(4, 10, 22, 0.32)",
        height: "100%",
        transition: "border-color 160ms ease, transform 160ms ease",
        "&:hover": { borderColor: alpha("#88b76e", 0.3) },
      }}
    >
      {title && (
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1.75 }}>
          <Stack direction="row" spacing={1} alignItems="center">
            {icon && (
              <Box sx={{ display: "inline-flex", color: alpha("#9acd83", 0.9), "& svg": { fontSize: 18 } }}>
                {icon}
              </Box>
            )}
            <Typography
              variant="overline"
              sx={{ color: "text.secondary", lineHeight: 1.2, display: "block" }}
            >
              {title}
            </Typography>
          </Stack>
          {action}
        </Stack>
      )}
      {children}
    </Paper>
  );
}

// Compact horizontal pipeline tracker. Small status icons instead of large
// pills; consumes roughly one third of the previous height. Purely presentational.
const PIPELINE_SHORT_LABELS = {
  connecting_ledger: "Ledger",
  fetching_transaction: "Fetch",
  running_rule_engine: "Rules",
  calculating_risk: "Risk",
  preparing_evidence: "Evidence",
  generating_narrative: "Narrative",
};

function pipelineTone(status) {
  if (status === "failed") return { color: "#e5544b", label: "Failed" };
  if (status === "completed") return { color: "#5bb872", label: "Completed" };
  if (status === "in_progress" || status === "running") return { color: "#5aa2e6", label: "Running" };
  return { color: alpha("#a4b5cd", 0.45), label: "Pending" };
}

function PipelineTracker({ items, loading }) {
  const started = items.some((item) => item.status !== "pending");
  if (!started && !loading) return null;
  return (
    <Paper
      variant="outlined"
      sx={{
        px: 2,
        py: 1,
        borderRadius: 2.5,
        border: `1px solid ${alpha("#8ab979", 0.14)}`,
        background: alpha("#0c1727", 0.5),
      }}
    >
      <Stack direction="row" alignItems="center" flexWrap="wrap" sx={{ gap: { xs: 1.5, md: 2.5 } }}>
        <Typography
          variant="overline"
          sx={{ color: "text.secondary", fontSize: "0.62rem", mr: 0.5 }}
        >
          Pipeline
        </Typography>
        {items.map((item) => {
          const tone = pipelineTone(item.status);
          const running = item.status === "in_progress" || item.status === "running";
          return (
            <Tooltip
              key={item.key}
              title={item.detail ? `${item.label}: ${item.detail}` : `${item.label} · ${tone.label}`}
            >
              <Stack direction="row" spacing={0.6} alignItems="center" sx={{ cursor: "default" }}>
                {item.status === "completed" ? (
                  <CheckCircleRoundedIcon sx={{ fontSize: 15, color: tone.color }} />
                ) : item.status === "failed" ? (
                  <ErrorOutlineRoundedIcon sx={{ fontSize: 15, color: tone.color }} />
                ) : running ? (
                  <Box
                    sx={{
                      width: 9,
                      height: 9,
                      borderRadius: "50%",
                      bgcolor: tone.color,
                      boxShadow: `0 0 0 3px ${alpha(tone.color, 0.22)}`,
                      animation: "pipe-pulse 1.4s ease-in-out infinite",
                      "@keyframes pipe-pulse": {
                        "0%, 100%": { opacity: 0.55 },
                        "50%": { opacity: 1 },
                      },
                    }}
                  />
                ) : (
                  <RadioButtonUncheckedRoundedIcon sx={{ fontSize: 15, color: tone.color }} />
                )}
                <Typography
                  variant="caption"
                  sx={{
                    fontWeight: running ? 700 : 600,
                    color: item.status === "pending" ? "text.disabled" : "text.primary",
                    fontSize: "0.72rem",
                  }}
                >
                  {PIPELINE_SHORT_LABELS[item.key] || item.label}
                </Typography>
              </Stack>
            </Tooltip>
          );
        })}
      </Stack>
    </Paper>
  );
}

// Large hero metric card. These are the visually dominant elements on the page:
// Investigation ID, Transaction Risk Score (focal), and Case Status.
function HeroStat({ label, value, suffix, sublabel, icon, accent, mono, focal }) {
  return (
    <Paper
      sx={{
        p: { xs: 2, md: 2.5 },
        borderRadius: 3,
        height: "100%",
        border: `1px solid ${alpha(accent || "#88b76e", focal ? 0.42 : 0.18)}`,
        background: focal
          ? `linear-gradient(135deg, ${alpha(accent || "#88b76e", 0.16)}, ${alpha("#0e1a2f", 0.7)})`
          : alpha("#0e1a2f", 0.6),
        boxShadow: focal
          ? `0 12px 34px ${alpha(accent || "#000", 0.22)}`
          : "0 8px 20px rgba(4, 10, 22, 0.32)",
        position: "relative",
        overflow: "hidden",
      }}
    >
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1 }}>
        {icon && (
          <Box sx={{ display: "inline-flex", color: accent || "text.secondary", "& svg": { fontSize: 18 } }}>
            {icon}
          </Box>
        )}
        <Typography variant="overline" sx={{ color: "text.secondary", fontSize: "0.64rem" }}>
          {label}
        </Typography>
      </Stack>
      <Stack direction="row" alignItems="baseline" spacing={0.75} sx={{ flexWrap: "wrap" }}>
        <Typography
          sx={{
            fontWeight: 800,
            lineHeight: 1,
            fontSize: focal ? { xs: "2.5rem", md: "3.25rem" } : { xs: "1.5rem", md: "1.75rem" },
            color: accent || "text.primary",
            fontFamily: mono ? "var(--font-jetbrains-mono), monospace" : undefined,
            letterSpacing: mono ? "-0.02em" : "-0.01em",
            wordBreak: "break-word",
          }}
        >
          {value}
        </Typography>
        {suffix && (
          <Typography sx={{ fontWeight: 600, color: "text.secondary", fontSize: focal ? "1.1rem" : "0.9rem" }}>
            {suffix}
          </Typography>
        )}
      </Stack>
      {sublabel && (
        <Typography variant="caption" sx={{ color: "text.secondary", display: "block", mt: 0.75 }}>
          {sublabel}
        </Typography>
      )}
    </Paper>
  );
}

// Slim, low-emphasis operational status item. Grey by default; only turns
// amber/red when something is unhealthy so failures stand out.
function StatusPill({ icon, label, value, tone }) {
  const color =
    tone === "error" ? "#e5544b" : tone === "warning" ? "#efa53b" : tone === "success" ? "#5bb872" : alpha("#a4b5cd", 0.75);
  return (
    <Tooltip title={`${label}: ${value}`}>
      <Stack direction="row" spacing={0.7} alignItems="center" sx={{ cursor: "default", py: 0.25 }}>
        <Box sx={{ display: "inline-flex", color, "& svg": { fontSize: 15 } }}>{icon}</Box>
        <Stack spacing={0} sx={{ lineHeight: 1 }}>
          <Typography sx={{ fontSize: "0.58rem", color: "text.secondary", lineHeight: 1.1, textTransform: "uppercase", letterSpacing: "0.05em" }}>
            {label}
          </Typography>
          <Typography sx={{ fontSize: "0.72rem", fontWeight: 700, color: tone && tone !== "default" ? color : "text.primary", lineHeight: 1.2 }}>
            {value}
          </Typography>
        </Stack>
      </Stack>
    </Tooltip>
  );
}

// Small dashboard stat tile used at the top of the Overview dashboard.
function StatTile({ label, value, accent, icon, mono }) {
  return (
    <Paper
      sx={{
        p: 1.75,
        borderRadius: 2.5,
        height: "100%",
        border: `1px solid ${alpha(accent || "#88b76e", 0.16)}`,
        background: alpha("#0e1a2f", 0.55),
      }}
    >
      <Stack direction="row" spacing={0.75} alignItems="center" sx={{ mb: 0.75 }}>
        {icon && (
          <Box sx={{ display: "inline-flex", color: accent || "text.secondary", "& svg": { fontSize: 16 } }}>
            {icon}
          </Box>
        )}
        <Typography variant="overline" sx={{ color: "text.secondary", fontSize: "0.6rem" }}>
          {label}
        </Typography>
      </Stack>
      <Typography
        sx={{
          fontWeight: 750,
          fontSize: "1.15rem",
          color: accent || "text.primary",
          fontFamily: mono ? "var(--font-jetbrains-mono), monospace" : undefined,
          wordBreak: "break-word",
        }}
      >
        {value}
      </Typography>
    </Paper>
  );
}

function HorizontalBars({ items, scale = 100 }) {
  return (
    <Stack spacing={0.8}>
      {items.map((item) => {
        const width = Math.max(3, Math.min(100, (Number(item.value) / scale) * 100));
        return (
          <Box key={item.label}>
            <Stack direction="row" justifyContent="space-between">
              <Typography variant="caption">{item.label}</Typography>
              <Typography variant="caption" color="text.secondary">
                {item.display ?? item.value}
              </Typography>
            </Stack>
            <Box sx={{ mt: 0.45, height: 8, borderRadius: 999, bgcolor: alpha("#6f8aaf", 0.2) }}>
              <Box
                sx={{
                  width: `${width}%`,
                  height: "100%",
                  borderRadius: 999,
                  bgcolor: item.color,
                }}
              />
            </Box>
          </Box>
        );
      })}
    </Stack>
  );
}

function Sparkline({ values, label }) {
  if (!values?.length) return null;
  const width = 300;
  const height = 60;
  const max = Math.max(...values, 1);
  const min = Math.min(...values, 0);
  const range = Math.max(1, max - min);
  const points = values
    .map((value, index) => {
      const x = (index / (values.length - 1)) * width;
      const y = height - ((value - min) / range) * (height - 10) - 5;
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <Box sx={{ p: 1, borderRadius: 2.2, border: `1px solid ${alpha("#8eb47a", 0.2)}`, bgcolor: alpha("#081325", 0.72) }}>
      <svg width="100%" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label || "risk trend"}>
        <polyline fill="none" stroke="#7cb75f" strokeWidth="1.8" points={points} />
      </svg>
      <Typography variant="caption" color="text.secondary">
        {label}
      </Typography>
    </Box>
  );
}

export default function HomePage() {
  const [tab, setTab] = useState(0);
  const [txHash, setTxHash] = useState("0xseed001");
  const [audience, setAudience] = useState("compliance_officer");
  const [availableAudiences, setAvailableAudiences] = useState([]);
  const [result, setResult] = useState(null);
  const [narrativeResponse, setNarrativeResponse] = useState(null);
  const [error, setError] = useState("");
  const [lookupLoading, setLookupLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [progressSteps, setProgressSteps] = useState(buildInitialProgress());
  const [txFilter, setTxFilter] = useState("last_30");
  const [customDateFrom, setCustomDateFrom] = useState("");
  const [customDateTo, setCustomDateTo] = useState("");
  const [fabricEnabled, setFabricEnabled] = useState(false);
  const [fabricStatus, setFabricStatus] = useState(null);
  const [fabricBusy, setFabricBusy] = useState(false);
  const [aiStatusInfo, setAiStatusInfo] = useState(null);
  const [aiBusy, setAiBusy] = useState(false);
  const [periodNarrative, setPeriodNarrative] = useState(null);
  const [periodNarrativeLoading, setPeriodNarrativeLoading] = useState(false);
  const [periodNarrativeError, setPeriodNarrativeError] = useState("");
  const lookupRequestRef = useRef(0);
  const lookupWatchdogRef = useRef(null);

  useEffect(() => {
    return () => {
      if (lookupWatchdogRef.current) {
        clearTimeout(lookupWatchdogRef.current);
      }
    };
  }, []);

  useEffect(() => {
    async function loadAudienceProfiles() {
      try {
        const payload = await fetchAudienceProfiles();
        setAvailableAudiences(payload?.audiences || []);
        if (payload?.default_audience) {
          setAudience(normalizeAudience(payload.default_audience));
        }
      } catch {
        setAvailableAudiences([]);
      }
    }
    loadAudienceProfiles();
  }, []);

  useEffect(() => {
    async function loadFabricStatus() {
      try {
        const status = await fetchFabricStatus();
        setFabricStatus(status);
        setFabricEnabled(Boolean(status?.enabled));
      } catch {
        setFabricStatus(null);
      }
    }
    loadFabricStatus();
  }, []);

  useEffect(() => {
    async function loadAiStatus() {
      try {
        const status = await fetchAiStatus();
        setAiStatusInfo(status);
      } catch {
        // Backend unreachable — leave as null so the pill shows a neutral
        // "checking" state rather than incorrectly reporting AI disabled.
        setAiStatusInfo(null);
      }
    }
    loadAiStatus();
  }, []);

  async function handleFabricToggle(nextEnabled) {
    setFabricBusy(true);
    try {
      const status = await toggleFabric(nextEnabled);
      setFabricStatus(status);
      setFabricEnabled(Boolean(status?.enabled));
    } catch {
      // Revert on failure
      setFabricEnabled((prev) => prev);
    } finally {
      setFabricBusy(false);
    }
  }

  async function handleAiToggle(nextEnabled) {
    setAiBusy(true);
    try {
      const status = await toggleAi(nextEnabled);
      setAiStatusInfo(status);
    } finally {
      setAiBusy(false);
    }
  }

  useEffect(() => {
    if (result && txHash) {
      lookup(txHash);
    }
  }, [audience]);

  async function lookup(hash = txHash) {
    lookupRequestRef.current += 1;
    const requestId = lookupRequestRef.current;

    if (lookupWatchdogRef.current) {
      clearTimeout(lookupWatchdogRef.current);
    }

    setError("");
    setLookupLoading(true);
    setNarrativeResponse(null);
    setProgressSteps(buildInitialProgress());

    lookupWatchdogRef.current = setTimeout(() => {
      if (lookupRequestRef.current !== requestId) {
        return;
      }
      setLookupLoading(false);
      setError("Search timed out after 60 seconds. Please retry.");
      setProgressSteps((current) =>
        applyProgressUpdate(current, {
          key: "connecting_ledger",
          status: "failed",
          detail: "Search watchdog expired",
          timestamp: Date.now(),
        })
      );
    }, LOOKUP_WATCHDOG_MS);

    try {
      const payload = await fetchInvestigationComplete(
        hash,
        audience,
        {
          historyDays: txFilter === "today" ? 1 : txFilter === "last_7" ? 7 : txFilter === "last_30" ? 30 : 30,
          dateFrom: txFilter === "custom" ? customDateFrom : undefined,
          dateTo: txFilter === "custom" ? customDateTo : undefined,
        },
        (update) => {
          if (lookupRequestRef.current !== requestId) {
            return;
          }
          setProgressSteps((current) => applyProgressUpdate(current, update));
        }
      );
      if (lookupRequestRef.current !== requestId) {
        return;
      }
      setResult(payload.investigation || null);
      setNarrativeResponse(payload.narrative ? { narrative: payload.narrative, cached: payload.cached, ai_config: payload.ai_config } : null);
      if (Array.isArray(payload?.available_audiences)) {
        setAvailableAudiences(payload.available_audiences);
      }
    } catch (error) {
      if (lookupRequestRef.current !== requestId) {
        return;
      }
      if (error?.code === "TIMEOUT") {
        setError("Search timed out after 60 seconds. Backend may be unreachable or stuck.");
      } else if (error?.code === "PAYLOAD_TIMEOUT") {
        setError("Backend responded but payload could not be read in time. Please retry.");
      } else if (error?.code === "INVALID_HASH") {
        setError("Enter a valid transaction hash (for example: 0xseed001).");
      } else if (error?.code === "NETWORK") {
        setError("Cannot reach backend. Verify frontend and backend services are running.");
      } else if (error?.code === "HTTP" && error?.status === 404) {
        setError(error?.detail || "Invalid record. Transaction hash not found.");
      } else if (error?.code === "HTTP" && error?.status === 503) {
        setError(
          error?.detail ||
            "Hyperledger Fabric ledger is unavailable. Start the Fabric network/gateway or disable the Hyperledger toggle."
        );
      } else if (error?.code === "HTTP" && error?.status >= 500) {
        setError("Backend error during investigation. Please retry.");
      } else if (error?.code === "HTTP") {
        setError(error?.detail || `Investigation request failed (HTTP ${error?.status || "unknown"}).`);
      } else {
        setError("Investigation lookup failed. Use a valid seeded transaction hash.");
      }
    } finally {
      if (lookupRequestRef.current === requestId) {
        if (lookupWatchdogRef.current) {
          clearTimeout(lookupWatchdogRef.current);
          lookupWatchdogRef.current = null;
        }
        setLookupLoading(false);
      }
    }
  }

  async function exportReport(days = 30) {
    if (!result?.customer?.client_id) {
      setError("Search a transaction first to generate reports.");
      return;
    }
    if (days >= 30 && normalizeAudience(audience) !== "fca_examiner") {
      setError("The 30-day regulatory audit report is restricted to the FCA Examiner audience.");
      return;
    }
    setExporting(true);
    setError("");
    try {
      const blob = await fetchReportPdf(result.customer.client_id, days, audience);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `bti-investigation-${result.customer.client_id}-${days}d.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setError("Report generation failed.");
    } finally {
      setExporting(false);
    }
  }

  async function generatePeriodNarrative() {
    const clientId = result?.customer?.client_id;
    if (!clientId) {
      setPeriodNarrativeError("Search a transaction first.");
      return;
    }
    if (txFilter === "custom") {
      setPeriodNarrativeError("Choose a preset range (Today / 7 / 30 days) for the AI narrative.");
      return;
    }
    if (txFilter === "current") {
      setPeriodNarrativeError("Select a date range (Today / 7 / 30 days) — a single transaction has no behaviour trend.");
      return;
    }
    setPeriodNarrativeLoading(true);
    setPeriodNarrativeError("");
    setPeriodNarrative(null);
    try {
      const data = await fetchCustomerPeriodNarrative(clientId, txFilter, audience);
      setPeriodNarrative(data);
      if (!data?.ai_enabled) {
        setPeriodNarrativeError("AI is off — enable Gemini to generate a behaviour narrative.");
      } else if (data?.narrative?.mode === "error") {
        setPeriodNarrativeError(data.narrative.fallback_reason || "AI provider unavailable. Try again.");
      }
    } catch {
      setPeriodNarrativeError("AI narrative generation failed.");
    } finally {
      setPeriodNarrativeLoading(false);
    }
  }

  const audienceOptions = AUDIENCE_ROLE_ORDER.filter((role) => {
    if (availableAudiences.length === 0) return true;
    return availableAudiences.some((item) => normalizeAudience(item?.id) === role);
  }).map((role) => ({
    value: role,
    label: AUDIENCE_ROLE_LABELS[role] || toLabel(role),
  }));

  const customRangeDays = (() => {
    if (!customDateFrom || !customDateTo) return 30;
    const from = new Date(customDateFrom);
    const to = new Date(customDateTo);
    if (Number.isNaN(from.getTime()) || Number.isNaN(to.getTime())) return 30;
    const diff = Math.ceil(Math.abs(to - from) / (1000 * 60 * 60 * 24));
    return Math.max(1, diff);
  })();

  const investigation = result;
  const customer = investigation?.customer || {};
  const tx = investigation?.transaction || {};
  const triggeredRules = (investigation?.triggered_rules || []).filter((rule) => rule.triggered !== false);
  const timeline = Array.isArray(investigation?.timeline) ? investigation.timeline : [];
  const transactionRiskScore = Number(investigation?.transaction_risk?.score ?? investigation?.risk_score ?? 0);
  const overallRiskScore = Number(investigation?.overall_investigation_risk?.score ?? investigation?.risk_score ?? 0);
  const status = computeStatus(investigation);
  const confidence = Number(investigation?.reconciliation?.confidence_score ?? (100 - Math.min(42, Math.round(overallRiskScore * 0.43))));
  const aiNarrativeMode = narrativeResponse?.narrative?.mode;
  
  // Blockchain verification status from Hyperledger Fabric.
  // The backend is the single source of truth: `blockchain_verified` is only
  // true when the transaction was actually confirmed on the Fabric ledger (or
  // served from a same-session verified cache). We must NOT infer verification
  // from the mere presence of a transaction hash — seed-mode records have a
  // hash too, which previously made every lookup look "Verified".
  const blockchainVerified = investigation?.blockchain_verified === true;
  const blockchainSource = investigation?.blockchain_source || null;

  const aiConfig = narrativeResponse?.ai_config || aiStatusInfo || {};
  const aiProvider = aiConfig?.provider || "Google Gemini";
  const aiModel = aiConfig?.model || "gemini-flash-latest";
  // `enabled` is the source of truth for whether AI is configured and usable
  // (provider selected + API key present). It is reported by the backend via
  // both /api/ai-status (on load) and every investigation response.
  const aiEnabled = aiConfig?.enabled ?? false;
  const aiConfigKnown = Boolean(narrativeResponse?.ai_config || aiStatusInfo);
  const aiFallbackReason = narrativeResponse?.narrative?.fallback_reason;
  // A genuine runtime provider failure (auth/unreachable/timeout/empty) — as
  // opposed to AI simply being turned off. When AI is ON the backend returns
  // mode="error" instead of silently degrading to the deterministic template.
  const aiProviderError =
    aiNarrativeMode === "error" ||
    (aiNarrativeMode === "template_fallback" &&
      ["gemini_exception", "gemini_timeout", "empty_gemini_response"].includes(aiFallbackReason));

  // AI status reflects real backend configuration + health, never a hardcoded
  // flag. It only reports "Disabled" when the provider is genuinely not usable.
  const aiStatus = !aiConfigKnown
    ? "Checking AI…"
    : !aiEnabled
      ? "AI Temporarily Disabled"
      : aiProviderError
        ? `${aiProvider} Unavailable`
        : "Available";
  const aiStatusTone = !aiConfigKnown
    ? "default"
    : !aiEnabled
      ? "default"
      : aiProviderError
        ? "warning"
        : "success";
  // Human-friendly model label (e.g. "gemini-2.5-flash" -> "Gemini 2.5 Flash").
  const aiModelLabel = aiModel
    .split("-")
    .map((part) => (/^\d/.test(part) ? part : part.charAt(0).toUpperCase() + part.slice(1)))
    .join(" ");
  const aiToggleEnabled = Boolean(aiStatusInfo?.enabled ?? aiEnabled);
  
  // Report status based on narrative availability
  const reportStatus = narrativeResponse?.narrative?.text ? "Ready" : "Processing";

  const processingTime = useMemo(() => {
    const completed = progressSteps.filter((step) => step.status === "completed" && Number.isFinite(step.timestamp));
    if (completed.length < 2) return lookupLoading ? "Running" : "--";
    const start = Math.min(...completed.map((item) => item.timestamp));
    const end = Math.max(...completed.map((item) => item.timestamp));
    return `${Math.max(0.6, (end - start) / 1000).toFixed(1)}s`;
  }, [progressSteps, lookupLoading]);

  const riskBreakdown = [
    {
      label: "Current Transaction Risk",
      value: Number(investigation?.transaction_risk?.score ?? investigation?.risk_score ?? 0),
      color: "#e55b5b",
      evidence:
        investigation?.transaction_risk?.explanation ||
        `${formatNumber(triggeredRules.length, "0")} triggered rules`,
    },
    {
      label: "Historical Behaviour Risk",
      value: Number(investigation?.behaviour_risk?.score ?? 0),
      color: "#d48e36",
      evidence: `${formatNumber(investigation?.historical_transactions?.tx_count, "0")} historical transactions`,
    },
    {
      label: "Customer Behaviour Risk",
      value: Number(investigation?.customer_risk?.score ?? 0),
      color: "#b97f2e",
      evidence:
        investigation?.customer_risk?.explanation ||
        customer.segment ||
        "Customer profile",
    },
    {
      label: "Overall Investigation Risk",
      value: Number(investigation?.overall_investigation_risk?.score ?? overallRiskScore),
      color: riskScoreColor(Number(investigation?.overall_investigation_risk?.score ?? overallRiskScore)),
      evidence: investigation?.overall_investigation_risk?.level || status,
    },
  ];

  const transactionRows = [
    {
      date: tx.datetime || investigation?.query_timestamp,
      hash: investigation?.lookup_hash || tx.hash || tx.transaction_id || txHash,
      amount: formatAmount(tx.amount, tx.token),
      method: tx.method || tx.method_signature || "—",
      risk: transactionRiskScore,
      status,
      evidence: triggeredRules.length > 0 ? `${triggeredRules.length} rules` : "None",
      narrative: narrativeResponse?.narrative?.text ? "Ready" : "Pending",
    },
    ...timeline
      .filter((item) => item?.details && (item.details.amount !== undefined || item.details.pattern))
      .slice(0, 10)
      .map((item) => ({
        date: item.timestamp,
        hash: item.details?.hash || item.details?.transaction_id || item.details?.tx_hash || "—",
        amount:
          item.details?.amount !== undefined
            ? formatAmount(item.details.amount, item.details.token || tx.token)
            : "—",
        method: item.details?.pattern || item.event || "—",
        risk: null,
        status: toLabel(item.event || "Observed"),
        evidence: item.details ? "Available" : "None",
        narrative: "—",
      })),
  ];

  const trendValues = [
    Number(investigation?.transaction_risk?.score ?? 0),
    Number(investigation?.behaviour_risk?.score ?? 0),
    Number(investigation?.customer_risk?.score ?? 0),
    Number(investigation?.overall_investigation_risk?.score ?? overallRiskScore),
  ];

  // Backend reachability is inferred (display-only) from any successful backend
  // response we already hold — AI status, Fabric status, or an investigation.
  const backendConnected = Boolean(aiStatusInfo || fabricStatus || investigation);

  const investigationId = `INV-${shortHash(investigation?.lookup_hash || txHash).replace("...", "")}`;
  const riskAccent = riskScoreColor(transactionRiskScore);
  const statusAccent = status === "Escalated" ? "#e5544b" : status === "Under Review" ? "#efa53b" : status === "Completed" ? "#5bb872" : "#5aa2e6";

  // Low-emphasis operational/system status indicators (top-right rail).
  const systemStatus = [
    { label: "Backend", value: backendConnected ? "Connected" : "Offline", icon: <DnsRoundedIcon />, tone: backendConnected ? "success" : "error" },
    { label: "Blockchain", value: blockchainVerified ? (blockchainSource === "hyperledger_fabric_cache" ? "Verified · Cached" : "Verified") : "Not Verified", icon: <HubRoundedIcon />, tone: blockchainVerified ? "success" : "default" },
    { label: "Ledger Source", value: fabricEnabled ? (fabricStatus?.health?.connected ? "Fabric · Live" : "Fabric · Unreachable") : "Seed Fallback", icon: <LayersRoundedIcon />, tone: fabricEnabled ? (fabricStatus?.health?.connected ? "success" : "warning") : "default" },
    { label: "Gemini", value: !aiConfigKnown ? "Checking" : aiEnabled ? (aiProviderError ? "Unavailable" : "On") : "Off", icon: <AutoAwesomeRoundedIcon />, tone: !aiConfigKnown ? "default" : aiEnabled ? (aiProviderError ? "warning" : "success") : "default" },
    { label: "AI Model", value: aiEnabled ? aiModelLabel : "—", icon: <MemoryRoundedIcon />, tone: "default" },
    { label: "Latency", value: processingTime, icon: <TimerRoundedIcon />, tone: "default" },
    { label: "Report", value: reportStatus, icon: <DescriptionRoundedIcon />, tone: reportStatus === "Ready" ? "success" : "default" },
  ];

  const dateFilters = [
    { value: "current", label: "Current Transaction" },
    { value: "today", label: "Today" },
    { value: "last_7", label: "Last 7 Days" },
    { value: "last_30", label: "Last 30 Days" },
    { value: "custom", label: "Custom Date Range" },
  ];

  return (
    <Container maxWidth="xl" sx={{ py: { xs: 2, md: 3 }, pb: 6 }}>
      <Stack spacing={2.5}>
        {/* Top bar: brand identity + slim system-status rail (low emphasis) */}
        <Stack
          direction={{ xs: "column", lg: "row" }}
          justifyContent="space-between"
          alignItems={{ xs: "flex-start", lg: "center" }}
          spacing={2}
        >
          <Stack direction="row" spacing={1.5} alignItems="center">
            <Box
              sx={{
                width: 42,
                height: 42,
                borderRadius: 2.5,
                display: "grid",
                placeItems: "center",
                background: `linear-gradient(135deg, ${alpha("#7cb75f", 0.25)}, ${alpha("#3d5d8a", 0.25)})`,
                border: `1px solid ${alpha("#8abb76", 0.3)}`,
              }}
            >
              <VisibilityRoundedIcon sx={{ color: "#9acd83", fontSize: 22 }} />
            </Box>
            <Box>
              <Typography variant="h5" sx={{ fontWeight: 750, lineHeight: 1.15 }}>
                BlockVision
              </Typography>
              <Typography variant="caption" color="text.secondary">
                AI-Powered Transaction Intelligence Platform
              </Typography>
            </Box>
          </Stack>

          <Paper
            variant="outlined"
            sx={{
              px: 2,
              py: 1,
              borderRadius: 2.5,
              border: `1px solid ${alpha("#8abb76", 0.14)}`,
              background: alpha("#0c1727", 0.55),
              width: { xs: "100%", lg: "auto" },
            }}
          >
            <Stack
              direction="row"
              alignItems="center"
              flexWrap="wrap"
              divider={<Box sx={{ width: "1px", height: 22, bgcolor: alpha("#8abb76", 0.14) }} />}
              sx={{ gap: { xs: 1.5, md: 2 } }}
            >
              <Tooltip
                title={
                  fabricEnabled
                    ? `Live Hyperledger Fabric reads (gateway: ${fabricStatus?.gateway_url || "n/a"}, timeout ${fabricStatus?.timeout_seconds ?? "?"}s). Falls back to seed data if unreachable.`
                    : "Reading from local seed data. Toggle on to read from Hyperledger Fabric."
                }
              >
                <FormControlLabel
                  sx={{ mr: 0, ml: 0, "& .MuiFormControlLabel-label": { fontSize: "0.7rem", fontWeight: 700, color: "text.secondary" } }}
                  control={
                    <Switch
                      size="small"
                      checked={fabricEnabled}
                      disabled={fabricBusy}
                      onChange={(event) => handleFabricToggle(event.target.checked)}
                    />
                  }
                  label="Fabric"
                />
              </Tooltip>
              <Tooltip
                title={
                  aiToggleEnabled
                    ? `Gemini narration is enabled (model: ${aiModel || "n/a"}). Toggle off to avoid AI credits during test runs.`
                    : "Gemini narration is disabled. Investigations use deterministic template fallback and spend no AI credits."
                }
              >
                <FormControlLabel
                  sx={{ mr: 0, ml: 0, "& .MuiFormControlLabel-label": { fontSize: "0.7rem", fontWeight: 700, color: "text.secondary" } }}
                  control={
                    <Switch
                      size="small"
                      checked={aiToggleEnabled}
                      disabled={aiBusy}
                      onChange={(event) => handleAiToggle(event.target.checked)}
                    />
                  }
                  label="Gemini"
                />
              </Tooltip>
              {systemStatus.map((item) => (
                <StatusPill key={item.label} icon={item.icon} label={item.label} value={item.value} tone={item.tone} />
              ))}
            </Stack>
          </Paper>
        </Stack>

        {/* Search toolbar — compact, single row */}
        <Paper
          sx={{
            p: { xs: 1.25, md: 1.5 },
            borderRadius: 2.5,
            border: `1px solid ${alpha("#8abb76", 0.18)}`,
            background: alpha("#0f1c33", 0.7),
            backdropFilter: "blur(12px)",
            boxShadow: "0 8px 22px rgba(3, 9, 19, 0.35)",
          }}
        >
          <Stack direction={{ xs: "column", md: "row" }} spacing={1.25} alignItems={{ md: "center" }}>
            <TextField
              fullWidth
              size="small"
              value={txHash}
              onChange={(event) => setTxHash(event.target.value)}
              placeholder="Search transaction hash (e.g. 0xseed001)"
              onKeyDown={(event) => {
                if (event.key === "Enter") lookup();
              }}
              InputProps={{
                startAdornment: <SearchRoundedIcon sx={{ mr: 1, color: "text.secondary" }} />,
                sx: {
                  borderRadius: 2,
                  bgcolor: alpha("#081325", 0.72),
                  "& input": { fontFamily: "var(--font-jetbrains-mono), monospace", fontSize: 13 },
                },
              }}
            />
            <Select
              size="small"
              value={audience}
              onChange={(event) => setAudience(event.target.value)}
              sx={{ borderRadius: 2, bgcolor: alpha("#081325", 0.72), minWidth: { xs: "100%", md: 210 } }}
            >
              {audienceOptions.map((item) => (
                <MenuItem key={item.value} value={item.value}>
                  {item.label}
                </MenuItem>
              ))}
            </Select>
            <Stack direction="row" spacing={1} sx={{ flexShrink: 0 }}>
              <Button onClick={() => lookup()} disabled={lookupLoading} startIcon={<SearchRoundedIcon />}>
                Investigate
              </Button>
              <Button
                variant="outlined"
                color="inherit"
                onClick={() => exportReport(30)}
                disabled={exporting || !investigation?.customer?.client_id}
                startIcon={<DownloadRoundedIcon />}
              >
                Export Report
              </Button>
            </Stack>
          </Stack>
          {lookupLoading && <LinearProgress sx={{ borderRadius: 999, height: 4, mt: 1.25 }} />}
        </Paper>

        {/* Hero summary — the visually dominant elements of the page */}
        <Grid container spacing={2}>
          <Grid item xs={12} sm={4}>
            <HeroStat
              label="Investigation ID"
              value={investigationId}
              icon={<FactCheckRoundedIcon />}
              accent="#8aa8d6"
              mono
              sublabel={investigation ? `Audience · ${AUDIENCE_ROLE_LABELS[normalizeAudience(audience)] || toLabel(audience)}` : "Awaiting investigation"}
            />
          </Grid>
          <Grid item xs={12} sm={4}>
            <HeroStat
              label="Transaction Risk Score"
              value={formatNumber(transactionRiskScore, "0")}
              suffix="/ 100"
              icon={<PolicyRoundedIcon />}
              accent={riskAccent}
              focal
              sublabel={investigation ? toLabel(investigation?.transaction_risk?.level || status) : "No score yet"}
            />
          </Grid>
          <Grid item xs={12} sm={4}>
            <HeroStat
              label="Case Status"
              value={status}
              icon={<ShieldRoundedIcon />}
              accent={statusAccent}
              sublabel={confidence ? `Confidence · ${Math.max(1, Math.min(99, confidence))}%` : undefined}
            />
          </Grid>
        </Grid>

        {error && (
          <Alert severity="error" icon={<ErrorOutlineRoundedIcon />}>
            {error}
          </Alert>
        )}

        <PipelineTracker items={progressSteps} loading={lookupLoading} />

        <Box
          sx={{
            borderBottom: `1px solid ${alpha("#8ab979", 0.16)}`,
          }}
        >
          <Tabs
            value={tab}
            onChange={(_, value) => setTab(value)}
            variant="scrollable"
            scrollButtons="auto"
            sx={{
              "& .MuiTabs-indicator": { backgroundColor: "#7cb75f" },
            }}
          >
            {TABS.map((item) => (
              <Tab key={item} label={item} />
            ))}
          </Tabs>
        </Box>

        {!investigation && !lookupLoading && (
          <WorkbenchCard title="No Active Investigation">
            <Typography variant="body2" color="text.secondary">
              Search a transaction hash and run investigation to load case workflow, evidence, and risk analysis.
            </Typography>
          </WorkbenchCard>
        )}

        {investigation && tab === 0 && (
          <Grid container spacing={1.5}>
            <Grid item xs={12}>
              <Grid container spacing={1.5}>
                <Grid item xs={6} md={3}>
                  <StatTile
                    label="Risk Level"
                    value={toLabel(investigation?.transaction_risk?.level || status)}
                    icon={<PolicyRoundedIcon />}
                    accent={riskAccent}
                  />
                </Grid>
                <Grid item xs={6} md={3}>
                  <StatTile
                    label="Investigation Status"
                    value={status}
                    icon={<ShieldRoundedIcon />}
                    accent={statusAccent}
                  />
                </Grid>
                <Grid item xs={6} md={3}>
                  <StatTile
                    label="Wallet Address"
                    value={shortHash(tx.wallet || tx.wallet_address || tx.from_wallet || tx.sender_wallet)}
                    icon={<HubRoundedIcon />}
                    accent="#8aa8d6"
                    mono
                  />
                </Grid>
                <Grid item xs={6} md={3}>
                  <StatTile
                    label="Blockchain Network"
                    value={tx.network || "Hyperledger Fabric"}
                    icon={<LayersRoundedIcon />}
                    accent="#8aa8d6"
                  />
                </Grid>
              </Grid>
            </Grid>
            <Grid item xs={12} lg={8}>
              <Stack spacing={1.5}>
                <WorkbenchCard title="Transaction Summary" icon={<FactCheckRoundedIcon />}>
                  <Grid container spacing={1.1}>
                    {[
                      ["Hash", shortHash(investigation.lookup_hash || tx.hash || txHash)],
                      ["Wallet", shortHash(tx.wallet || tx.wallet_address || tx.from_wallet || tx.sender_wallet)],
                      ["Client", customer.client_id || customer.customer_id || "N/A"],
                      ["Amount (tokenised deposit)", formatAmount(tx.amount, tx.token)],
                      ["Token", tx.token || "N/A"],
                      ["Method", tx.method_signature || tx.method || "N/A"],
                      ["Counterparty", shortHash(tx.counterparty || tx.to_address)],
                      ["Network", tx.network || "Hyperledger Fabric"],
                      ["Block Number", formatNumber(tx.block_number)],
                      ["Timestamp", formatDateTime(tx.datetime || investigation.query_timestamp)],
                      ["Settlement Ref", tx.settlement_reference || "N/A"],
                      ["Oracle Status", tx.oracle_status || investigation.reconciliation?.oracle_status || "N/A"],
                    ].map(([label, value]) => (
                      <Grid key={label} item xs={12} sm={6} md={4}>
                        <Typography variant="caption" color="text.secondary">
                          {label}
                        </Typography>
                        <Typography variant="body2" sx={{ fontWeight: 570, wordBreak: "break-word" }}>
                          {value}
                        </Typography>
                      </Grid>
                    ))}
                  </Grid>
                </WorkbenchCard>

                <WorkbenchCard title="Triggered Deterministic Rules" icon={<GavelRoundedIcon />} action={<Chip size="small" label={`${triggeredRules.length} Triggered`} />}>
                  {triggeredRules.length === 0 ? (
                    <Typography variant="body2" color="text.secondary">
                      No deterministic rules fired for this investigation case.
                    </Typography>
                  ) : (
                    <Grid container spacing={1}>
                      {triggeredRules.map((rule, index) => (
                        <Grid item xs={12} md={6} key={`${rule.code || "RULE"}-${index}`}>
                          <Paper
                            variant="outlined"
                            sx={{
                              p: 1.2,
                              borderRadius: 2.2,
                              bgcolor: alpha("#081325", 0.7),
                              borderColor: alpha("#8ab975", 0.26),
                            }}
                          >
                            <Stack direction="row" justifyContent="space-between" spacing={1}>
                              <Typography variant="body2" sx={{ fontWeight: 700 }}>
                                {rule.code || `RULE-${index + 1}`}
                              </Typography>
                              <Chip size="small" label={rule.severity || "Medium"} color={severityTone(rule.severity)} />
                            </Stack>
                            <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 0.4 }}>
                              Score Contribution: +{formatNumber(rule.score ?? rule.score_contribution ?? 0, "0")}
                            </Typography>
                            <Typography variant="body2" sx={{ mt: 0.5 }}>
                              {rule.description || rule.name || "Rule triggered due to deterministic threshold breach."}
                            </Typography>
                            <RuleEvidence rule={rule} />
                          </Paper>
                        </Grid>
                      ))}
                    </Grid>
                  )}
                </WorkbenchCard>

                <Accordion
                  defaultExpanded
                  sx={{
                    borderRadius: "14px !important",
                    border: `1px solid ${alpha("#88b973", 0.2)}`,
                    background: alpha("#101b31", 0.6),
                  }}
                >
                  <AccordionSummary>
                    <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                      AI Narrative
                    </Typography>
                  </AccordionSummary>
                  <AccordionDetails>
                    <Stack spacing={1}>
                      {!aiEnabled && (
                        <Alert severity="info" icon={<AutoAwesomeRoundedIcon fontSize="inherit" />}>
                          AI narration is disabled. Using predefined deterministic fallback narrative (no Gemini credits consumed).
                        </Alert>
                      )}
                      {aiEnabled && aiProviderError && (
                        <Alert severity="error" icon={<AutoAwesomeRoundedIcon fontSize="inherit" />}>
                          {aiProvider} narrative generation failed
                          {aiFallbackReason ? ` (${aiFallbackReason})` : ""}. The provider is
                          unreachable or not responding. The deterministic risk assessment below
                          remains valid — retry the investigation, or turn AI off to use the
                          deterministic summary.
                        </Alert>
                      )}
                      <Typography variant="body2">
                        <strong>Summary:</strong> {investigation.summary || "Transaction and customer context indicate elevated compliance risk requiring guided analyst review."}
                      </Typography>
                      <Typography variant="body2">
                        <strong>Findings:</strong> {triggeredRules[0]?.description || triggeredRules[0]?.name || "Deterministic rule triggers and historical variance indicate atypical financial behavior."}
                      </Typography>
                      <Typography variant="body2">
                        <strong>Evidence:</strong> {formatNumber(triggeredRules.length, "0")} rules, {formatNumber(timeline.length, "0")} timeline events, and {formatNumber(investigation.historical_transactions?.tx_count, "0")} historical records.
                      </Typography>
                      <Typography variant="body2">
                        <strong>Recommendation:</strong> {investigation.recommendations?.[0]?.action || "Escalate to Compliance Officer for second-line review and report pack generation."}
                      </Typography>
                      <Typography variant="body2">
                        <strong>Confidence:</strong> {Math.max(1, Math.min(99, confidence))}%
                      </Typography>
                      {narrativeResponse?.narrative?.text && !aiProviderError && (
                        <Paper variant="outlined" sx={{ p: 1.2, borderRadius: 2.2, borderColor: alpha("#8abb76", 0.24), bgcolor: alpha("#091429", 0.68) }}>
                          <Typography variant="caption" color="text.secondary">
                            Structured AI Output
                          </Typography>
                          <Box sx={{ mt: 0.5, maxHeight: 320, overflowY: "auto", pr: 0.5 }}>
                            <MarkdownText text={narrativeResponse.narrative.text} color="text.primary" />
                          </Box>
                        </Paper>
                      )}
                    </Stack>
                  </AccordionDetails>
                </Accordion>
              </Stack>
            </Grid>

            <Grid item xs={12} lg={4}>
              <Stack spacing={1.5}>
                <WorkbenchCard title="Customer Profile & Business Context" icon={<FactCheckRoundedIcon />}>
                  <Stack spacing={0.8}>
                    {[
                      ["Customer Name", customer.name || customer.customer_name || customer.client_id || "N/A"],
                      ["KYC Status", customer.kyc_status || "N/A"],
                      ["Risk Tier", customer.risk_tier || "N/A"],
                      ["Relationship Manager", customer.relationship_manager || "N/A"],
                      ["Daily Transaction Limit", customer.daily_limit ? formatAmount(customer.daily_limit, customer.token || tx.token) : "N/A"],
                      ["Expected Activity Window", formatExpectedWindow(customer.expected_window_start, customer.expected_window_end)],
                      ["Historical Behaviour Pattern", customer.expected_behaviour?.description || "N/A"],
                      ["Customer Segment", customer.segment || "N/A"],
                    ].map(([label, value]) => (
                      <Stack direction="row" justifyContent="space-between" key={label}>
                        <Typography variant="caption" color="text.secondary">
                          {label}
                        </Typography>
                        <Typography variant="caption" sx={{ fontWeight: 620, maxWidth: "56%", textAlign: "right" }}>
                          {value}
                        </Typography>
                      </Stack>
                    ))}
                  </Stack>
                </WorkbenchCard>

                <WorkbenchCard title="Composite Risk Score" icon={<PolicyRoundedIcon />} action={<Chip size="small" color={riskTone(overallRiskScore)} label={`${overallRiskScore}/100`} />}>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                    Deterministic scoring engine output with historical context and ledger verification influence.
                  </Typography>
                  <HorizontalBars
                    items={riskBreakdown.map((item) => ({
                      label: item.label,
                      value: item.value,
                      display: `${formatNumber(item.value, "0")}/100`,
                      color: item.color,
                    }))}
                  />
                </WorkbenchCard>

                <WorkbenchCard title="Recommendations & Quick Actions" icon={<ShieldRoundedIcon />}>
                  <Stack spacing={0.7}>
                    <Typography variant="body2">
                      {investigation.recommendations?.[0]?.action || "Escalate case and generate regulatory report package."}
                    </Typography>
                    <Button fullWidth startIcon={<DescriptionRoundedIcon />} onClick={() => exportReport(30)} disabled={exporting}>
                      Generate Investigation Report
                    </Button>
                    <Button fullWidth variant="outlined" color="inherit" startIcon={<DownloadRoundedIcon />}>
                      Download Evidence Pack
                    </Button>
                    <Button fullWidth variant="outlined" color="inherit" startIcon={<LaunchRoundedIcon />}>
                      Open Ledger Explorer
                    </Button>
                    <Button fullWidth variant="outlined" color="inherit" startIcon={<ShieldRoundedIcon />}>
                      Escalate Case
                    </Button>
                    <Button fullWidth variant="outlined" color="inherit" startIcon={<IosShareRoundedIcon />}>
                      Share Investigation
                    </Button>
                  </Stack>
                </WorkbenchCard>
              </Stack>
            </Grid>
          </Grid>
        )}

        {investigation && tab === 2 && (
          <WorkbenchCard title="Transactions">
            <Stack spacing={1.2}>
              <Stack direction={{ xs: "column", md: "row" }} spacing={0.8}>
                {dateFilters.map((filter) => (
                  <Chip
                    key={filter.value}
                    label={filter.label}
                    clickable
                    color={txFilter === filter.value ? "primary" : "default"}
                    onClick={() => setTxFilter(filter.value)}
                    variant={txFilter === filter.value ? "filled" : "outlined"}
                  />
                ))}
              </Stack>

              {txFilter === "custom" && (
                <Stack direction={{ xs: "column", md: "row" }} spacing={1}>
                  <TextField
                    type="date"
                    label="From"
                    size="small"
                    value={customDateFrom}
                    onChange={(event) => setCustomDateFrom(event.target.value)}
                    InputLabelProps={{ shrink: true }}
                  />
                  <TextField
                    type="date"
                    label="To"
                    size="small"
                    value={customDateTo}
                    onChange={(event) => setCustomDateTo(event.target.value)}
                    InputLabelProps={{ shrink: true }}
                  />
                  <Button onClick={() => lookup()} startIcon={<SearchRoundedIcon />}>
                    Apply Filter
                  </Button>
                </Stack>
              )}

              <Stack direction={{ xs: "column", sm: "row" }} spacing={1} alignItems={{ sm: "center" }}>
                <Button
                  variant="contained"
                  startIcon={<AutoAwesomeRoundedIcon />}
                  onClick={generatePeriodNarrative}
                  disabled={!aiEnabled || periodNarrativeLoading || txFilter === "custom" || txFilter === "current"}
                >
                  {periodNarrativeLoading ? "Generating…" : "Generate AI Narrative"}
                </Button>
                <Typography variant="caption" color="text.secondary">
                  {aiEnabled
                    ? "Gemini reviews this customer's behaviour and consumer risk over the selected range."
                    : "Enable Gemini (AI toggle) to generate a behaviour narrative."}
                </Typography>
              </Stack>

              {periodNarrativeError && (
                <Alert severity={periodNarrative?.ai_enabled === false ? "info" : "error"}>
                  {periodNarrativeError}
                </Alert>
              )}

              {periodNarrative?.combined_risk && (
                <Paper variant="outlined" sx={{ p: 1.5, borderRadius: 2 }}>
                  <Stack spacing={1}>
                    <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                      <Chip
                        label={`Combined Overall Investigation Risk: ${formatNumber(periodNarrative.combined_risk.score, "0")}`}
                        color={
                          periodNarrative.combined_risk.score > 75
                            ? "error"
                            : periodNarrative.combined_risk.score > 55
                            ? "warning"
                            : "success"
                        }
                      />
                      <Chip
                        size="small"
                        variant="outlined"
                        label={`Level: ${toLabel(periodNarrative.combined_risk.level || "n/a")}`}
                      />
                      <Chip
                        size="small"
                        variant="outlined"
                        label={`Avg ${formatNumber(periodNarrative.combined_risk.avg_score, "0")} · Max ${formatNumber(periodNarrative.combined_risk.max_score, "0")}`}
                      />
                      <Chip
                        size="small"
                        variant="outlined"
                        label={`${periodNarrative.record_count} transactions`}
                      />
                      {periodNarrative?.narrative?.mode === "gemini_flash" && periodNarrative?.narrative?.model && (
                        <Chip
                          size="small"
                          variant="outlined"
                          label={`Model: ${periodNarrative.narrative.model}`}
                        />
                      )}
                    </Stack>

                    <Box>
                      <Typography variant="caption" color="text.secondary" sx={{ display: "block", mb: 0.6 }}>
                        Rule Engine Signals (period)
                      </Typography>
                      <Stack direction="row" spacing={0.8} alignItems="center" flexWrap="wrap">
                        {(periodNarrative.top_faults || []).slice(0, 6).map((fault, index) => (
                          <Tooltip
                            key={`${fault.code || "RULE"}-${index}`}
                            title={`${fault.name || "Rule"} · ${fault.count || 0} occurrence(s)`}
                          >
                            <Chip
                              size="small"
                              variant="outlined"
                              color={severityTone(fault.severity)}
                              label={`${fault.code || "RULE"} ×${fault.count || 0}`}
                            />
                          </Tooltip>
                        ))}
                        {(!periodNarrative.top_faults || periodNarrative.top_faults.length === 0) && (
                          <Typography variant="caption" color="text.secondary">
                            No recurring deterministic faults found in this range.
                          </Typography>
                        )}
                      </Stack>
                    </Box>

                    {periodNarrative?.narrative?.text ? (
                      <Stack spacing={0.8}>
                        <Typography variant="subtitle2" sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
                          <AutoAwesomeRoundedIcon fontSize="small" color="primary" />
                          {periodNarrative?.narrative?.mode === "gemini_flash"
                            ? "AI Behaviour Narrative"
                            : "Structured Period Narrative"}
                          {periodNarrative.narrative.audience_label ? ` · ${periodNarrative.narrative.audience_label}` : ""}
                        </Typography>
                        {periodNarrative?.narrative?.mode === "error" && (
                          <Alert severity="warning" sx={{ py: 0 }}>
                            Gemini is currently unavailable ({periodNarrative?.narrative?.fallback_reason || "provider error"}).
                            Showing deterministic, rule-engine-backed period narrative.
                          </Alert>
                        )}
                        <MarkdownText text={periodNarrative.narrative.text} />
                      </Stack>
                    ) : periodNarrative?.ai_enabled && !periodNarrativeError ? (
                      <Typography variant="body2" color="text.secondary">
                        AI narrative unavailable for this range.
                      </Typography>
                    ) : null}
                  </Stack>
                </Paper>
              )}

              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Date</TableCell>
                    <TableCell>Transaction Hash</TableCell>
                    <TableCell>Amount</TableCell>
                    <TableCell>Method</TableCell>
                    <TableCell>Risk Score</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Evidence</TableCell>
                    <TableCell>Narrative</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {transactionRows.map((row, index) => (
                    <TableRow key={`${row.date || "tx"}-${index}`}>
                      <TableCell>{formatDateTime(row.date)}</TableCell>
                      <TableCell>
                        {row.hash && row.hash !== "—" ? (
                          <Tooltip title={`${row.hash} (click to copy)`}>
                            <Box
                              component="span"
                              onClick={() => navigator.clipboard?.writeText(row.hash)}
                              sx={{
                                fontFamily: "monospace",
                                fontSize: "0.72rem",
                                cursor: "pointer",
                                display: "inline-flex",
                                alignItems: "center",
                                gap: 0.4,
                                "&:hover": { color: "primary.main" },
                              }}
                            >
                              {shortHash(row.hash)}
                              <ContentCopyRoundedIcon sx={{ fontSize: 13 }} />
                            </Box>
                          </Tooltip>
                        ) : (
                          <Typography variant="caption" color="text.secondary">—</Typography>
                        )}
                      </TableCell>
                      <TableCell>{row.amount}</TableCell>
                      <TableCell>{row.method}</TableCell>
                      <TableCell>
                        {row.risk == null ? (
                          <Typography variant="caption" color="text.secondary">—</Typography>
                        ) : (
                          <Chip size="small" label={formatNumber(row.risk, "0")} color={row.risk > 75 ? "error" : row.risk > 55 ? "warning" : "success"} />
                        )}
                      </TableCell>
                      <TableCell>{row.status}</TableCell>
                      <TableCell>{row.evidence}</TableCell>
                      <TableCell>{row.narrative}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Stack>
          </WorkbenchCard>
        )}

        {investigation && tab === 1 && (
          <Grid container spacing={1.5}>
            <Grid item xs={12} lg={7}>
              <WorkbenchCard title="Weighted Risk Contributions">
                <HorizontalBars
                  items={riskBreakdown.map((item) => ({
                    label: item.label,
                    value: item.value,
                    display: `${formatNumber(item.value, "0")} (${item.evidence})`,
                    color: item.color,
                  }))}
                />
              </WorkbenchCard>
            </Grid>
            <Grid item xs={12} lg={5}>
              <WorkbenchCard title="Risk Dimensions">
                <Sparkline values={trendValues} label="Transaction → Behaviour → Customer → Overall" />
              </WorkbenchCard>
            </Grid>
            <Grid item xs={12} lg={6}>
              <WorkbenchCard title="Rule Contributions">
                <HorizontalBars
                  items={(triggeredRules.length ? triggeredRules : [{ code: "BASELINE", score: transactionRiskScore, severity: "medium" }])
                    .slice(0, 7)
                    .map((rule, index) => ({
                      label: rule.code || `RULE-${index + 1}`,
                      value: Math.min(100, Math.max(4, Number(rule.score ?? rule.score_contribution ?? 0) * 5)),
                      display: `+${formatNumber(rule.score ?? rule.score_contribution ?? 0, "0")}`,
                      color: severityTone(rule.severity) === "error" ? "#e05e5e" : severityTone(rule.severity) === "warning" ? "#d8923c" : "#4ca36d",
                    }))}
                />
              </WorkbenchCard>
            </Grid>
            <Grid item xs={12} lg={6}>
              <WorkbenchCard title="Confidence & Explainability">
                <Stack spacing={0.8}>
                  <Typography variant="body2">
                    Confidence Level: <strong>{Math.max(1, Math.min(99, confidence))}%</strong>
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Every score is traceable to deterministic rules, historical behavior windows, and ledger integrity checks.
                  </Typography>
                  {riskBreakdown.map((item) => (
                    <Paper key={item.label} variant="outlined" sx={{ p: 0.8, borderRadius: 2, bgcolor: alpha("#081325", 0.68), borderColor: alpha("#86b573", 0.24) }}>
                      <Typography variant="caption" sx={{ fontWeight: 620 }}>
                        {item.label}
                      </Typography>
                      <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                        Evidence Basis: {item.evidence}
                      </Typography>
                    </Paper>
                  ))}
                </Stack>
              </WorkbenchCard>
            </Grid>
          </Grid>
        )}

        {investigation && tab === 5 && (
          <WorkbenchCard title="Case Timeline">
            <Stack spacing={1}>
              {timeline.length === 0 && (
                <Typography variant="body2" color="text.secondary">
                  No chronological activity available for this case.
                </Typography>
              )}
              {timeline.map((item, index) => (
                <Paper
                  key={`${item.event || "event"}-${index}`}
                  variant="outlined"
                  sx={{
                    p: 1.1,
                    borderRadius: 2.2,
                    borderColor: index === 0 ? alpha("#db8a46", 0.5) : alpha("#86b474", 0.24),
                    bgcolor: alpha("#081325", 0.72),
                  }}
                >
                  <Stack direction="row" justifyContent="space-between" spacing={1}>
                    <Stack direction="row" spacing={0.8} alignItems="center">
                      <TimelineRoundedIcon sx={{ fontSize: 17, color: index === 0 ? "warning.main" : "text.secondary" }} />
                      <Typography variant="body2" sx={{ fontWeight: 650 }}>
                        {toLabel(item.event || "event")}
                      </Typography>
                      {index === 0 && <Chip size="small" label="Trigger Event" color="warning" />}
                    </Stack>
                    <Typography variant="caption" color="text.secondary">
                      {formatDateTime(item.timestamp)}
                    </Typography>
                  </Stack>
                  <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: "block" }}>
                    {JSON.stringify(item.details || {})}
                  </Typography>
                </Paper>
              ))}
            </Stack>
          </WorkbenchCard>
        )}

        {investigation && tab === 3 && (
          <Grid container spacing={1.5}>
            <Grid item xs={12} lg={6}>
              <WorkbenchCard title="Hyperledger Fabric Ledger Context">
                <Stack spacing={0.8}>
                  {[
                    ["Ledger", tx.network || "Hyperledger Fabric"],
                    ["From Wallet", shortHash(tx.wallet || tx.from)],
                    ["Contract", shortHash(tx.to_address || tx.contract_id)],
                    ["Method", tx.method_signature || tx.method || "N/A"],
                    ["Counterparty", shortHash(tx.counterparty)],
                    ["Block Number", formatNumber(tx.block_number)],
                    ["Transaction Proof", shortHash(tx.transaction_id || investigation.lookup_hash)],
                    ["Settlement Reference", tx.settlement_reference || "N/A"],
                    ["Verification Status", blockchainVerified ? "Verified" : "Not Verified"],
                  ].map(([label, value]) => (
                    <Stack key={label} direction="row" justifyContent="space-between">
                      <Typography variant="caption" color="text.secondary">
                        {label}
                      </Typography>
                      <Typography variant="caption" sx={{ fontWeight: 620, maxWidth: "58%", textAlign: "right" }}>
                        {value}
                      </Typography>
                    </Stack>
                  ))}
                </Stack>
              </WorkbenchCard>
            </Grid>
            <Grid item xs={12} lg={6}>
              <WorkbenchCard title="Settlement Verification Flow">
                <Stack spacing={0.8}>
                  {[
                    "Domain authorization validated",
                    "Participant signatures verified",
                    "Contract state transition confirmed",
                    "Hyperledger Fabric transaction verified",
                    "Deterministic reconciliation complete",
                  ].map((item) => {
                    // Steps that depend on an actual on-chain confirmation must
                    // not show a green tick in seed mode (Fabric toggle off) or
                    // when verification hasn't happened.
                    const chainDependent =
                      item === "Hyperledger Fabric transaction verified" ||
                      item === "Contract state transition confirmed" ||
                      item === "Deterministic reconciliation complete";
                    const done = chainDependent ? blockchainVerified : true;
                    return (
                      <Stack key={item} direction="row" spacing={0.8} alignItems="center">
                        {done ? (
                          <CheckCircleRoundedIcon sx={{ fontSize: 16, color: "success.main" }} />
                        ) : (
                          <RadioButtonUncheckedRoundedIcon sx={{ fontSize: 16, color: "text.disabled" }} />
                        )}
                        <Typography variant="body2" sx={{ color: done ? "text.primary" : "text.secondary" }}>
                          {item}
                          {!done && chainDependent ? " (pending — Hyperledger disabled)" : ""}
                        </Typography>
                      </Stack>
                    );
                  })}
                </Stack>
              </WorkbenchCard>
            </Grid>
          </Grid>
        )}

        {investigation && tab === 4 && (
          <WorkbenchCard title="Evidence Repository">
            <Stack spacing={1}>
              {[
                ["Decoded Transaction Payload", "JSON", true],
                ["Ledger Proof", "JSON", blockchainVerified],
                ["Rule Evaluation", "PDF", triggeredRules.length > 0],
                ["Customer History", "CSV", Boolean(investigation.historical_transactions)],
                ["AI Reasoning", "TXT", Boolean(narrativeResponse?.narrative?.text)],
                ["Audit Logs", "LOG", true],
                ["Supporting Artifacts", "ZIP", true],
              ].map(([label, kind, enabled]) => (
                <Paper key={label} variant="outlined" sx={{ p: 1, borderRadius: 2.1, borderColor: alpha("#89b875", 0.24), bgcolor: alpha("#081325", 0.7) }}>
                  <Stack direction="row" justifyContent="space-between" alignItems="center">
                    <Stack direction="row" spacing={0.8} alignItems="center">
                      <GavelRoundedIcon sx={{ fontSize: 16, color: "text.secondary" }} />
                      <Typography variant="body2">{label}</Typography>
                    </Stack>
                    <Stack direction="row" spacing={0.8} alignItems="center">
                      <Chip size="small" label={kind} />
                      <Button size="small" disabled={!enabled} startIcon={<DownloadRoundedIcon />}>
                        Download
                      </Button>
                    </Stack>
                  </Stack>
                </Paper>
              ))}
            </Stack>
          </WorkbenchCard>
        )}

        {investigation && tab === 6 && (
          <WorkbenchCard title="Reports">
            <Stack spacing={1.1}>
              <Typography variant="body2" color="text.secondary">
                One-click report generation by investigation period with deterministic evidence and structured AI context. The 30-day report is a formal audit report for regulatory submission and is restricted to the FCA Examiner audience.
              </Typography>
              <Grid container spacing={1}>
                {[
                  ["Current Transaction", 1],
                  ["Current Day", 1],
                  ["Last 7 Days", 7],
                  ...(normalizeAudience(audience) === "fca_examiner" ? [["30-Day Regulatory Audit", 30]] : []),
                ].map(([label, days]) => (
                  <Grid item xs={12} sm={6} md={3} key={label}>
                    <Button fullWidth onClick={() => exportReport(days)} disabled={exporting} startIcon={<DescriptionRoundedIcon />}>
                      {label}
                    </Button>
                  </Grid>
                ))}
              </Grid>
              {normalizeAudience(audience) !== "fca_examiner" && (
                <Typography variant="caption" color="text.secondary">
                  Switch the audience to <b>FCA Examiner</b> to generate the 30-day regulatory audit report for submission.
                </Typography>
              )}

              <Divider />

              <Stack direction={{ xs: "column", md: "row" }} spacing={1}>
                <TextField
                  type="date"
                  size="small"
                  label="Custom From"
                  value={customDateFrom}
                  onChange={(event) => setCustomDateFrom(event.target.value)}
                  InputLabelProps={{ shrink: true }}
                />
                <TextField
                  type="date"
                  size="small"
                  label="Custom To"
                  value={customDateTo}
                  onChange={(event) => setCustomDateTo(event.target.value)}
                  InputLabelProps={{ shrink: true }}
                />
                <Button onClick={() => exportReport(customRangeDays)} disabled={exporting} startIcon={<DescriptionRoundedIcon />}>
                  Generate Custom Range Report
                </Button>
              </Stack>
            </Stack>
          </WorkbenchCard>
        )}

        <Box
          sx={{
            position: "fixed",
            right: 16,
            bottom: 14,
            width: 10,
            height: 10,
            borderRadius: "50%",
            bgcolor: "success.main",
            boxShadow: "0 0 0 0 rgba(124,183,95,0.72)",
            animation: "pulse 2.6s infinite",
            "@keyframes pulse": {
              "0%": { boxShadow: "0 0 0 0 rgba(124,183,95,0.7)" },
              "70%": { boxShadow: "0 0 0 10px rgba(124,183,95,0)" },
              "100%": { boxShadow: "0 0 0 0 rgba(124,183,95,0)" },
            },
          }}
        />

        <Box
          component="footer"
          sx={{
            mt: 2,
            pt: 2.5,
            pb: 1,
            borderTop: `1px solid ${alpha("#8abb76", 0.16)}`,
          }}
        >
          <Stack direction="row" spacing={1.2} alignItems="center" justifyContent="center">
            <Box
              sx={{
                width: 26,
                height: 26,
                borderRadius: 1.8,
                display: "grid",
                placeItems: "center",
                background: `linear-gradient(135deg, ${alpha("#7cb75f", 0.25)}, ${alpha("#3d5d8a", 0.25)})`,
                border: `1px solid ${alpha("#8abb76", 0.3)}`,
              }}
            >
              <ShieldRoundedIcon sx={{ color: "#9acd83", fontSize: 15 }} />
            </Box>
            <Typography variant="caption" color="text.secondary" sx={{ letterSpacing: "0.01em" }}>
              Designed &amp; Developed by{" "}
              <Box component="span" sx={{ fontWeight: 700, color: "primary.light" }}>
                Team BlockBusters
              </Box>{" "}
              · LBG Reboot 2026
            </Typography>
          </Stack>
        </Box>
      </Stack>
    </Container>
  );
}
