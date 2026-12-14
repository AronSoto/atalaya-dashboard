"use client";

import { useCallback, useEffect, useState } from "react";
import {
  createReport,
  getReportByUser,
  submitFeedback,
  updateReport,
  type Decision,
  type FeedbackCaseStatus,
  type LoginEvent,
  type ReportAction,
  type UserShap,
} from "@/lib/api";

export type CaseStage = "detected" | "analyzing" | "resolved";

/** Acción que el modelo sugiere para cada decisión. */
export const RECOMMENDED: Record<Decision, ReportAction> = {
  allow: "false_positive",
  step_up: "notify",
  block: "total",
};

export interface ResolveResult {
  reportId: number | null;
  reportCode: string | null;
  feedbackOk: boolean;
}

export interface CaseReport {
  stage: CaseStage;
  /** Acción que el modelo sugiere para la decisión de esta cuenta. */
  recommendedAction: ReportAction;
  resolution: ReportAction | null;
  reportId: number | null;
  reportCode: string | null;
  /** `null` mientras no se resolvió; `false` si el reporte se guardó pero el loop no lo recibió. */
  feedbackOk: boolean | null;
  /** Qué hizo el loop con el caso: entró, ya estaba o se corrigió su etiqueta. */
  feedbackStatus: FeedbackCaseStatus | null;
  promotedVersion: string | null;
  loading: boolean;
  submitting: boolean;
  error: string | null;
  startAnalysis: () => Promise<void>;
  /** Devuelve el resultado: leerlo del estado justo tras el await da el valor anterior. */
  resolve: (action: ReportAction) => Promise<ResolveResult | null>;
  reopen: () => void;
}

/**
 * Estado del caso de una cuenta. Vivía dentro de `StateMachine`; ahora lo
 * comparten la barra de acción de la ficha y el diálogo de decisión, que son
 * dos superficies distintas sobre el mismo caso.
 */
export function useCaseReport({
  userId,
  riskScore,
  decision,
  country,
  reason,
  event,
  shap,
}: {
  userId: string;
  riskScore: number;
  decision: Decision;
  country?: string;
  reason?: string;
  event: LoginEvent;
  shap?: UserShap | null;
}): CaseReport {
  const [stage, setStage] = useState<CaseStage>("detected");
  const [resolution, setResolution] = useState<ReportAction | null>(null);
  const [reportId, setReportId] = useState<number | null>(null);
  const [reportCode, setReportCode] = useState<string | null>(null);
  const [feedbackOk, setFeedbackOk] = useState<boolean | null>(null);
  const [feedbackStatus, setFeedbackStatus] = useState<FeedbackCaseStatus | null>(null);
  const [promotedVersion, setPromotedVersion] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Al abrir la ficha se reanuda el reporte existente de la cuenta, sin duplicar.
  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    getReportByUser(userId)
      .then((rep) => {
        if (cancelled || !rep) return;
        setReportId(rep.id);
        setReportCode(rep.code);
        if (rep.status === "resolved" && rep.action) {
          setResolution(rep.action);
          setStage("resolved");
        } else {
          setStage("analyzing");
        }
      })
      .catch(() => {})
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [userId]);

  const startAnalysis = useCallback(async () => {
    if (stage !== "detected") return;
    setSubmitting(true);
    setError(null);
    try {
      const rep = await createReport({ userId, riskScore, decision, reason, country, shap });
      setReportId(rep.id);
      setReportCode(rep.code);
      setStage("analyzing");
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo abrir el caso");
    } finally {
      setSubmitting(false);
    }
  }, [stage, userId, riskScore, decision, reason, country, shap]);

  // Postgres es la fuente de verdad del caso; el feedback a FastAPI es
  // best-effort. Antes su fallo era invisible: ahora `feedbackOk` lo expone,
  // porque es lo que alimenta el loop adaptativo (D2).
  const resolve = useCallback(
    async (action: ReportAction): Promise<ResolveResult | null> => {
      setSubmitting(true);
      setError(null);
      setPromotedVersion(null);
      try {
        const [rep, feedback] = await Promise.all([
          reportId == null
            ? createReport({ userId, riskScore, decision, action, reason, country, shap })
            : updateReport(reportId, { action }),
          // Un reporte por cuenta: el userId identifica el caso. Deshacer y volver a
          // resolver no cuenta el acceso dos veces en ADWIN ni en el reentrenamiento.
          submitFeedback(event, action !== "false_positive", userId).catch(() => null),
        ]);
        setReportId(rep.id);
        setReportCode(rep.code);
        setResolution(action);
        setStage("resolved");
        setFeedbackOk(feedback != null);
        setFeedbackStatus(feedback?.case_status ?? null);
        if (feedback?.retrain?.status === "promoted" && feedback.retrain.new_version) {
          setPromotedVersion(feedback.retrain.new_version);
        }
        return { reportId: rep.id, reportCode: rep.code, feedbackOk: feedback != null };
      } catch (e) {
        setError(e instanceof Error ? e.message : "No se pudo generar el reporte");
        return null;
      } finally {
        setSubmitting(false);
      }
    },
    [reportId, userId, riskScore, decision, reason, country, event, shap],
  );

  const reopen = useCallback(() => {
    setStage("analyzing");
    setResolution(null);
    setFeedbackOk(null);
    setFeedbackStatus(null);
    setPromotedVersion(null);
    if (reportId != null) updateReport(reportId, { status: "investigating" }).catch(() => {});
  }, [reportId]);

  return {
    stage,
    recommendedAction: RECOMMENDED[decision],
    resolution,
    reportId,
    reportCode,
    feedbackOk,
    feedbackStatus,
    promotedVersion,
    loading,
    submitting,
    error,
    startAnalysis,
    resolve,
    reopen,
  };
}
