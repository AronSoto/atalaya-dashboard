"use client";

import { motion } from "motion/react";
import { Flag, countryName } from "@/components/ui/flag";
import { InfoTip } from "@/components/ui/info-tip";
import type { ExplainResponse, FeatureContribution } from "@/lib/api";
import { useRiskIndex } from "@/lib/use-thresholds";
import { cn, formatNum, formatRisk } from "@/lib/utils";

/** El nombre dice la señal, no su codificación: `country_freq` es el país, no una frecuencia. */
const FEATURE_LABEL: Record<string, string> = {
  rtt_ms: "Latencia de red (RTT)",
  login_successful: "Resultado del acceso",
  login_hour: "Hora del acceso",
  is_night: "Franja nocturna (23–5 h)",
  country_mismatch: "País distinto al habitual",
  is_new_device: "Dispositivo nuevo para la cuenta",
  failed_attempts_prior: "Intentos fallidos previos",
  mfa_used: "MFA verificado",
  country_freq: "País de la IP",
  asn_freq: "Red de la IP (ASN)",
};

const FEATURE_HELP: Partial<Record<string, string>> = {
  country_freq:
    "País desde el que se conecta la IP. El modelo aprende del histórico qué países concentran accesos desde IPs atacantes.",
  asn_freq:
    "El ASN (sistema autónomo) identifica la red dueña de la IP: un proveedor de internet, una empresa o un centro de datos. Los ataques automatizados suelen salir de redes de alojamiento.",
  rtt_ms:
    "Tiempo de ida y vuelta entre el cliente y el servidor. Un proxy, una VPN o una conexión lejana lo alteran.",
  login_hour: "Hora del servidor, en UTC.",
};

const CATEGORY = new Set(["country_freq", "asn_freq"]);

/** Por debajo de esto la señal no movió el riesgo y solo gastaba una fila. */
const NEGLIGIBLE = 0.05;

const pct = (x: number, decimals = 1) => `${formatNum(x * 100, decimals)} %`;

export function featureLabel(feature: string): string {
  return FEATURE_LABEL[feature] ?? feature;
}

/** La señal con su valor, para chips y motivos: «País Estados Unidos», «Acceso fallido». */
export function signalLabel(c: FeatureContribution): string {
  const v = c.value;
  const yes = v != null && v >= 1;
  switch (c.feature) {
    case "country_freq":
      return c.raw ? `País ${countryName(c.raw)}` : "País de la IP";
    case "asn_freq":
      return c.raw ? `Red AS${c.raw}` : "Red de la IP";
    case "login_successful":
      return v == null ? "Resultado del acceso" : yes ? "Acceso exitoso" : "Acceso fallido";
    case "login_hour":
      return v == null ? "Hora del acceso" : `Hora ${String(v).padStart(2, "0")} h UTC`;
    case "rtt_ms":
      return v == null ? "RTT sin medición" : `RTT ${formatNum(v)} ms`;
    case "is_night":
      return yes ? "Acceso nocturno" : "Acceso diurno";
    case "country_mismatch":
      return yes ? "País distinto al habitual" : "País habitual";
    case "is_new_device":
      return yes ? "Dispositivo nuevo" : "Dispositivo ya usado";
    default:
      return featureLabel(c.feature);
  }
}

/** Las señales que movieron el riesgo, de mayor a menor peso. */
export function relevantSignals(
  contributions: FeatureContribution[],
  limit = contributions.length,
): FeatureContribution[] {
  return contributions
    .filter((c) => Math.abs(c.contribution) >= NEGLIGIBLE)
    .sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
    .slice(0, limit);
}

/** Motivo de un caso: las dos señales que más subieron el riesgo; null si ninguna pesó. */
export function caseReason(contributions: FeatureContribution[] | null | undefined): string | null {
  const raising = relevantSignals(contributions ?? [])
    .filter((c) => c.contribution > 0)
    .slice(0, 2);
  return raising.length ? raising.map(signalLabel).join(" · ") : null;
}

function Value({ c }: { c: FeatureContribution }) {
  const v = c.value;
  if (CATEGORY.has(c.feature)) {
    const share = v == null ? null : v > 0 ? `${pct(v)} del tráfico` : "nunca visto al entrenar";
    const name =
      c.feature === "country_freq"
        ? c.raw
          ? countryName(c.raw)
          : "País"
        : c.raw
          ? `AS${c.raw}`
          : "Red";
    return (
      <span className="inline-flex flex-wrap items-center gap-1.5">
        {c.feature === "country_freq" && c.raw && (
          <Flag iso={c.raw} className="h-3 w-4.5 shrink-0 rounded-xs" />
        )}
        <span className="text-ink">{name}</span>
        {share && <span>· {share}</span>}
      </span>
    );
  }
  if (v == null || Number.isNaN(v)) return <>sin medición</>;
  switch (c.feature) {
    case "login_successful":
      return <>{v >= 1 ? "Exitoso" : "Fallido"}</>;
    case "login_hour":
      return <>{String(v).padStart(2, "0")} h UTC</>;
    case "rtt_ms":
      return <>{formatNum(v)} ms</>;
    case "is_night":
    case "country_mismatch":
    case "is_new_device":
    case "mfa_used":
      return <>{v >= 1 ? "Sí" : "No"}</>;
    default:
      return <>{Number.isInteger(v) ? String(v) : formatNum(v, 3)}</>;
  }
}

/** La razón con datos: qué fracción del tráfico de ese país o red vino de IPs atacantes. */
function Evidence({ c, mean }: { c: FeatureContribution; mean: number | null }) {
  if (!CATEGORY.has(c.feature) || !c.raw) return null;
  const from = c.feature === "country_freq" ? "este país" : "esta red";
  // Pasa en un 2-5 % de los casos: ver 2026-09-26-indice-de-riesgo.md §6.
  const against =
    c.context != null && mean != null && c.context.attack_rate > mean !== c.contribution > 0;
  return (
    <p className="text-ink-3 text-2xs mt-0.5">
      {c.context ? (
        <>
          El <span className="text-ink-2 font-medium">{pct(c.context.attack_rate)}</span> de los
          accesos desde {from} vino de IPs atacantes
          {mean != null && <> (media {pct(mean)})</>}.
          {against && (
            <>
              {" "}
              El aporte no sigue esa tasa: el modelo combina esta señal con las demás del acceso y
              juzga en bloque las categorías de volumen parecido.
            </>
          )}
        </>
      ) : (
        <>Menos de 50 accesos desde {from} en el histórico: sin tasa fiable.</>
      )}
    </p>
  );
}

function Column({
  title,
  items,
  max,
  tone,
  mean,
}: {
  title: string;
  items: FeatureContribution[];
  max: number;
  tone: "up" | "down";
  mean: number | null;
}) {
  const color = tone === "up" ? "var(--color-bad)" : "var(--color-ok)";
  return (
    <div className="min-w-0 p-4">
      <h4
        className={cn(
          "text-2xs flex items-center gap-1.5 font-semibold tracking-[0.09em] uppercase",
          tone === "up" ? "text-bad" : "text-ok",
        )}
      >
        <span aria-hidden>{tone === "up" ? "▲" : "▼"}</span>
        {title}
      </h4>

      {items.length === 0 ? (
        <p className="text-ink-3 mt-3 text-xs">Ninguna señal relevante.</p>
      ) : (
        <ul className="divide-line mt-1 divide-y">
          {items.map((c, i) => {
            const help = FEATURE_HELP[c.feature];
            return (
              <li key={c.feature} className="py-2.5">
                <div className="flex items-center justify-between gap-3">
                  <span className="text-ink inline-flex min-w-0 flex-1 items-center gap-1 text-xs font-medium">
                    {featureLabel(c.feature)}
                    {help && <InfoTip text={help} label={`Qué es ${featureLabel(c.feature)}`} />}
                  </span>
                  <span
                    className={cn(
                      "shrink-0 font-mono text-xs font-medium tabular-nums",
                      tone === "up" ? "text-bad" : "text-ok",
                    )}
                  >
                    {c.contribution >= 0 ? "+" : "−"}
                    {formatNum(Math.abs(c.contribution), 2)}
                  </span>
                </div>
                <div className="text-ink-2 mt-0.5 text-xs">
                  <Value c={c} />
                </div>
                <Evidence c={c} mean={mean} />
                {/* Barra en una sola dirección: comparar dentro de la columna es
                    mucho más fácil que cruzar un eje central. */}
                <div className="bg-surface-2 mt-1.5 h-1.5 overflow-hidden rounded-full">
                  <motion.span
                    className="block h-full rounded-full"
                    style={{ background: color }}
                    initial={{ width: 0 }}
                    animate={{ width: `${(Math.abs(c.contribution) / max) * 100}%` }}
                    transition={{ duration: 0.45, delay: i * 0.04, ease: [0.16, 1, 0.3, 1] }}
                  />
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

/** Aporte de cada señal en dos columnas; país y red llevan su tasa histórica de ataque. */
export function ShapExplanation({ data }: { data: ExplainResponse }) {
  const { contributions, explainer } = data;
  const mean = useRiskIndex()?.train_attack_rate ?? null;

  if (contributions.length === 0) {
    return (
      <p className="text-ink-3 text-sm">
        Sin contribuciones disponibles. {data.reasons.join(" · ")}
      </p>
    );
  }

  const relevant = relevantSignals(contributions);
  const minor = contributions.filter((c) => Math.abs(c.contribution) < NEGLIGIBLE);
  const up = relevant.filter((c) => c.contribution > 0);
  const down = relevant.filter((c) => c.contribution < 0);
  const max = Math.max(...relevant.map((c) => Math.abs(c.contribution)), 1e-9);
  const shap = explainer === "tree_shap";

  return (
    <div className="space-y-3">
      <p className="text-ink-3 text-xs">
        {shap
          ? "El índice estima si el acceso viene de una IP atacante. Cada señal lo empuja hacia arriba o hacia abajo desde el punto de partida del modelo (SHAP)."
          : "Pesos de las reglas heurísticas que produjeron el índice."}
      </p>

      <div className="border-line divide-line overflow-hidden rounded-md border md:grid md:grid-cols-2 md:divide-x">
        <Column title="Bajan el riesgo" items={down} max={max} tone="down" mean={mean} />
        <Column title="Suben el riesgo" items={up} max={max} tone="up" mean={mean} />
      </div>

      {minor.length > 0 && (
        <p className="text-ink-3 text-xs">
          {minor.length === 1 ? (
            <>
              <span className="text-ink-2">{featureLabel(minor[0].feature)}</span> aportó menos de{" "}
              {formatNum(NEGLIGIBLE, 2)} y no se lista.
            </>
          ) : (
            <>
              <span className="text-ink-2">{minor.length} señales</span> aportaron menos de{" "}
              {formatNum(NEGLIGIBLE, 2)} cada una y no se listan:{" "}
              {minor.map((c) => featureLabel(c.feature)).join(", ")}.
            </>
          )}
        </p>
      )}

      {data.base_value != null && shap && (
        <div className="border-line text-ink-3 text-2xs flex items-center gap-1.5 border-t pt-2">
          <span className="font-mono">
            Punto de partida {formatRisk(1 / (1 + Math.exp(-data.base_value)), 1)} → índice{" "}
            {formatRisk(data.risk_score, 1)}
          </span>
          <InfoTip
            label="Cómo se suman los aportes"
            text="Los aportes están en log-odds (TreeSHAP): sumados al punto de partida reproducen exactamente el índice. El punto de partida es la referencia del modelo, no el riesgo medio de la plataforma: el entrenamiento pondera más la clase atacante."
          />
        </div>
      )}
    </div>
  );
}
