"use client";

import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AXIS, TOOLTIP_STYLE } from "@/components/dashboard/drift-chart";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Stat } from "@/components/ui/stat";
import {
  getAdaptiveStatus,
  runScenario,
  type AdaptiveStatus,
  type ScenarioOptions,
  type ScenarioResult,
} from "@/lib/api";
import { cn, countLabel, formatInt, formatNum } from "@/lib/utils";

const RETRAIN_LABEL: Record<string, string> = {
  promoted: "Retador promovido",
  rejected: "Retador rechazado",
  not_enough_data: "Sin datos suficientes",
};

const ERROR_TIP =
  "Error = |riesgo − etiqueta real|, promediado sobre todos los accesos, llegue o no su etiqueta al loop. ADWIN vigila esta señal, pero solo en los accesos cuya etiqueta recibe: más bajo es mejor.";

/** Cómo llegan las etiquetas (`2026-11-17-disponibilidad-etiquetas.md`); la primera es la publicada. */
type LabelPolicy = "all" | "p30" | "p10" | "reviewed";

const POLICIES: { value: LabelPolicy; label: string; text: string; options: ScenarioOptions }[] = [
  {
    value: "all",
    label: "Todas, al instante",
    text: "Cada acceso llega etiquetado en el acto, como si un administrador revisara todos: es el escenario publicado.",
    options: {},
  },
  {
    value: "p30",
    label: "30 % al azar",
    text: "El administrador etiqueta 3 de cada 10 accesos, sorteados (semilla 42).",
    options: { fraction: 0.3 },
  },
  {
    value: "p10",
    label: "10 % al azar",
    text: "Solo 1 de cada 10 accesos recibe etiqueta (semilla 42).",
    options: { fraction: 0.1 },
  },
  {
    value: "reviewed",
    label: "Solo casos marcados",
    text: "Solo se etiquetan los accesos que el modelo marca para revisión (riesgo ≥ 73), como en operación.",
    options: { reviewed_only: true },
  },
];

const DELAYS = [
  { value: "0", label: "Sin retraso", delay: 0 },
  { value: "100", label: "100 accesos", delay: 100 },
  { value: "500", label: "500 accesos", delay: 500 },
] as const;
type DelayValue = (typeof DELAYS)[number]["value"];

/** Grupo de opciones excluyentes (radio): elige cómo se reproduce el escenario. */
function Choice<T extends string>({
  label,
  items,
  value,
  onChange,
  disabled,
}: {
  label: string;
  items: readonly { value: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
  disabled?: boolean;
}) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="text-ink-3 text-2xs w-16 shrink-0 tracking-[0.09em] uppercase">{label}</span>
      <div role="radiogroup" aria-label={label} className="flex flex-wrap gap-1.5">
        {items.map((item) => {
          const active = item.value === value;
          return (
            <button
              key={item.value}
              type="button"
              role="radio"
              aria-checked={active}
              disabled={disabled}
              onClick={() => onChange(item.value)}
              className={cn(
                "rounded-md border px-2.5 py-1 text-xs transition-colors duration-150",
                "focus-visible:ring-ink/25 focus-visible:ring-2 focus-visible:outline-none",
                "disabled:pointer-events-none disabled:opacity-45",
                active
                  ? "border-ink bg-ink text-surface font-semibold"
                  : "border-line text-ink-2 hover:text-ink hover:border-line-strong",
              )}
            >
              {item.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}

/** Indicadores D2 del loop en runtime: tasa de promoción (TPM) y ciclo de adaptación (Tad). */
export function AdaptivePanel() {
  const [status, setStatus] = useState<AdaptiveStatus | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    getAdaptiveStatus()
      .then(setStatus)
      .catch(() => setError(true));
  }, []);

  if (error) {
    return (
      <div className="p-4">
        <Alert
          title="No se pudo consultar el estado del loop."
          hint="uvicorn app.main:app --port 8000"
        />
      </div>
    );
  }

  if (!status) {
    return (
      <div className="grid grid-cols-2 gap-3 p-4 lg:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-22 rounded-lg" />
        ))}
      </div>
    );
  }

  // Bajo el minuto el promedio se lee mejor en segundos.
  const tad =
    status.tad_minutes_avg == null
      ? null
      : status.tad_minutes_avg < 1
        ? { value: formatNum(status.tad_minutes_avg * 60, 1), unit: "s" }
        : { value: formatNum(status.tad_minutes_avg, 2), unit: "min" };

  const lastRetrain = status.last_retrain;

  return (
    <>
      <div className="grid grid-cols-2 gap-3 p-4 lg:grid-cols-4">
        <Stat
          nested
          label="TPM · tasa de promoción"
          value={formatNum(status.tpm_pct)}
          unit="%"
          tone={status.n_promotions > 0 ? "accent" : undefined}
          tip="TPM = (Mp / Rd) × 100. Mp = modelos promovidos, Rd = reentrenamientos que llegaron a entrenar un retador. Un intento sin datos suficientes no cuenta."
        />
        <Stat
          nested
          label="Promociones / reentrenos"
          value={`${status.n_promotions} / ${status.n_retrains_triggered}`}
          tip="Ciclos champion-challenger acumulados desde el primer reentrenamiento registrado."
        />
        <Stat
          nested
          label="Tad · ciclo de adaptación"
          value={tad?.value ?? null}
          unit={tad?.unit}
          tip="Tad = tp − ta: tiempo entre la alerta de drift y la promoción del nuevo modelo, promediado sobre las promociones."
        />
        <Stat
          nested
          label="Feedback acumulado"
          value={formatInt(status.n_feedback)}
          tip={`Etiquetas del administrador registradas. El reentrenamiento se dispara a partir de ${status.retrain_min_samples}.`}
        />
      </div>

      <div className="border-line flex flex-wrap items-center gap-x-4 gap-y-2 border-t px-4 py-3 text-xs">
        <Badge tone={status.drift_detected ? "warn" : "ok"} dot>
          {status.drift_detected ? "Drift activo (ADWIN)" : "Sin drift activo"}
        </Badge>
        <Badge tone={status.retrain_auto ? "accent" : "neutral"} dot>
          {status.retrain_auto
            ? "Reentrenamiento automático activo"
            : "Reentrenamiento automático apagado"}
        </Badge>
        <span className="text-ink-2">
          Campeón <span className="text-ink font-mono">{status.champion_version}</span>
        </span>
        {lastRetrain && (
          <span className="text-ink-2">
            Último ciclo{" "}
            <span className="text-ink">
              {RETRAIN_LABEL[lastRetrain.status] ?? lastRetrain.status}
            </span>
            {lastRetrain.adaptation_minutes != null && (
              <span className="text-ink font-mono">
                {` · ${formatNum(lastRetrain.adaptation_minutes * 60, 1)} s`}
              </span>
            )}
          </span>
        )}
      </div>

      <ScenarioSection />
    </>
  );
}

/** Dos épocas del RBA por el mismo loop, en aislado: muestra el ciclo sin tocar producción. */
function ScenarioSection() {
  const [result, setResult] = useState<ScenarioResult | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [policy, setPolicy] = useState<LabelPolicy>("all");
  const [delay, setDelay] = useState<DelayValue>("0");
  const chosen = POLICIES.find((p) => p.value === policy) ?? POLICIES[0];
  const delayAccesses = DELAYS.find((d) => d.value === delay)?.delay ?? 0;

  const run = () => {
    setRunning(true);
    setError(null);
    runScenario({ ...chosen.options, ...(delayAccesses ? { delay: delayAccesses } : {}) })
      .then(setResult)
      .catch((e) => setError(e instanceof Error ? e.message : "Error"))
      .finally(() => setRunning(false));
  };

  // Un informe de otra configuración confundiría: al cambiarla se vuelve a ejecutar a mano.
  const choose =
    <T,>(set: (v: T) => void) =>
    (v: T) => {
      set(v);
      setResult(null);
    };

  return (
    <div className="border-line space-y-4 border-t p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="max-w-2xl">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-ink text-sm font-semibold">Escenario con drift natural</h3>
            <Badge>Aislado · no cambia el modelo servido</Badge>
          </div>
          <p className="text-ink-2 mt-1.5 text-xs">
            Reproduce accesos del RBA de dos épocas —una en la que el modelo servido aún acierta y
            otra en la que ya no, sin inducir el cambio— como si un administrador etiquetara cada
            uno. Corre el mismo loop que producción (ADWIN y champion-challenger) en un directorio
            temporal.
          </p>
        </div>
        <Button variant="primary" size="sm" loading={running} onClick={run}>
          {running ? "Reproduciendo…" : result ? "Repetir escenario" : "Ejecutar escenario"}
        </Button>
      </div>
      <div className="bg-surface-2 border-line space-y-2.5 rounded-lg border p-3">
        <Choice
          label="Etiquetas"
          items={POLICIES}
          value={policy}
          onChange={choose(setPolicy)}
          disabled={running}
        />
        <Choice
          label="Retraso"
          items={DELAYS}
          value={delay}
          onChange={choose(setDelay)}
          disabled={running}
        />
        <p className="text-ink-2 text-xs">
          {chosen.text}
          {delayAccesses > 0 &&
            ` Cada etiqueta llega ${formatInt(delayAccesses)} accesos después de puntuar el suyo.`}
        </p>
      </div>
      {error && <Alert title="No se pudo ejecutar el escenario." hint={error} />}
      {result && <ScenarioReport result={result} />}
    </div>
  );
}

function signed(x: number, digits = 3): string {
  return `${x >= 0 ? "+" : "−"}${formatNum(Math.abs(x), digits)}`;
}

function ScenarioReport({ result }: { result: ScenarioResult }) {
  const detection = result.detections[0];
  const tried = result.cycles.filter((c) => c.status !== "not_enough_data");
  const promoted = tried.filter((c) => c.status === "promoted");
  const first = promoted[0];
  const cmp = result.after_promotion;
  // El gate decide por AUC; el AUPRC del mismo holdout se muestra al lado (obs. 2 del jurado).
  const gateAuprc =
    first?.challenger_auprc != null && first.champion_auprc != null
      ? first.challenger_auprc - first.champion_auprc
      : null;
  const since = (event: number) => {
    const delta = event - result.change_at;
    return `${delta >= 0 ? "+" : "−"}${formatInt(Math.abs(delta))}`;
  };
  const lab = result.labeling;
  const errorRose = result.error_after > result.error_before;
  // Sin alerta, el porqué está en lo que le llegó a ADWIN, no en el error del modelo.
  const adwinSaw =
    lab?.adwin_error_before != null && lab.adwin_error_after != null
      ? `le llegó un error de ${formatNum(lab.adwin_error_before, 3)} → ${formatNum(lab.adwin_error_after, 3)}`
      : null;

  return (
    <>
      <p className="text-ink-2 text-xs">{result.description}</p>
      {lab && (
        <p className="text-ink-2 text-xs">
          Llegaron al loop{" "}
          <span className="text-ink font-mono tabular-nums">{formatInt(lab.n_labeled)}</span> de{" "}
          {formatInt(result.n_events)} etiquetas ({formatInt(lab.n_labeled_after_change)} de accesos
          posteriores al cambio)
          {lab.n_missing > 0 &&
            ` · ${formatInt(lab.n_missing)} no llegaron antes del último acceso`}
          .
        </p>
      )}
      <ScenarioChart result={result} />
      {first && (
        <p className="text-ink-3 text-xs">
          Tras la promoción el error cae también porque el retador sale calibrado a la prevalencia
          real; si la adaptación ayudó se mide con AUPRC y AUC sobre los mismos accesos.
        </p>
      )}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat
          nested
          label="Detección de ADWIN"
          value={detection == null ? "Sin alerta" : since(detection)}
          unit={detection == null ? undefined : "accesos"}
          tone={detection == null && errorRose ? "warn" : undefined}
          hint={
            detection == null
              ? (adwinSaw ??
                (errorRose
                  ? "aunque el error del modelo subió"
                  : "ADWIN no vio un cambio sostenido"))
              : detection >= result.change_at
                ? "después del cambio de época"
                : "antes del cambio: falsa alarma"
          }
          tip="Accesos puntuados entre el cambio de época y la primera alerta de ADWIN (D1). ADWIN solo ve los accesos cuya etiqueta le llega; sin alerta, la pista muestra el error medio de esas etiquetas antes → después del cambio."
        />
        <Stat
          nested
          label="Primera promoción"
          value={first ? since(first.event) : "Ninguna"}
          unit={first ? "accesos" : undefined}
          tone={gateAuprc != null && gateAuprc < 0 ? "warn" : undefined}
          hint={
            first?.challenger_auc != null && first.champion_auc != null
              ? `gana el gate por ${signed(first.challenger_auc - first.champion_auc)} de AUC` +
                (gateAuprc != null ? ` · AUPRC ${signed(gateAuprc)} en ese holdout` : "")
              : tried.length > 0
                ? "ningún retador superó al campeón"
                : detection == null
                  ? "sin alerta no hay reentrenamiento"
                  : "sin etiquetas suficientes para un retador"
          }
          tip="El retador se entrena con todas las etiquetas acumuladas y sustituye al campeón si su AUC es mayor en el 30 % más reciente. El gate es estricto: no exige margen (D2). El AUPRC del mismo holdout se muestra al lado, pero no decide."
        />
        <Stat
          nested
          label="Error tras el cambio"
          value={formatNum(result.error_after, 3)}
          tone={result.error_after > result.error_before ? "warn" : undefined}
          hint={`antes del cambio ${formatNum(result.error_before, 3)}`}
          tip={ERROR_TIP}
        />
        <Stat
          nested
          label="AUPRC tras adaptar"
          value={cmp ? signed(cmp.auprc_adapted - cmp.auprc_champion) : null}
          tone={cmp ? (cmp.auprc_adapted > cmp.auprc_champion ? "ok" : "warn") : undefined}
          hint={
            cmp
              ? `frente al campeón · AUC ${signed(cmp.auc_adapted - cmp.auc_champion)} en ${formatInt(cmp.n_events)} accesos`
              : "sin promoción no hay comparación"
          }
          tip="Tras la promoción, el campeón original sigue puntuando en la sombra los mismos accesos. La diferencia de AUPRC y AUC dice si la adaptación ayudó; el error no, porque mezcla calibración."
        />
      </div>
      <p className="text-ink-3 text-xs">
        {formatInt(result.n_events)} accesos ·{" "}
        {countLabel(tried.length, "ciclo con retador", "ciclos con retador")} ·{" "}
        {countLabel(promoted.length, "promovido", "promovidos")} · {formatNum(result.seconds, 1)} s
        de cómputo · modelo final{" "}
        <span className="text-ink-2 font-mono">{result.final_version}</span>
      </p>
    </>
  );
}

function ScenarioChart({ result }: { result: ScenarioResult }) {
  // Cada punto resume un tramo de accesos: se dibuja en su centro.
  const data = result.timeline.map((p, i) => {
    const from = i === 0 ? 0 : result.timeline[i - 1].event;
    return { mid: (from + p.event) / 2, from, to: p.event, error: p.error };
  });
  const detection = result.detections[0];
  const promotions = result.cycles.filter((c) => c.status === "promoted").map((c) => c.event);
  // Marcas cada 0,1 con algo de aire sobre el pico: Recharts las repartía desiguales.
  const steps = Math.ceil((Math.max(0.1, ...data.map((d) => d.error)) + 0.02) * 10);
  const yTicks = Array.from({ length: steps + 1 }, (_, i) => i / 10);

  return (
    <figure>
      <figcaption className="sr-only">
        Error medio del modelo vigente por tramos de accesos. Cambio de época en el acceso{" "}
        {result.change_at}.
        {detection != null ? ` ADWIN alerta en el acceso ${detection}.` : " ADWIN no alerta."}
        {promotions.length > 0
          ? ` Promoción en el acceso ${promotions.join(", ")}.`
          : " Sin promociones."}
      </figcaption>
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 20, right: 16, bottom: 4, left: 0 }}>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="var(--color-chart-grid)"
              vertical={false}
            />
            <ReferenceArea
              x1={result.change_at}
              x2={result.n_events}
              fill="var(--color-ink)"
              fillOpacity={0.04}
            />
            <XAxis
              dataKey="mid"
              type="number"
              domain={[0, result.n_events]}
              stroke={AXIS}
              fontSize={11}
              tickLine={false}
              axisLine={false}
              tickFormatter={(v: number) => formatInt(v)}
            />
            <YAxis
              domain={[0, steps / 10]}
              ticks={yTicks}
              stroke={AXIS}
              fontSize={11}
              tickLine={false}
              axisLine={false}
              width={40}
              tickFormatter={(v: number) => formatNum(v, 2)}
            />
            <Tooltip
              contentStyle={TOOLTIP_STYLE}
              labelStyle={{ color: "var(--color-ink-2)" }}
              cursor={{ stroke: "var(--color-line-strong)", strokeWidth: 1 }}
              labelFormatter={(_, payload) => {
                const p = payload?.[0]?.payload as { from: number; to: number } | undefined;
                return p ? `Accesos ${formatInt(p.from)}–${formatInt(p.to)}` : "";
              }}
              formatter={(v) => [
                <span key="v" className="font-mono tabular-nums">
                  {typeof v === "number" ? formatNum(v, 3) : "—"}
                </span>,
                "Error medio",
              ]}
            />
            <ReferenceLine
              x={result.change_at}
              stroke="var(--color-ink-3)"
              strokeDasharray="4 4"
              label={{
                value: "Cambio de época",
                fill: "var(--color-ink-3)",
                fontSize: 11,
                position: "insideTopRight",
              }}
            />
            {detection != null && (
              <ReferenceLine
                x={detection}
                stroke="var(--color-bad)"
                strokeDasharray="4 4"
                label={{
                  value: "Drift",
                  fill: "var(--color-bad)",
                  fontSize: 11,
                  position: "insideTopLeft",
                }}
              />
            )}
            {promotions.map((p) => (
              <ReferenceLine
                key={p}
                x={p}
                stroke="var(--color-ok)"
                strokeDasharray="2 4"
                label={{
                  value: "Promoción",
                  fill: "var(--color-ok)",
                  fontSize: 11,
                  position: "insideBottomLeft",
                }}
              />
            ))}
            <Line
              type="linear"
              dataKey="error"
              stroke="var(--color-chart-1)"
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}
