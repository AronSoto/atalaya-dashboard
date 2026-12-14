"use client";

import { ArrowCounterClockwise, CheckCircle } from "@phosphor-icons/react";
import { SEVERITY_BY_ACTION } from "@/components/dashboard/case-actions";
import type { CaseReport } from "@/components/dashboard/use-case-report";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { FeedbackCaseStatus, ReportAction } from "@/lib/api";
import { ACTION_LABEL } from "@/lib/reports-labels";

/** Qué hizo el loop con el caso; sin `case_status` (API anterior) vale como entrada nueva. */
const FEEDBACK_NOTE: Record<FeedbackCaseStatus, string> = {
  new: "alimentó el loop adaptativo",
  repeated: "ya estaba en el loop adaptativo: no se contó dos veces",
  corrected: "corrigió su etiqueta en el loop adaptativo",
};

/**
 * Confirmación en línea: sustituye al diálogo con el check animado de 850 ms.
 * La acción la disparó el analista, así que no necesita ceremonia — necesita
 * constancia de que se guardó, el código del reporte y una salida si se equivocó.
 */
function Resolved({
  action,
  reportCode,
  feedbackOk,
  feedbackStatus,
  onReopen,
}: {
  action: ReportAction;
  reportCode: string | null;
  feedbackOk: boolean | null;
  feedbackStatus: FeedbackCaseStatus | null;
  onReopen: () => void;
}) {
  return (
    <div className="reveal-fast flex min-w-0 flex-1 items-center gap-3">
      <span className="bg-ok-bg text-ok grid h-8 w-8 shrink-0 place-items-center rounded-full">
        <CheckCircle size={19} weight="fill" />
      </span>
      <div className="min-w-0 flex-1">
        <div className="text-ink text-sm font-semibold">Resuelto · {ACTION_LABEL[action]}</div>
        <div className="text-ink-3 text-xs">
          {reportCode && (
            <>
              Reporte <span className="text-ink font-mono font-medium">{reportCode}</span>
            </>
          )}
          {/* Antes, si el feedback fallaba nadie se enteraba — y es lo que
              alimenta el loop adaptativo. */}
          {feedbackOk === false && (
            <span className="text-warn"> · no se pudo enviar al loop adaptativo</span>
          )}
          {feedbackOk === true && <span> · {FEEDBACK_NOTE[feedbackStatus ?? "new"]}</span>}
        </div>
      </div>
      <Button variant="ghost" size="sm" onClick={onReopen} className="shrink-0">
        <ArrowCounterClockwise size={13} />
        Deshacer
      </Button>
    </div>
  );
}

/**
 * Barra fija al pie de la ficha. La decisión deja de estar al final de un
 * scroll: siempre está a la vista, con la recomendación del modelo al lado.
 */
export function CaseActionBar({
  report,
  onStartDecision,
}: {
  report: CaseReport;
  /** Abre el diálogo de decisión (y cierra la ficha). */
  onStartDecision: () => void;
}) {
  if (report.loading) {
    return (
      <div className="flex items-center gap-3">
        <Skeleton className="h-4 w-40" />
        <Skeleton className="ml-auto h-9 w-36 rounded-md" />
      </div>
    );
  }

  if (report.stage === "resolved" && report.resolution) {
    return (
      <Resolved
        action={report.resolution}
        reportCode={report.reportCode}
        feedbackOk={report.feedbackOk}
        feedbackStatus={report.feedbackStatus}
        onReopen={report.reopen}
      />
    );
  }

  const recommended = SEVERITY_BY_ACTION[report.recommendedAction];

  return (
    <div className="flex flex-wrap items-center gap-3">
      <div className="min-w-0 flex-1">
        <div className="text-ink-3 text-2xs tracking-[0.09em] uppercase">
          Recomendación del modelo
        </div>
        <div className="text-ink mt-0.5 text-sm font-semibold">
          {ACTION_LABEL[report.recommendedAction]}
          <span className="text-ink-3 ml-2 text-xs font-normal">{recommended.impact}</span>
        </div>
      </div>
      <Button variant="primary" onClick={onStartDecision} disabled={report.submitting}>
        {report.stage === "analyzing" ? "Resolver el caso" : "Iniciar análisis"}
      </Button>
    </div>
  );
}
