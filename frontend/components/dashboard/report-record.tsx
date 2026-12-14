"use client";

import { useEffect, useState } from "react";
import { SEVERITY, SEVERITY_FILL } from "@/components/dashboard/case-actions";
import { RiskBar } from "@/components/dashboard/risk-bar";
import { relevantSignals, signalLabel } from "@/components/dashboard/shap-explanation";
import { RECOMMENDED } from "@/components/dashboard/use-case-report";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/card";
import { Flag, countryName } from "@/components/ui/flag";
import { LocalTime } from "@/components/ui/local-time";
import { StatusBadge } from "@/components/ui/status-badge";
import { MaskedId } from "@/components/ui/masked-id";
import type { ReportAction, ReportDTO } from "@/lib/api";
import { DECISION_LABEL } from "@/lib/decisions";
import { ACTION_LABEL } from "@/lib/reports-labels";
import { cn, formatNum, formatRisk } from "@/lib/utils";

/** Duración en la unidad más grande que llega a uno. */
function elapsed(fromIso: string, toMs: number): string {
  const ms = Math.max(0, toMs - new Date(fromIso).getTime());
  const s = Math.round(ms / 1000);
  if (s < 60) return `${s} s`;
  const m = Math.round(s / 60);
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  const rest = m % 60;
  if (h < 24) return rest ? `${h} h ${rest} min` : `${h} h`;
  return `${Math.floor(h / 24)} d`;
}

/** Cuánto lleva abierto. En estado, porque el reloj del servidor no es el del analista. */
function useOpenFor(iso: string): string | null {
  const [now, setNow] = useState<number | null>(null);
  useEffect(() => {
    setNow(Date.now());
    const id = setInterval(() => setNow(Date.now()), 30_000);
    return () => clearInterval(id);
  }, []);
  return now == null ? null : elapsed(iso, now);
}

function Row({
  label,
  time,
  children,
}: {
  label: string;
  time?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="border-line grid grid-cols-[5.5rem_1fr] gap-3 border-b px-4 py-3 last:border-b-0">
      <div>
        <div className="microlabel">{label}</div>
        {time && (
          <div className="text-ink-3 text-2xs mt-0.5 font-mono">
            <LocalTime iso={time} format="time" />
          </div>
        )}
      </div>
      <div className="text-ink-2 min-w-0 text-xs">{children}</div>
    </div>
  );
}

/** Los tramos encendidos de la acción: la misma escala del diálogo de decisión. */
function SeverityBars({ action }: { action: ReportAction }) {
  const s = SEVERITY.find((x) => x.action === action);
  if (!s) return null;
  return (
    <span aria-hidden className="flex w-8 shrink-0 gap-0.5">
      {[1, 2, 3, 4].map((i) => (
        <span
          key={i}
          className={cn(
            "h-3 flex-1 rounded-xs",
            i <= s.level ? SEVERITY_FILL[s.tone] : "bg-surface-2",
          )}
        />
      ))}
    </span>
  );
}

function Signals({ shap }: { shap: ReportDTO["shap"] }) {
  if (!shap || shap.contributions.length === 0) {
    return (
      <p className="text-ink-3">
        Este reporte se archivó antes de que las señales se guardaran con el caso.
      </p>
    );
  }
  const top = relevantSignals(shap.contributions, 3);
  if (top.length === 0) {
    return <p className="text-ink-3">Ninguna señal movió el riesgo más de 0,05.</p>;
  }
  return (
    <>
      <span className="flex flex-wrap gap-1.5">
        {top.map((c) => (
          <Badge key={c.feature} tone={c.contribution >= 0 ? "bad" : "ok"}>
            {signalLabel(c)}{" "}
            <span className="font-mono">
              {c.contribution >= 0 ? "+" : "−"}
              {formatNum(Math.abs(c.contribution), 2)}
            </span>
          </Badge>
        ))}
      </span>
      <p className="text-ink-3 mt-1.5">Las señales que más movieron el riesgo del acceso.</p>
    </>
  );
}

/**
 * El reporte como acta: qué se detectó, por qué, qué se decidió y qué aprendió el
 * modelo. Sustituye a la rejilla de seis cajas iguales, que ni ordenaba los hechos
 * ni guardaba la explicación que justificó la decisión.
 */
export function ReportRecord({
  report,
  resolving,
  onResolve,
  loopFailed = false,
}: {
  report: ReportDTO;
  /** Sin `onResolve` el acta es de solo lectura: no se ofrece resolver. */
  resolving?: ReportAction | null;
  onResolve?: (action: ReportAction) => void;
  /** Se resolvió aquí, pero `/feedback` no respondió. */
  loopFailed?: boolean;
}) {
  const openFor = useOpenFor(report.createdAt);
  const recommended = RECOMMENDED[report.decision];
  const [selected, setSelected] = useState<ReportAction>(recommended);
  const resolved = report.status === "resolved" && report.action;

  return (
    <div className="space-y-3">
      <Panel className="p-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              {report.country && (
                <Flag
                  iso={report.country}
                  alt={countryName(report.country)}
                  className="h-3 w-4.5 shrink-0 rounded-xs"
                />
              )}
              <MaskedId id={report.userId} className="text-ink text-xs" />
            </div>
            <div className="text-ink-3 mt-1 text-xs">
              {report.country ? countryName(report.country) : "Origen desconocido"}
            </div>
          </div>
          <StatusBadge decision={report.decision} />
        </div>
        <RiskBar score={report.riskScore} className="mt-3" />
      </Panel>

      <Panel className="overflow-hidden">
        <Row label="Detectado" time={report.createdAt}>
          El modelo puntuó el acceso en{" "}
          <span className="text-ink font-mono font-semibold">
            {formatRisk(report.riskScore, 1)}
          </span>{" "}
          y decidió <b className="text-ink">{DECISION_LABEL[report.decision].toLowerCase()}</b>.
        </Row>

        <Row label="Por qué">
          <Signals shap={report.shap} />
        </Row>

        {resolved && report.action ? (
          <>
            <Row label="Decidido" time={report.resolvedAt ?? report.updatedAt}>
              <span className="flex items-center gap-2.5">
                <SeverityBars action={report.action} />
                <span>
                  <b className="text-ink">{ACTION_LABEL[report.action]}</b> ·{" "}
                  {SEVERITY.find((s) => s.action === report.action)?.impact}
                </span>
              </span>
            </Row>
            {loopFailed ? (
              <Row label="Aprendió">
                <span className="text-warn">
                  No se pudo enviar al loop adaptativo: el reporte quedó resuelto, pero el caso no
                  alimentó el reentrenamiento.
                </span>
              </Row>
            ) : (
              <Row label="Aprendió" time={report.resolvedAt ?? report.updatedAt}>
                El caso entró al loop adaptativo como{" "}
                {report.action === "false_positive" ? "acceso legítimo" : "fraude confirmado"}.
              </Row>
            )}
          </>
        ) : (
          <Row label="Pendiente">Sin acción tomada{openFor && <> · abierto hace {openFor}</>}.</Row>
        )}
      </Panel>

      {!resolved && onResolve && (
        <Panel className="overflow-hidden">
          <div
            role="radiogroup"
            aria-label="Acción para resolver el caso"
            className="divide-line divide-y"
          >
            <div className="microlabel border-line flex justify-between border-b px-4 py-2">
              <span>Menos consecuencia</span>
              <span>Más</span>
            </div>
            {SEVERITY.map((s) => {
              const on = selected === s.action;
              return (
                <button
                  key={s.action}
                  role="radio"
                  aria-checked={on}
                  onClick={() => setSelected(s.action)}
                  disabled={resolving != null}
                  className={cn(
                    "flex w-full items-center gap-3 px-4 py-2.5 text-left transition-colors",
                    on ? "bg-accent-soft ring-ink/15 ring-1 ring-inset" : "hover:bg-surface-2",
                  )}
                >
                  <SeverityBars action={s.action} />
                  <span className="min-w-0 flex-1">
                    <span className="text-ink block text-sm font-medium">
                      {ACTION_LABEL[s.action]}
                    </span>
                    <span className="text-ink-3 block text-xs">{s.impact}</span>
                  </span>
                  {s.action === recommended && (
                    <Badge tone="ok" className="shrink-0">
                      Sugerido
                    </Badge>
                  )}
                </button>
              );
            })}
          </div>
          <div className="border-line border-t p-3">
            <Button
              variant="primary"
              className="w-full"
              onClick={() => onResolve(selected)}
              disabled={resolving != null}
            >
              {resolving ? "Resolviendo…" : `Resolver como ${ACTION_LABEL[selected].toLowerCase()}`}
            </Button>
          </div>
        </Panel>
      )}
    </div>
  );
}

/** Lo que va bajo el título del diálogo: el desenlace en una línea. */
export function reportSubtitle(report: ReportDTO): string {
  if (report.status === "resolved" && report.resolvedAt) {
    return `Cerrado en ${elapsed(report.createdAt, new Date(report.resolvedAt).getTime())}`;
  }
  return "En análisis";
}
