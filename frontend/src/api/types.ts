export type FindingType =
  | "directly_observed_fact"
  | "provider_reported_info"
  | "derived_conclusion"
  | "ai_interpretation";

export type VerificationStatus = "verified" | "partial" | "unverified" | "disputed";

export type ConfidenceLevel = "VERIFIED" | "HIGH" | "MEDIUM" | "LOW" | "UNVERIFIED";

export interface IntelligenceFinding {
  finding_id: string;
  finding_type: FindingType;
  source_name: string;
  source_reference: string;
  observed_at: string | null;
  collected_at: string;
  verification_status: VerificationStatus;
  confidence_level: ConfidenceLevel;
  data: Record<string, unknown>;
  limitations: string[];
  service_origin?: string | null;
  investigation_id?: string | null;
  supporting_finding_ids?: string[];
}

export interface UserResponse {
  id: string;
  email: string;
  username: string;
  role: string;
  status: string;
  mfa_enabled: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  session_id: string;
}

export interface SessionResponse {
  id: string;
  user_agent: string | null;
  ip_address: string | null;
  expires_at: string;
  revoked_at: string | null;
  created_at: string;
}

export interface IdentityResponse {
  success: boolean;
  identifier_type: string;
  normalized_value: string;
  is_valid: boolean;
  metadata: Record<string, unknown>;
  findings: IntelligenceFinding[];
  limitations: string[];
}

export interface DeviceResponse {
  id: string;
  owner_user_id: string;
  device_name: string;
  device_type: string;
  is_active: boolean;
  created_at: string;
}

export interface ConsentResponse {
  id: string;
  user_id: string;
  device_id: string | null;
  purpose: string;
  consent_version: string;
  granted_at: string;
  expires_at: string;
  revoked_at: string | null;
}

export interface LocationSessionResponse {
  id: string;
  user_id: string;
  device_id: string;
  consent_id: string;
  status: string;
  started_at: string;
  stopped_at: string | null;
  expires_at: string;
}

export interface LocationEventResponse {
  id: string;
  source_type: string;
  precision_level: string;
  latitude: number;
  longitude: number;
  accuracy_meters: number | null;
  uncertainty_radius_km: number | null;
  verification_status: string;
  captured_at: string;
  received_at: string;
  retention_expires_at: string;
  provenance: Record<string, unknown> | null;
}

export interface IPGeolocationResponse {
  available: boolean;
  precision: string;
  ip_address: string;
  country?: string | null;
  country_iso?: string | null;
  region?: string | null;
  city?: string | null;
  approximate_latitude?: number | null;
  approximate_longitude?: number | null;
  uncertainty_radius_km?: number | null;
  provider?: string;
  collected_at?: string;
  reason?: string;
  limitations?: string[];
}

export interface OsintJobResponse {
  job_id: string;
  query_type: string;
  status: string;
  selected_providers: string[];
  cancelled: boolean;
  provider_errors: Record<string, string> | null;
  findings: IntelligenceFinding[];
  findings_summary: Record<string, unknown> | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface AIStatusResponse {
  available: boolean;
  base_url: string;
  configured_model: string;
  model_available: boolean;
  available_models?: string[];
  reason?: string;
}

export interface EvidenceQualityReport {
  assessable: boolean;
  assessment_label: string;
  overall_confidence: ConfidenceLevel;
  verified_count: number;
  unverified_count: number;
  inconclusive_count: number;
  conflicting_count: number;
  independent_sources: number;
  timestamp_coverage_note: string;
  factors: string[];
}

export interface AIAnalysisResult {
  summary: string;
  confidence: ConfidenceLevel;
  confidence_explanation: string;
  supported_claims: Array<{ statement: string; evidence_finding_ids: string[] }>;
  rejected_claims: string[];
  conflicts_detected: string[];
  missing_evidence: string[];
  limitations: string[];
  ollama_used: boolean;
  model_name: string;
  evidence_quality?: EvidenceQualityReport | null;
}

export interface AIAskResponse {
  question: string;
  answer: string;
  cited_finding_ids: string[];
  unverified_hypotheses: string[];
  confidence: ConfidenceLevel;
  evidence_quality: EvidenceQualityReport;
  limitations: string[];
  ollama_used: boolean;
  model_name: string;
}

export interface AIReportResponse {
  report_id: string;
  investigation_id: string | null;
  title: string;
  investigation_summary: string;
  identifiers_analyzed: Array<Record<string, string>>;
  findings: IntelligenceFinding[];
  source_references: string[];
  location_assessment: Record<string, unknown>;
  confidence: ConfidenceLevel;
  confidence_explanation: string;
  conflicting_information: string[];
  limitations: string[];
  recommended_steps: string[];
  ollama_used: boolean;
  model_name: string;
  generated_at: string;
}

export type InvestigateInputType = "phone" | "email" | "username" | "ip" | "imei" | "domain";
export type InvestigateServiceType = "identity" | "osint" | "location" | "ai";

export interface InvestigateRequest {
  input_type: InvestigateInputType;
  value: string;
  services: InvestigateServiceType[];
  options: {
    include_public_sources: boolean;
    include_authorized_location: boolean;
    generate_ai_report: boolean;
  };
  idempotency_key?: string;
  execute_sync?: boolean;
}

export interface InvestigateResponse {
  success: boolean;
  investigation_id: string;
  status: string;
  input_type?: string | null;
  enabled_services?: string[];
  service_statuses?: Record<string, { status: string; finding_count?: number; error?: string; reason?: string }>;
  created_at?: string | null;
  completed_at?: string | null;
  identity: Record<string, unknown>;
  osint: {
    job_id?: string;
    status?: string;
    findings: IntelligenceFinding[];
    sources: string[];
    provider_errors?: Record<string, string> | null;
  };
  correlations?: IntelligenceFinding[];
  location: Record<string, unknown>;
  ai_analysis: {
    summary: string;
    confidence: string;
    limitations: string[];
    conflicts_detected?: string[];
    ollama_used?: boolean;
  };
}

export interface InvestigationSummary {
  investigation_id: string;
  input_type: string;
  status: string;
  cancelled: boolean;
  created_at: string;
  completed_at: string | null;
  ai_confidence: string;
}
