"use client";

import { useEffect, useState } from "react";
import { Check, Copy, Eye, EyeSlash } from "@phosphor-icons/react";
import { RiskBar } from "@/components/dashboard/risk-bar";
import { ShapExplanation, caseReason } from "@/components/dashboard/shap-explanation";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/card";
import { Flag, countryName } from "@/components/ui/flag";
import { MaskedId } from "@/components/ui/masked-id";
import { SectionHeader } from "@/components/ui/section-header";
import { Skeleton } from "@/components/ui/skeleton";
import { Stat } from "@/components/ui/stat";
import { StatusBadge } from "@/components/ui/status-badge";
import {
  decisionFromScore,
  explainEvent,
  type Decision,
  type ExplainResponse,
  type LoginEvent,
  type PeakEvent,
  type UserProfile,
} from "@/lib/api";
import { DECISION_LABEL, DECISION_TONE } from "@/lib/decisions";
import { useThresholds } from "@/lib/use-thresholds";
import { countLabel, formatInt, formatRisk } from "@/lib/utils";

/** El acceso de mayor riesgo tal como se puntuó: lo explican `/score/explain` y `/feedback`. */
export function buildEvent(u: UserProfile): LoginEvent {
  const peak = u.shap?.event;
  const home = u.home_country ?? undefined;
  if (peak) {
    return {
      user_id: u.user_id,
      ip_country: peak.country ?? home ?? u.countries[0] ?? "",
      ip_asn: peak.asn ?? undefined,
      account_home_country: home,
      is_new_device: peak.new_device,
      login_hour: peak.hour,
      rtt_ms: peak.rtt_ms ?? undefined,
    };
  }
  // Perfiles exportados antes del 2026-09-26: sin el acceso, se aproxima con el último pico.
  const recent = u.recent.length ? u.recent.reduce((a, b) => (b.risk > a.risk ? b : a)) : null;
  const hour = recent ? Number(recent.time.slice(11, 13)) : 12;
  return {
    user_id: u.user_id,
    ip_country: recent?.country ?? home ?? u.countries[0] ?? "",
    account_home_country: home,
    is_new_device: u.devices.length > 1,
    login_hour: Number.isFinite(hour) ? hour : 12,
    rtt_ms: u.avg_rtt_ms ?? undefined,
  };
}

/** Motivo del caso: las dos señales que más subieron el riesgo, con su valor. */
export function buildReason(u: UserProfile): string {
  const reason = caseReason(u.shap?.contributions);
  if (reason) return reason;

  const parts: string[] = [];
  if (u.n_countries > 1) parts.push(`${u.n_countries} países`);
  if (u.devices.length > 1) parts.push(`${u.devices.length} dispositivos`);
  if (u.failed_rate > 0.3) parts.push(`${(u.failed_rate * 100).toFixed(0)}% fallos`);
  if (u.attack_ip_rate > 0) parts.push(`IP atacante ${(u.attack_ip_rate * 100).toFixed(0)}%`);
  return parts.length ? parts.join(" · ") : "Ninguna señal destacó sobre la media";
}

/** En UTC, como la hora que ve el modelo: si no, la fecha contradice a «Hora del acceso». */
function fmtUtc(iso: string, suffix = true): string {
  const d = new Date(iso.replace(" ", "T"));
  if (Number.isNaN(d.getTime())) return iso.slice(0, 16);
  const text = d.toLocaleString("es-ES", {
    timeZone: "UTC",
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
  return suffix ? `${text} UTC` : text;
}

/** SHAP del login de mayor riesgo, ya en el perfil: no hay nada que pedir. */
export function precomputedShap(u: UserProfile, decision: Decision): ExplainResponse | null {
  if (!u.shap) return null;
  return {
    user_id: u.user_id,
    risk_score: u.risk_max,
    decision,
    model_version: "xgboost · login de mayor riesgo",
    base_value: u.shap.base_value,
    contributions: u.shap.contributions,
    explainer: "tree_shap",
    reasons: [],
  };
}

const REVEAL_MS = 15_000;

/** El seudónimo completo solo a petición, y se vuelve a ocultar solo. */
function AccountId({ id }: { id: string }) {
  const [shown, setShown] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setShown(false);
  }, [id]);

  useEffect(() => {
    if (!shown) return;
    const timer = setTimeout(() => setShown(false), REVEAL_MS);
    return () => clearTimeout(timer);
  }, [shown]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(id);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  }

  const icon = "text-ink-3 hover:text-ink rounded-sm p-1 transition-colors";
  return (
    <span className="inline-flex min-w-0 items-center gap-1">
      {shown ? (
        <span className="text-ink truncate font-mono text-base font-semibold">{id}</span>
      ) : (
        <MaskedId id={id} className="text-ink text-base font-semibold" />
      )}
      <button
        type="button"
        onClick={() => setShown((v) => !v)}
        aria-pressed={shown}
        title={shown ? "Ocultar el identificador" : "Mostrar el identificador completo"}
        className={icon}
      >
        {shown ? <EyeSlash size={15} /> : <Eye size={15} />}
      </button>
      {shown && (
        <button type="button" onClick={copy} title="Copiar el identificador" className={icon}>
          {copied ? <Check size={15} /> : <Copy size={15} />}
        </button>
      )}
    </span>
  );
}

/** El acceso que explica el SHAP, para que la explicación hable de algo concreto. */
function AnalyzedAccess({
  event,
  risk,
  decision,
}: {
  event: PeakEvent;
  risk: number;
  decision: Decision;
}) {
  const parts = [
    event.country ? countryName(event.country) : null,
    event.asn ? `AS${event.asn}` : null,
    event.device,
    event.success == null ? null : event.success ? "exitoso" : "fallido",
  ].filter(Boolean);
  return (
    <div className="border-line bg-surface-2 mb-4 flex flex-wrap items-center gap-x-3 gap-y-1.5 rounded-md border px-3.5 py-2.5">
      <span className="text-ink-2 text-xs">Acceso analizado</span>
      <span className="text-ink inline-flex flex-wrap items-center gap-1.5 text-xs">
        <span className="font-mono">{fmtUtc(event.time)}</span>
        {event.country && <Flag iso={event.country} className="h-3 w-4.5 shrink-0 rounded-xs" />}
        <span>{parts.join(" · ")}</span>
      </span>
      <span className="ml-auto flex items-center gap-2">
        <span className="text-ink font-mono text-base font-semibold tabular-nums">
          {formatRisk(risk, 1)}
        </span>
        <StatusBadge decision={decision} />
      </span>
    </div>
  );
}

export function UserProfileView({ user }: { user: UserProfile }) {
  const thresholds = useThresholds();
  const decision = decisionFromScore(user.risk_max, thresholds);

  // El SHAP del login de mayor riesgo viene precalculado con el perfil: si está,
  // no hay nada que pedir ni que esperar.
  const precomputed = precomputedShap(user, decision);

  const [live, setLive] = useState<ExplainResponse | null>(null);
  const [evaluating, setEvaluating] = useState(false);
  const [evalError, setEvalError] = useState<string | null>(null);
  const explained = precomputed ?? live;
  const peak = user.shap?.event ?? null;

  async function evaluate() {
    if (evaluating) return;
    setEvaluating(true);
    setEvalError(null);
    try {
      setLive(await explainEvent(buildEvent(user)));
    } catch (e) {
      setEvalError(e instanceof Error ? e.message : "Error");
    } finally {
      setEvaluating(false);
    }
  }

  const otherCountries = user.home_country
    ? user.countries.filter((c) => c !== user.home_country)
    : user.countries;

  return (
    <div className="reveal space-y-4">
      <Panel>
        <div className="flex flex-col gap-6 p-5 sm:flex-row sm:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <AccountId id={user.user_id} />
              {user.is_ato && <Badge tone="bad">ATO confirmado</Badge>}
            </div>
            <p className="text-ink-2 mt-1.5 text-sm">
              {countLabel(user.n_logins, "acceso", "accesos")} ·{" "}
              {countLabel(user.n_countries, "país", "países")} ·{" "}
              {countLabel(user.devices.length, "dispositivo", "dispositivos")}
            </p>

            <div className="mt-3.5 flex flex-wrap items-center gap-x-3 gap-y-2">
              {user.home_country && (
                <span className="border-line bg-surface-2 inline-flex items-center gap-2 rounded-md border py-1 pr-2.5 pl-2">
                  <Flag iso={user.home_country} className="h-3.5 w-5 rounded-xs" />
                  <span className="text-ink text-xs font-medium">
                    {countryName(user.home_country)}
                  </span>
                  <span className="text-ink-3 text-2xs">habitual</span>
                </span>
              )}
              {otherCountries.length > 0 && (
                <span className="inline-flex items-center gap-2">
                  <span className="text-ink-3 text-2xs">
                    {user.home_country ? "también desde" : "orígenes"}
                  </span>
                  <span className="flex flex-wrap items-center gap-1.5">
                    {otherCountries.slice(0, 7).map((c) => (
                      <Flag key={c} iso={c} className="h-3.5 w-5 rounded-xs" />
                    ))}
                    {otherCountries.length > 7 && (
                      <span className="text-ink-3 text-2xs font-mono">
                        +{otherCountries.length - 7}
                      </span>
                    )}
                  </span>
                </span>
              )}
            </div>
          </div>

          <div className="w-full shrink-0 sm:w-72">
            <div className="flex items-center justify-between gap-2">
              <span className="text-ink-2 text-xs">Decisión del modelo</span>
              <StatusBadge decision={decision} />
            </div>
            <RiskBar
              score={user.risk_max}
              thresholds={thresholds}
              label="Acceso de mayor riesgo"
              meaning
              className="mt-3"
            />
            <div className="border-line text-ink-3 mt-3 flex items-center justify-between border-t pt-2.5 text-xs">
              <span>Media de sus {countLabel(user.n_logins, "acceso", "accesos")}</span>
              <span className="text-ink-2 font-mono tabular-nums">
                {formatRisk(user.risk_mean, 1)}
              </span>
            </div>
          </div>
        </div>
      </Panel>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat
          label="Accesos"
          value={formatInt(user.n_logins)}
          tip="Intentos de inicio de sesión del usuario en la muestra."
        />
        <Stat
          label="Tasa de fallos"
          value={`${(user.failed_rate * 100).toFixed(0)}`}
          unit="%"
          tip="Porcentaje de accesos fallidos. Una tasa alta es señal de relleno de credenciales."
        />
        <Stat
          label="IP atacante"
          value={`${(user.attack_ip_rate * 100).toFixed(0)}`}
          unit="%"
          tip="Porcentaje de sus accesos desde IPs marcadas como atacantes en el dataset. Es la etiqueta que aprende el modelo."
          tone={user.attack_ip_rate > 0 ? "bad" : undefined}
        />
        <Stat
          label="RTT medio"
          value={user.avg_rtt_ms != null ? user.avg_rtt_ms.toFixed(0) : null}
          unit="ms"
          tip="Latencia de red media de sus sesiones."
        />
      </div>

      <Panel>
        <SectionHeader
          title="Por qué este riesgo"
          tip="Aporte de cada señal al índice del acceso de mayor riesgo de la cuenta (SHAP exacto sobre XGBoost). El índice estima si el acceso viene de una IP atacante; no es una probabilidad calibrada."
          action={
            !precomputed && !live ? (
              <Button size="sm" variant="primary" onClick={evaluate} disabled={evaluating}>
                {evaluating ? "Evaluando…" : "Evaluar con el modelo"}
              </Button>
            ) : null
          }
        />
        <div className="p-5">
          {evaluating && (
            <div className="space-y-2.5">
              {[0, 1, 2, 3].map((i) => (
                <div key={i} className="grid grid-cols-[7rem_1fr_2.5rem] items-center gap-2.5">
                  <Skeleton className="h-3" />
                  <Skeleton className="h-2.5" />
                  <Skeleton className="h-3" />
                </div>
              ))}
            </div>
          )}

          {!evaluating && evalError && (
            <Alert
              title={`No se pudo explicar con el modelo: ${evalError}`}
              hint="uvicorn app.main:app --port 8000"
            />
          )}

          {!evaluating && !evalError && explained && (
            <>
              {peak && precomputed ? (
                <AnalyzedAccess event={peak} risk={explained.risk_score} decision={decision} />
              ) : (
                <div className="border-line bg-surface-2 mb-4 flex flex-wrap items-center gap-2.5 rounded-md border px-3.5 py-2.5">
                  <span className="text-ink-2 text-xs">Índice evaluado</span>
                  <span className="text-ink font-mono text-base font-semibold tabular-nums">
                    {formatRisk(explained.risk_score, 1)}
                  </span>
                  <StatusBadge decision={explained.decision} />
                  <span className="text-ink-3 text-2xs ml-auto font-mono">
                    {explained.model_version}
                  </span>
                </div>
              )}
              <ShapExplanation data={explained} />
            </>
          )}

          {!evaluating && !evalError && !explained && (
            <p className="text-ink-3 py-6 text-center text-xs">
              Esta cuenta no trae la explicación precalculada.
            </p>
          )}
        </div>
      </Panel>

      <Panel className="flex flex-col">
        <SectionHeader title="Accesos recientes" meta="hora UTC" />
        <ol className="divide-line max-h-80 min-h-0 flex-1 divide-y overflow-y-auto">
          {user.recent.map((e, i) => {
            const d = decisionFromScore(e.risk, thresholds);
            return (
              <li key={i} className="flex items-center gap-3 px-5 py-2.5">
                <Flag iso={e.country} className="h-3 w-4.5 shrink-0 rounded-xs" />
                <div className="min-w-0 flex-1">
                  <div className="text-ink truncate text-xs">
                    {countryName(e.country)} · {e.device}
                  </div>
                  <div className="text-ink-3 text-2xs font-mono">{fmtUtc(e.time, false)}</div>
                </div>
                {/* La banda va con texto, no solo con color: el punto de color
                    era el único portador del significado. */}
                <Badge tone={DECISION_TONE[d]} dot>
                  {DECISION_LABEL[d]}
                </Badge>
                <span className="text-ink-2 w-8 text-right font-mono text-xs tabular-nums">
                  {formatRisk(e.risk)}
                </span>
              </li>
            );
          })}
        </ol>
      </Panel>
    </div>
  );
}
