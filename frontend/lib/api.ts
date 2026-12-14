/** Cliente del backend FastAPI. */

import { clearToken, clearUser, getToken } from "@/lib/auth";
import { recordLatency } from "@/lib/latency";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Decision = "allow" | "step_up" | "block";

/** El backend exige `Authorization: Bearer` cuando `AUTH_REQUIRED=true`. */
function authHeaders(extra?: HeadersInit): HeadersInit {
  const token = getToken();
  return token ? { ...extra, Authorization: `Bearer ${token}` } : { ...extra };
}

/**
 * `fetch` contra FastAPI con el token adjunto. Ante un 401 limpia la sesión y devuelve al
 * login: un token vencido no debe manifestarse como un panel vacío sin explicación.
 */
async function apiFetch(path: string, init: RequestInit = {}, timed = true): Promise<Response> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: authHeaders(init.headers),
  });
  // Un cómputo por lotes no es latencia de servicio: ensuciaría el LP95 en vivo.
  if (timed) recordLatency(res.headers.get("X-Response-Time"));
  if (res.status === 401 && typeof window !== "undefined") {
    clearToken();
    clearUser();
    if (!window.location.pathname.startsWith("/login")) {
      window.location.href = "/login?expired=1";
    }
  }
  return res;
}

const JSON_HEADERS = { "Content-Type": "application/json" } as const;

function postJson(path: string, body: unknown): Promise<Response> {
  return apiFetch(path, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify(body) });
}

export interface LoginEvent {
  user_id: string;
  ip_country: string;
  ip_asn?: string;
  account_home_country?: string;
  is_new_device?: boolean;
  failed_attempts_prior?: number;
  mfa_used?: boolean;
  login_hour?: number;
  rtt_ms?: number;
}

export interface ScoreResponse {
  user_id: string;
  risk_score: number;
  decision: Decision;
  reasons: string[];
  model_version: string;
}

export async function scoreEvent(event: LoginEvent): Promise<ScoreResponse> {
  const res = await postJson("/score", event);
  if (!res.ok) {
    throw new Error(`El scoring falló (HTTP ${res.status})`);
  }
  return res.json() as Promise<ScoreResponse>;
}

/** Peso de un país o red en el train del modelo servido. */
export interface CategoryContext {
  n: number;
  share: number;
  attack_rate: number;
}

export interface FeatureContribution {
  feature: string;
  value: number | null;
  contribution: number;
  /** País ISO-2 o ASN detrás de `country_freq` / `asn_freq`. */
  raw?: string | null;
  context?: CategoryContext | null;
}

export interface ExplainResponse extends ScoreResponse {
  base_value: number | null;
  contributions: FeatureContribution[];
  explainer: string;
}

/** Explica el riesgo de un evento: contribución por feature (SHAP nativo de XGBoost). */
export async function explainEvent(event: LoginEvent): Promise<ExplainResponse> {
  const res = await postJson("/score/explain", event);
  if (!res.ok) {
    throw new Error(`La explicación falló (HTTP ${res.status})`);
  }
  return res.json() as Promise<ExplainResponse>;
}

/** Inicia sesión con un nombre de usuario y contraseña */
export async function login(username: string, password: string): Promise<string> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      headers: JSON_HEADERS,
      body: JSON.stringify({ username, password }),
    });
  } catch {
    throw new Error(
      `No se pudo contactar con el servicio de autenticación (${API_URL}). Comprueba que el backend esté encendido.`,
    );
  }

  if (res.status === 401) {
    throw new Error("Usuario o contraseña incorrectos.");
  }
  if (!res.ok) {
    throw new Error(
      `El servicio de autenticación respondió con un error (HTTP ${res.status}). Vuelve a intentarlo en unos segundos.`,
    );
  }

  const data = (await res.json()) as { access_token?: string };
  if (!data.access_token) {
    throw new Error("El servicio de autenticación respondió sin token.");
  }
  return data.access_token;
}

export interface CurvePoint {
  x: number;
  y: number;
}

export interface ConfusionMatrix {
  threshold: number;
  tn: number;
  fp: number;
  fn: number;
  tp: number;
}

export interface DriftPoint {
  event: number;
  static_auprc: number | null;
  adaptive_auprc: number | null;
  drift_detected: boolean;
  retrain: boolean;
}

export interface DriftResult {
  timeline: DriftPoint[];
  retrains: number[];
  drift_point: number | null;
  pre_drift_auprc?: number;
  post_drift_static_auprc?: number;
  post_drift_adaptive_auprc?: number;
  post_retrain_adaptive_auprc?: number;
  max_post_drift_auprc?: number;
  recovery_threshold?: number;
  recovery_target_auprc?: number;
  tr_events?: number | null;
  n_retrains?: number;
  config?: Record<string, string | number>;
}

export async function getDriftTimeline(): Promise<DriftResult> {
  const res = await apiFetch("/metrics/drift");
  if (!res.ok) {
    throw new Error(`No se pudo cargar el experimento de drift (HTTP ${res.status})`);
  }
  return res.json() as Promise<DriftResult>;
}

export interface ModelMetric {
  model: string;
  auprc: number | null;
  auc_roc: number | null;
  f1: number | null;
  precision: number | null;
  recall: number | null;
  recall_at_fpr_1pct: number | null;
  /** x = recall, y = precisión */
  pr_curve?: CurvePoint[];
  /** x = FPR, y = TPR */
  roc_curve?: CurvePoint[];
  confusion?: ConfusionMatrix | null;
}

export interface ModelMetricsResult {
  target: string | null;
  models: ModelMetric[];
}

export async function getModelMetrics(): Promise<ModelMetricsResult> {
  const res = await apiFetch("/metrics/models");
  if (!res.ok) {
    throw new Error(`No se pudieron cargar las métricas de modelos (HTTP ${res.status})`);
  }
  return res.json() as Promise<ModelMetricsResult>;
}

export interface UserEvent {
  time: string;
  country: string;
  device: string;
  success: boolean;
  risk: number;
}

/** El acceso que explica el SHAP de la ficha: el de mayor riesgo de la cuenta. */
export interface PeakEvent {
  time: string;
  country: string | null;
  asn: string | null;
  device: string | null;
  success: boolean | null;
  hour: number;
  rtt_ms: number | null;
  new_device: boolean;
  country_mismatch: boolean;
}

/** SHAP del login de mayor riesgo (precalculado al exportar; coherente con risk_max). */
export interface UserShap {
  base_value: number;
  contributions: FeatureContribution[];
  event?: PeakEvent | null;
}

export interface UserProfile {
  user_id: string;
  n_logins: number;
  countries: string[];
  home_country?: string | null;
  n_countries: number;
  devices: string[];
  failed_rate: number;
  attack_ip_rate: number;
  is_ato: boolean;
  avg_rtt_ms: number | null;
  risk_max: number;
  risk_mean: number;
  recent: UserEvent[];
  shap?: UserShap | null;
}

export type RiskBand = "all" | "allow" | "step_up" | "block";

/** Agregados sobre toda la tabla (no sobre el filtro): alimentan los KPI del Resumen. */
export interface UsersStats {
  users: number;
  events: number;
  avgRisk: number;
  ato: number;
}

export interface UsersList {
  count: number;
  page: number;
  pageSize: number;
  totalPages: number;
  users: UserProfile[];
  stats?: UsersStats;
}

export interface GetUsersParams {
  q?: string;
  risk?: RiskBand;
  ato?: boolean;
  page?: number;
  pageSize?: number;
}

/**
 * Usuarios desde Postgres (Prisma) vía los Route Handlers internos de Next (`/api/users`),
 * no FastAPI. Soporta búsqueda por user_id, filtro por banda de riesgo y paginación.
 */
export async function getUsers(params: GetUsersParams = {}): Promise<UsersList> {
  const sp = new URLSearchParams();
  if (params.q) sp.set("q", params.q);
  if (params.risk && params.risk !== "all") sp.set("risk", params.risk);
  if (params.ato) sp.set("ato", "true");
  sp.set("page", String(params.page ?? 1));
  sp.set("pageSize", String(params.pageSize ?? 25));

  const res = await fetch(`/api/users?${sp.toString()}`);
  if (!res.ok) {
    throw new Error(`No se pudieron cargar los usuarios (HTTP ${res.status})`);
  }
  return res.json() as Promise<UsersList>;
}

export async function getUserById(userId: string): Promise<UserProfile> {
  const res = await fetch(`/api/users/${encodeURIComponent(userId)}`);
  if (!res.ok) {
    throw new Error(`No se pudo cargar el usuario (HTTP ${res.status})`);
  }
  return res.json() as Promise<UserProfile>;
}

export interface DecisionThresholds {
  step_up: number;
  block: number;
}

export interface HealthResponse {
  status: string;
  scorer: string;
  model_version: string;
  auth_required: boolean;
  thresholds: DecisionThresholds;
}

export const FALLBACK_THRESHOLDS: DecisionThresholds = { step_up: 0.73, block: 0.83 };
let activeThresholds: DecisionThresholds = FALLBACK_THRESHOLDS;

export function getThresholds(): DecisionThresholds {
  return activeThresholds;
}

export async function getHealth(): Promise<HealthResponse> {
  const res = await apiFetch("/health");
  if (!res.ok) {
    throw new Error(`No se pudo consultar /health (HTTP ${res.status})`);
  }
  const health = (await res.json()) as HealthResponse;
  if (health.thresholds) activeThresholds = health.thresholds;
  return health;
}

const HEALTH_SHARE_MS = 10_000;
let sharedHealth: { at: number; value: Promise<HealthResponse> } | null = null;

/** Una sola petición para los seis `useThresholds()`. `getHealth()` sigue yendo siempre. */
export function getHealthShared(): Promise<HealthResponse> {
  if (sharedHealth && Date.now() - sharedHealth.at < HEALTH_SHARE_MS) return sharedHealth.value;
  const value = getHealth().catch((err) => {
    sharedHealth = null;
    throw err;
  });
  sharedHealth = { at: Date.now(), value };
  return value;
}

export interface BandStats {
  n: number;
  attacks: number;
  share: number;
  precision: number;
  recall: number;
  fpr: number;
}

/** Qué contiene cada banda del índice, medido sobre el test del modelo servido. */
export interface RiskIndex {
  generated: string | null;
  model_version: string | null;
  train_attack_rate: number | null;
  thresholds: (DecisionThresholds & { fpr_target: Record<string, number> }) | null;
  /** false si /health sirve otros umbrales: las bandas medidas ya no describen la consola. */
  thresholds_match: boolean;
  bands: Partial<Record<Decision, BandStats>>;
  base_risk: number | null;
}

let sharedRiskIndex: Promise<RiskIndex> | null = null;

/** Se pide una vez por sesión: sale de un JSON versionado que no cambia en caliente. */
export function getRiskIndex(): Promise<RiskIndex> {
  sharedRiskIndex ??= apiFetch("/metrics/risk-index").then((res) => {
    if (!res.ok) throw new Error(`No se pudo cargar el índice de riesgo (HTTP ${res.status})`);
    return res.json() as Promise<RiskIndex>;
  });
  sharedRiskIndex.catch(() => {
    sharedRiskIndex = null;
  });
  return sharedRiskIndex;
}

export interface RetrainResult {
  status: "promoted" | "rejected" | "not_enough_data";
  n_feedback: number;
  champion_version: string;
  champion_auc: number | null;
  challenger_auc: number | null;
  /** Informativo: el gate decide por AUC; el AUPRC es del mismo holdout. */
  champion_auprc?: number | null;
  challenger_auprc?: number | null;
  new_version: string | null;
  promoted: boolean;
  alerted_at: string | null;
  /** `adwin`: ta es la alerta de ADWIN · `cycle_start`: ciclo sin alerta. */
  alert_source?: "adwin" | "cycle_start" | null;
  promoted_at: string | null;
  adaptation_minutes: number | null;
}

/** Con `case_id`: `new` entró al loop · `repeated` ya estaba · `corrected` cambió su etiqueta. */
export type FeedbackCaseStatus = "new" | "repeated" | "corrected";

export interface FeedbackResponse {
  n_feedback: number;
  prediction_error: number;
  drift_detected: boolean;
  retrain: RetrainResult | null;
  case_status?: FeedbackCaseStatus | null;
}

export interface AdaptiveStatus {
  champion_version: string;
  scorer_kind: string;
  n_feedback: number;
  drift_detected: boolean;
  retrain_min_samples: number;
  retrain_auto: boolean;
  last_retrain: RetrainResult | null;
  n_retrains_triggered: number;
  n_promotions: number;
  tpm_pct: number;
  tad_minutes_avg: number | null;
}

/**
 * Etiqueta del analista para un evento: alimenta ADWIN y puede disparar el reentrenamiento.
 * `caseId` identifica el caso: volver a resolverlo no cuenta el acceso dos veces.
 */
export async function submitFeedback(
  event: LoginEvent,
  is_fraud: boolean,
  caseId?: string,
): Promise<FeedbackResponse> {
  const res = await postJson("/feedback", { event, is_fraud, case_id: caseId ?? null });
  if (!res.ok) {
    throw new Error(`No se pudo registrar el feedback (HTTP ${res.status})`);
  }
  return res.json() as Promise<FeedbackResponse>;
}

export async function getAdaptiveStatus(): Promise<AdaptiveStatus> {
  const res = await apiFetch("/adaptive/status");
  if (!res.ok) {
    throw new Error(`No se pudo consultar /adaptive/status (HTTP ${res.status})`);
  }
  return res.json() as Promise<AdaptiveStatus>;
}

export interface ScenarioCycle {
  event: number;
  status: RetrainResult["status"];
  champion_auc: number | null;
  challenger_auc: number | null;
  champion_auprc?: number | null;
  challenger_auprc?: number | null;
  adaptation_seconds: number | null;
}

export interface ScenarioResult {
  description: string;
  before: string;
  after: string;
  n_events: number;
  change_at: number;
  detections: number[];
  cycles: ScenarioCycle[];
  /** Error medio del campeón vigente por tramos de 100 accesos. */
  timeline: { event: number; error: number; phase: string }[];
  error_before: number;
  error_after: number;
  error_adapted: number | null;
  /** Campeón original y modelo adaptado sobre los mismos accesos posteriores a la promoción. */
  after_promotion: {
    n_events: number;
    n_attacks: number;
    auprc_champion: number;
    auprc_adapted: number;
    auc_champion: number;
    auc_adapted: number;
  } | null;
  /** Política aplicada y cuántas etiquetas llegaron al loop. */
  labeling?: {
    fraction: number;
    reviewed_only: boolean;
    delay: number;
    seed: number;
    n_labeled: number;
    n_labeled_after_change: number;
    n_missing: number;
    /** Error medio que ve ADWIN con el campeón original, antes y después del cambio. */
    adwin_error_before?: number | null;
    adwin_error_after?: number | null;
  } | null;
  champion_version: string;
  final_version: string;
  seconds: number;
}

/** Reproduce dos épocas del RBA por el loop, en aislado: no cambia el modelo servido. */
/** Cómo llegan las etiquetas al loop del escenario. Vacío = todas y en el acto (publicado). */
export interface ScenarioOptions {
  fraction?: number;
  reviewed_only?: boolean;
  delay?: number;
  seed?: number;
}

export async function runScenario(options: ScenarioOptions = {}): Promise<ScenarioResult> {
  const res = await apiFetch(
    "/adaptive/scenario",
    { method: "POST", headers: JSON_HEADERS, body: JSON.stringify(options) },
    false,
  );
  if (!res.ok) {
    const body = (await res.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(body?.detail ?? `No se pudo ejecutar el escenario (HTTP ${res.status})`);
  }
  return res.json() as Promise<ScenarioResult>;
}

/** Misma regla que `scoring_service._decision`, con los umbrales que sirve `/health`. */
export function decisionFromScore(
  score: number,
  thresholds: DecisionThresholds = activeThresholds,
): Decision {
  if (score >= thresholds.block) return "block";
  if (score >= thresholds.step_up) return "step_up";
  return "allow";
}

/** Acceso real del RBA ya puntuado por el modelo servido. La fecha es la original. */
export interface AccessEvent {
  id: number;
  user_id: string;
  time: string;
  country: string | null;
  device: string | null;
  success: boolean;
  risk: number;
}

export interface AccessEventsResult {
  events: AccessEvent[];
  /** Volumen y rango temporal del dataset: la consola lo declara, no lo esconde. */
  stats: { total: number; from: string | null; to: string | null };
}

export interface GetAccessEventsParams {
  limit?: number;
  risk?: RiskBand;
  userId?: string;
}

/**
 * Últimos accesos evaluados. Sustituye al feed que generaba eventos sintéticos
 * con `Math.random()` en el cliente y los presentaba como observación real.
 */
export async function getAccessEvents(
  params: GetAccessEventsParams = {},
): Promise<AccessEventsResult> {
  const sp = new URLSearchParams();
  sp.set("limit", String(params.limit ?? 12));
  if (params.risk && params.risk !== "all") sp.set("risk", params.risk);
  if (params.userId) sp.set("userId", params.userId);

  const res = await fetch(`/api/events?${sp.toString()}`);
  if (!res.ok) {
    throw new Error(`No se pudieron cargar los accesos (HTTP ${res.status})`);
  }
  return res.json() as Promise<AccessEventsResult>;
}

// ─── Reportes (store de Reportes, Postgres vía Prisma) ───────────────────────

export type ReportAction = "notify" | "partial" | "total" | "false_positive";
export type ReportStatus = "open" | "investigating" | "resolved";

export interface ReportDTO {
  id: number;
  code: string;
  userId: string;
  riskScore: number;
  decision: Decision;
  action: ReportAction | null;
  status: ReportStatus;
  reason: string | null;
  shap: UserShap | null;
  country: string | null;
  notes: string | null;
  createdAt: string;
  updatedAt: string;
  resolvedAt: string | null;
}

export interface ReportStats {
  total: number;
  open: number;
  investigating: number;
  resolved: number;
}

export interface ReportsList {
  count: number;
  page: number;
  pageSize: number;
  totalPages: number;
  reports: ReportDTO[];
  stats: ReportStats;
}

export interface NewReportInput {
  userId: string;
  riskScore: number;
  decision: Decision;
  action?: ReportAction; // ausente = se crea «En análisis»; presente = se resuelve
  reason?: string | null;
  country?: string | null;
  notes?: string | null;
  shap?: UserShap | null;
}

/** Genera un reporte (lo persiste). Lo invoca la máquina de estados al accionar. */
export async function createReport(input: NewReportInput): Promise<ReportDTO> {
  const res = await fetch("/api/reports", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!res.ok) {
    throw new Error(`No se pudo crear el reporte (HTTP ${res.status})`);
  }
  return res.json() as Promise<ReportDTO>;
}

export interface GetReportsParams {
  status?: ReportStatus | "all";
  q?: string;
  page?: number;
  pageSize?: number;
}

/** Cola de reportes para la sección de Reportes. */
export async function getReports(params: GetReportsParams = {}): Promise<ReportsList> {
  const sp = new URLSearchParams();
  if (params.status && params.status !== "all") sp.set("status", params.status);
  if (params.q) sp.set("q", params.q);
  sp.set("page", String(params.page ?? 1));
  sp.set("pageSize", String(params.pageSize ?? 20));

  const res = await fetch(`/api/reports?${sp.toString()}`);
  if (!res.ok) {
    throw new Error(`No se pudieron cargar los reportes (HTTP ${res.status})`);
  }
  return res.json() as Promise<ReportsList>;
}

/** Actualiza un reporte (cambia la acción y/o el estado). */
export async function updateReport(
  id: number,
  patch: { action?: ReportAction; status?: ReportStatus },
): Promise<ReportDTO> {
  const res = await fetch(`/api/reports/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
  if (!res.ok) {
    throw new Error(`No se pudo actualizar el reporte (HTTP ${res.status})`);
  }
  return res.json() as Promise<ReportDTO>;
}

/** Reporte existente de un usuario (para reanudar en la máquina de estados). null si no hay. */
export async function getReportByUser(userId: string): Promise<ReportDTO | null> {
  const res = await fetch(`/api/reports?userId=${encodeURIComponent(userId)}&pageSize=1`);
  if (!res.ok) {
    throw new Error(`No se pudo cargar el reporte del usuario (HTTP ${res.status})`);
  }
  const data = (await res.json()) as ReportsList;
  return data.reports[0] ?? null;
}
