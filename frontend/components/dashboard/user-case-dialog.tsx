"use client";

import { useEffect, useState } from "react";
import { CaseActionBar } from "@/components/dashboard/case-action-bar";
import { DecisionDialog } from "@/components/dashboard/decision-dialog";
import {
  UserProfileView,
  buildEvent,
  buildReason,
  precomputedShap,
} from "@/components/dashboard/user-profile";
import { useCaseReport } from "@/components/dashboard/use-case-report";
import { Dialog } from "@/components/ui/dialog";
import { MaskedId } from "@/components/ui/masked-id";
import { decisionFromScore, type ReportAction, type UserProfile } from "@/lib/api";
import { useThresholds } from "@/lib/use-thresholds";
import { countLabel } from "@/lib/utils";

type View = "profile" | "decision";

export interface ResolvedCase {
  action: ReportAction;
  reportId: number | null;
  reportCode: string | null;
  feedbackOk: boolean | null;
}

/* Las dos superficies del caso, y la navegación entre ellas */
export function UserCaseDialog({
  user,
  open,
  onClose,
  onResolved,
}: {
  user: UserProfile | null;
  open: boolean;
  onClose: () => void;
  /** Se resolvió el caso: la lista avisa y se refresca (la cuenta sale del triage). */
  onResolved?: (info: ResolvedCase) => void;
}) {
  const [view, setView] = useState<View>("profile");
  const thresholds = useThresholds();

  // Cada cuenta empieza siempre por la ficha.
  useEffect(() => {
    if (open) setView("profile");
  }, [open, user?.user_id]);

  if (!user) return null;

  const decision = decisionFromScore(user.risk_max, thresholds);
  const summary = [
    countLabel(user.n_logins, "acceso", "accesos"),
    countLabel(user.n_countries, "país", "países"),
    countLabel(user.devices.length, "dispositivo", "dispositivos"),
  ].join(" · ");

  return (
    <CaseDialogs
      user={user}
      open={open}
      view={view}
      setView={setView}
      onClose={onClose}
      onResolved={onResolved}
      decision={decision}
      summary={summary}
    />
  );
}

function CaseDialogs({
  user,
  open,
  view,
  setView,
  onClose,
  onResolved,
  decision,
  summary,
}: {
  user: UserProfile;
  open: boolean;
  view: View;
  setView: (v: View) => void;
  onClose: () => void;
  onResolved?: (info: ResolvedCase) => void;
  decision: ReturnType<typeof decisionFromScore>;
  summary: string;
}) {
  // El hook vive aquí para que la barra de la ficha y el diálogo de decisión
  // compartan el mismo caso: si se resuelve en uno, el otro ya lo sabe.
  const report = useCaseReport({
    userId: user.user_id,
    riskScore: user.risk_max,
    decision,
    country: user.home_country ?? user.countries[0],
    reason: buildReason(user),
    event: buildEvent(user),
    shap: user.shap ?? null,
  });

  function openDecision() {
    // El caso se abre en segundo plano: esperar al POST retrasaba el diálogo ~350 ms.
    // `resolve()` lo crea igual si todavía no existe.
    if (report.stage === "detected") void report.startAnalysis();
    setView("decision");
  }

  async function resolve(action: ReportAction) {
    const result = await report.resolve(action);
    if (!result) return; // falló: el error se queda visible en el diálogo
    // El caso queda cerrado: se vuelve a la lista, no a la ficha de una cuenta
    // que el triage acaba de ocultar. El aviso lo da el snackbar de la lista.
    setView("profile");
    onResolved?.({ action, ...result });
    onClose();
  }

  return (
    <>
      <Dialog
        open={open && view === "profile"}
        onClose={onClose}
        title={
          <>
            Cuenta <MaskedId id={user.user_id} />
          </>
        }
        description="Ficha de la cuenta y acciones del caso"
        size="xl"
        footer={<CaseActionBar report={report} onStartDecision={openDecision} />}
      >
        <UserProfileView user={user} />
      </Dialog>

      <DecisionDialog
        open={open && view === "decision"}
        onBack={() => setView("profile")}
        onCloseAll={onClose}
        userId={user.user_id}
        riskScore={user.risk_max}
        decision={decision}
        summary={summary}
        shap={precomputedShap(user, decision)}
        recommended={report.recommendedAction}
        submitting={report.submitting}
        error={report.error}
        onResolve={resolve}
      />
    </>
  );
}
