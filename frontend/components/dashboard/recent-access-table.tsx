"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { UserCaseDialog, type ResolvedCase } from "@/components/dashboard/user-case-dialog";
import { Alert } from "@/components/ui/alert";
import { Flag, countryName } from "@/components/ui/flag";
import { StatusBadge } from "@/components/ui/status-badge";
import { RowButton, Table, Td, Th } from "@/components/ui/table";
import { MaskedId } from "@/components/ui/masked-id";
import { Toast } from "@/components/ui/toast";
import {
  decisionFromScore,
  getUserById,
  updateReport,
  type AccessEvent,
  type DecisionThresholds,
  type UserProfile,
} from "@/lib/api";
import { DECISION_TEXT } from "@/lib/decisions";
import { ACTION_LABEL } from "@/lib/reports-labels";
import { cn, formatRisk, maskId } from "@/lib/utils";

/** Fecha original del acceso, en UTC: es la del dataset, no la de hoy. */
function fmtDate(iso: string): string {
  return new Date(iso).toLocaleString("es-PE", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZone: "UTC",
  });
}

/** Tabla interactiva del panel: la fila abre la ficha de esa cuenta. */
export function RecentAccessTable({
  events,
  thresholds,
  profiles,
}: {
  events: AccessEvent[];
  thresholds: DecisionThresholds;
  /** Fichas ya servidas: el clic no debería esperar a la red. */
  profiles: UserProfile[];
}) {
  const router = useRouter();
  const [busy, setBusy] = useState<string | null>(null);
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [resolved, setResolved] = useState<ResolvedCase | null>(null);
  const served = useMemo(() => new Map(profiles.map((p) => [p.user_id, p])), [profiles]);

  async function openCase(userId: string) {
    const ready = served.get(userId);
    if (ready) {
      setProfile(ready);
      return;
    }
    // Solo si la cuenta no venía servida: no debería pasar, pero el panel lista
    // accesos y una cuenta podría haberse ido de la tabla `users`.
    setBusy(userId);
    setError(null);
    try {
      setProfile(await getUserById(userId));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo abrir la cuenta");
    } finally {
      setBusy(null);
    }
  }

  return (
    <>
      {error && (
        <div className="px-4 pt-3">
          <Alert title={error} hint="docker compose up -d db" />
        </div>
      )}

      <Table minWidth={620}>
        <thead>
          <tr>
            <Th>Fecha (UTC)</Th>
            <Th>Cuenta</Th>
            <Th>Origen</Th>
            <Th>Dispositivo</Th>
            <Th align="right">Riesgo</Th>
            <Th>Decisión</Th>
          </tr>
        </thead>
        <tbody>
          {events.map((e) => {
            const decision = decisionFromScore(e.risk, thresholds);
            return (
              <RowButton
                key={e.id}
                label={`Analizar el acceso de la cuenta ${maskId(e.user_id)}`}
                onActivate={() => openCase(e.user_id)}
                className={cn(busy === e.user_id && "opacity-55")}
              >
                <Td className="text-ink-3 font-mono text-xs">{fmtDate(e.time)}</Td>
                <Td className="text-ink text-xs">
                  <MaskedId id={e.user_id} />
                </Td>
                <Td>
                  {e.country ? (
                    <span className="flex items-center gap-2">
                      <Flag iso={e.country} className="h-3 w-4.5 shrink-0 rounded-xs" />
                      <span className="text-xs">{countryName(e.country)}</span>
                    </span>
                  ) : (
                    "—"
                  )}
                </Td>
                <Td className="text-xs">{e.device ?? "—"}</Td>
                <Td className={cn("text-right font-mono font-semibold", DECISION_TEXT[decision])}>
                  {formatRisk(e.risk)}
                </Td>
                <Td>
                  <StatusBadge decision={decision} />
                </Td>
              </RowButton>
            );
          })}
        </tbody>
      </Table>

      <UserCaseDialog
        user={profile}
        open={profile !== null}
        onClose={() => setProfile(null)}
        // Resolver saca la cuenta del triage: el panel servido tiene que releerse.
        onResolved={(info) => {
          setProfile(null);
          setResolved(info);
          router.refresh();
        }}
      />

      {/* mismo aviso que Usuarios */}
      <Toast
        open={resolved !== null}
        title={resolved ? `Resuelto · ${ACTION_LABEL[resolved.action]}` : ""}
        detail={
          resolved && (
            <>
              {resolved.reportCode && <>Reporte {resolved.reportCode} · </>}
              {resolved.feedbackOk === false
                ? "no se pudo enviar al loop adaptativo"
                : "pasa a Casos resueltos"}
            </>
          )
        }
        actionLabel="Deshacer"
        onAction={() => {
          const id = resolved?.reportId;
          setResolved(null);
          if (id == null) return;
          updateReport(id, { status: "investigating" })
            .then(() => router.refresh())
            .catch(() => {});
        }}
        onClose={() => setResolved(null)}
      />
    </>
  );
}
