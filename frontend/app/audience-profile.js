const DEFAULT_AUDIENCE = "compliance_officer";

const FALLBACK_PROFILE = {
  id: DEFAULT_AUDIENCE,
  label: "Compliance Officer",
  information_visibility: {
    show_triggered_rules: true,
    show_rule_execution_trace: true,
    show_evidence_details: true,
    show_internal_model_details: true,
    show_reconciliation_detail: true,
    evidence_detail_level: "full",
  },
  terminology: {
    risk_summary_title: "Risk Summary",
    rules_title: "Triggered Rules",
    timeline_title: "Investigation Timeline",
    evidence_label: "Evidence",
    recommended_action_label: "Recommended Action",
  },
};

const AUDIENCE_ALIASES = {
  external_auditor: "internal_auditor",
  auditor: "internal_auditor",
};

export function normalizeAudience(audience) {
  const key = String(audience || "").trim().toLowerCase();
  return AUDIENCE_ALIASES[key] || key || DEFAULT_AUDIENCE;
}

export function audienceOptionsFromProfiles(profiles) {
  if (!Array.isArray(profiles) || profiles.length === 0) {
    return [{ value: FALLBACK_PROFILE.id, label: FALLBACK_PROFILE.label }];
  }
  return profiles.map((profile) => ({
    value: profile.id,
    label: profile.label,
  }));
}

export function getAudienceProfile(audience, profiles) {
  const normalized = normalizeAudience(audience);
  const items = Array.isArray(profiles) ? profiles : [];
  const matched = items.find((profile) => profile?.id === normalized);
  return matched || FALLBACK_PROFILE;
}

export function recommendationForAudience(recommendations, audience) {
  const normalized = normalizeAudience(audience);
  const list = Array.isArray(recommendations) ? recommendations : [];
  return list.find((item) => normalizeAudience(item?.audience) === normalized) || null;
}
