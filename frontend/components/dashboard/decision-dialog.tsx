"use client";

import { useState } from "react";
import { ArrowLeft } from "@phosphor-icons/react";
import { RiskBar } from "@/components/dashboard/risk-bar";
import { relevantSignals, signalLabel } from "@/components/dashboard/shap-explanation";
import { SEVERITY, SEVERITY_FILL } from "@/components/dashboard/case-actions";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { LoadingOverlay } from "@/components/ui/loading-overlay";
import { StatusBadge } from "@/components/ui/status-badge";
import { MaskedId } from "@/components/ui/masked-id";
import type { Decision, ExplainResponse, ReportAction } from "@/lib/api";
import { ACTION_LABEL } from "@/lib/reports-labels";
import { cn, formatNum } from "@/lib/utils";

/** Las tres señales que más pesaron, para no obligar a volver a la ficha. */
function TopSignals({ shap }: { shap: ExplainResponse | null }) {
  const top = relevantSignals(shap?.contributions ?? [], 3);
  if (top.length === 0) return null;
  return (
    <div className="mt-2.5 flex flex-wrap gap-1.5">
      {top.map((c) => (
        <span
          key={c.feature}
          className={cn(
            "text-2xs rounded-sm px-1.5 py-0.5",
            c.contribution >= 0 ? "bg-bad-bg text-bad" : "bg-ok-bg text-ok",
          )}
        >
          {signalLabel(c)} {c.contribution >= 0 ? "+" : "−"}
          {formatNum(Math.abs(c.contribution), 2)}
        </span>
      ))}
    </div>
  );
}

/**
 * Diálogo de decisión. **Reemplaza** a la ficha en vez de apilarse encima: al
 * abrirlo la ficha se cierra, y el fondo o Escape la restauran. Por eso lleva la
 * evidencia mínima arriba — cuenta, riesgo y señales — y un «Volver a la ficha»
 * visible, para que el camino de vuelta no dependa de un gesto invisible.
 */
export function DecisionDialog({
  open,
  onBack,
  onCloseAll,
  userId,
  riskScore,
  decision,
  summary,
  shap,
  recommended,
  submitting,
  error,
  onResolve,
}: {
  open: boolean;
  /** Fondo, Escape y «Volver a la ficha»: reabre la ficha donde estaba. */
  onBack: () => void;
  /** La ✕: cierra toda la pila y vuelve a la lista. */
  onCloseAll: () => void;
  userId: string;
  riskScore: number;
  decision: Decision;
  summary: string;
  shap: ExplainResponse | null;
  recommended: ReportAction;
  submitting: boolean;
  error: string | null;
  onResolve: (action: ReportAction) => void;
}) {
  const [selected, setSelected] = useState<ReportAction>(recommended);

  return (
    <Dialog
      open={open}
      onClose={onCloseAll}
      onDismiss={onBack}
      title="Resolver el caso"
      description="De menor a mayor consecuencia para el titular"
      size="md"
      headerLead={
        <button
          onClick={onBack}
          className="text-ink-2 hover:text-ink mb-1.5 inline-flex items-center gap-1.5 text-xs font-medium transition-colors"
        >
          <ArrowLeft size={13} weight="bold" />
          Volver a la ficha
        </button>
      }
      overlay={
        // Grabar la decisión escribe el reporte y recarga la cola: es la espera
        // más larga del caso y la que el analista no puede interrumpir.
        submitting ? (
          <LoadingOverlay
            scope="container"
            size={84}
            title="Registrando la decisión"
            detail="Se generará el reporte y el caso pasará al reentrenamiento."
          />
        ) : null
      }
      footer={
        <div className="flex gap-2">
          <Button variant="secondary" className="flex-1" onClick={onBack} disabled={submitting}>
            Cancelar
          </Button>
          <Button
            variant="primary"
            className="flex-[2]"
            onClick={() => onResolve(selected)}
            disabled={submitting}
          >
            {submitting ? "Resolviendo…" : `Resolver como ${ACTION_LABEL[selected].toLowerCase()}`}
          </Button>
        </div>
      }
    >
      <div className="space-y-3">
        {error && <Alert title={error} hint="docker compose up -d db" />}

        <div className="bg-surface border-line rounded-md border p-3.5">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <MaskedId id={userId} className="text-ink text-sm font-semibold" />
              <div className="text-ink-3 mt-0.5 text-xs">{summary}</div>
            </div>
            <StatusBadge decision={decision} />
          </div>
          <RiskBar score={riskScore} meaning className="mt-3" />
          <TopSignals shap={shap} />
        </div>

        <div
          role="radiogroup"
          aria-label="Acción para resolver el caso"
          className="border-line divide-line bg-surface divide-y overflow-hidden rounded-md border"
        >
          <div className="text-ink-3 text-2xs border-line flex justify-between border-b px-3.5 py-2 tracking-[0.08em] uppercase">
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
                disabled={submitting}
                className={cn(
                  "flex w-full items-center gap-3 px-3.5 py-2.5 text-left transition-colors",
                  on ? "bg-accent-soft ring-ink/15 ring-1 ring-inset" : "hover:bg-surface-2",
                )}
              >
                {/* La severidad se dibuja: la posición en la lista y los tramos
                    encendidos dicen cuánto le cuesta al titular. */}
                <span aria-hidden className="flex w-9 shrink-0 gap-0.5">
                  {[1, 2, 3, 4].map((i) => (
                    <span
                      key={i}
                      className={cn(
                        "h-4 flex-1 rounded-xs",
                        i <= s.level ? SEVERITY_FILL[s.tone] : "bg-surface-2",
                      )}
                    />
                  ))}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="text-ink block text-sm font-semibold">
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

        <p className="text-ink-3 text-xs">
          {SEVERITY.find((s) => s.action === selected)?.consequence} Se generará un reporte y el
          caso alimentará el reentrenamiento del modelo.
        </p>
      </div>
    </Dialog>
  );
}
