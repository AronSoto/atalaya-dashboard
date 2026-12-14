"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowClockwise, CaretLeft, CaretRight } from "@phosphor-icons/react";
import { PageHeader } from "@/components/dashboard/page-header";
import { ReportRecord, reportSubtitle } from "@/components/dashboard/report-record";
import { caseReason } from "@/components/dashboard/shap-explanation";
import { buildEvent } from "@/components/dashboard/user-profile";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { LoadingOverlay } from "@/components/ui/loading-overlay";
import { EmptyState } from "@/components/ui/empty-state";
import { Flag, countryName } from "@/components/ui/flag";
import { TableSkeleton } from "@/components/ui/skeleton";
import { StatusBadge } from "@/components/ui/status-badge";
import { Tabs } from "@/components/ui/tabs";
import { RowButton, Table, Td, Th } from "@/components/ui/table";
import { MaskedId } from "@/components/ui/masked-id";
import {
  getReports,
  getUserById,
  submitFeedback,
  updateReport,
  type FeedbackResponse,
  type ReportAction,
  type ReportDTO,
  type ReportsList,
  type ReportStatus,
} from "@/lib/api";
import { DECISION_TEXT } from "@/lib/decisions";
import { ACTION_LABEL, STATUS_LABEL, STATUS_TONE } from "@/lib/reports-labels";
import { cn, formatRisk } from "@/lib/utils";

/** El mismo envío que la ficha. */
function sendToLoop(report: ReportDTO, action: ReportAction): Promise<FeedbackResponse | null> {
  return getUserById(report.userId)
    .then((user) => submitFeedback(buildEvent(user), action !== "false_positive", user.user_id))
    .catch(() => null);
}

function fmtShort(iso: string): string {
  return new Date(iso).toLocaleString("es-PE", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

/** Cliente por el filtro y el diálogo; la primera página llega servida en `initial`. */
export function ReportsView({ initial, pageSize }: { initial: ReportsList; pageSize: number }) {
  const [filter, setFilter] = useState<ReportStatus | "all">("all");
  const [page, setPage] = useState(1);
  const [reports, setReports] = useState<ReportDTO[]>(initial.reports);
  const [stats, setStats] = useState(initial.stats);
  const [totalPages, setTotalPages] = useState(initial.totalPages);
  const [loading, setLoading] = useState(false);
  const [initialLoad, setInitialLoad] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<ReportDTO | null>(null);
  const [resolving, setResolving] = useState<ReportAction | null>(null);
  const [loopFailed, setLoopFailed] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    return getReports({ status: filter, page, pageSize })
      .then((d) => {
        setReports(d.reports);
        setStats(d.stats);
        setTotalPages(d.totalPages);
        setError(null);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Error"))
      .finally(() => {
        setLoading(false);
        setInitialLoad(false);
      });
  }, [filter, page, pageSize]);

  useEffect(() => setPage(1), [filter]);

  const seeded = useRef(true);
  useEffect(() => {
    if (seeded.current) {
      seeded.current = false;
      return;
    }
    load();
  }, [load]);

  function openDetail(r: ReportDTO) {
    setSelected(r);
    setResolving(null);
    setLoopFailed(false);
  }

  async function resolveReport(action: ReportAction) {
    if (!selected) return;
    setResolving(action);
    try {
      // como la ficha: loop best-effort
      const [updated, feedback] = await Promise.all([
        updateReport(selected.id, { action }),
        sendToLoop(selected, action),
      ]);
      setSelected(updated);
      setLoopFailed(feedback == null);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo resolver el reporte");
    } finally {
      setResolving(null);
    }
  }

  // Solo se ofrecen filtros para estados que existen: antes la cabecera contaba
  // los «Abierto» pero ninguna pestaña podía aislarlos.
  const filters: { value: ReportStatus | "all"; label: string; n: number }[] = [
    { value: "all", label: "Todos", n: stats.total },
    ...(stats.open > 0
      ? [{ value: "open" as const, label: STATUS_LABEL.open, n: stats.open }]
      : []),
    { value: "investigating", label: STATUS_LABEL.investigating, n: stats.investigating },
    { value: "resolved", label: STATUS_LABEL.resolved, n: stats.resolved },
  ];

  const pending = stats.open + stats.investigating;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reportes"
        summary={
          pending > 0
            ? `${pending} ${pending === 1 ? "caso espera" : "casos esperan"} decisión.`
            : "No hay casos pendientes."
        }
      />

      {error && (
        <Alert title={`No se pudo cargar la cola: ${error}`} hint="docker compose up -d db" />
      )}

      <Tabs
        items={filters.map((f) => ({ value: f.value, label: f.label, count: f.n }))}
        value={filter}
        onChange={setFilter}
        label="Filtrar por estado"
        action={
          <Button size="sm" onClick={() => load()} disabled={loading}>
            <ArrowClockwise size={13} className={loading ? "animate-spin" : ""} />
            Actualizar
          </Button>
        }
      />

      <Panel className="overflow-hidden">
        {initialLoad ? (
          <TableSkeleton weights={[9, 17, 8, 14, 12, 22, 12, 13]} rows={6} />
        ) : reports.length === 0 ? (
          <EmptyState
            title="No hay reportes en esta vista"
            hint="Los casos se abren desde la ficha de una cuenta, en Usuarios."
          />
        ) : (
          <Table minWidth={880}>
            <thead>
              <tr>
                <Th>Reporte</Th>
                <Th>Cuenta</Th>
                <Th align="right">Riesgo</Th>
                <Th>Decisión</Th>
                <Th>Acción</Th>
                <Th>Motivo</Th>
                <Th>Estado</Th>
                <Th align="right">Generado</Th>
              </tr>
            </thead>
            <tbody>
              {reports.map((r) => (
                <RowButton
                  key={r.id}
                  label={`Abrir el reporte ${r.code}`}
                  onActivate={() => openDetail(r)}
                >
                  <Td className="text-ink font-mono text-xs font-medium">{r.code}</Td>
                  <Td>
                    <span className="flex items-center gap-2">
                      {r.country && (
                        <Flag
                          iso={r.country}
                          alt={countryName(r.country)}
                          className="h-3 w-4.5 shrink-0 rounded-xs"
                        />
                      )}
                      <MaskedId id={r.userId} className="text-ink text-xs" />
                    </span>
                  </Td>
                  <Td
                    className={cn("text-right font-mono font-semibold", DECISION_TEXT[r.decision])}
                  >
                    {formatRisk(r.riskScore, 1)}
                  </Td>
                  <Td>
                    <StatusBadge decision={r.decision} />
                  </Td>
                  <Td className="text-xs">{r.action ? ACTION_LABEL[r.action] : "—"}</Td>
                  <Td className="max-w-56 truncate text-xs">
                    {caseReason(r.shap?.contributions) ?? r.reason ?? "—"}
                  </Td>
                  <Td>
                    <Badge tone={STATUS_TONE[r.status]} dot>
                      {STATUS_LABEL[r.status]}
                    </Badge>
                  </Td>
                  <Td className="text-ink-3 text-right font-mono text-xs">
                    {fmtShort(r.createdAt)}
                  </Td>
                </RowButton>
              ))}
            </tbody>
          </Table>
        )}

        {totalPages > 1 && (
          <div className="border-line flex items-center justify-between gap-2 border-t px-4 py-3">
            <span className="text-ink-3 text-xs">
              Página {page} de {totalPages}
            </span>
            <div className="flex gap-1.5">
              <Button
                size="sm"
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page <= 1 || loading}
              >
                <CaretLeft size={12} /> Anterior
              </Button>
              <Button
                size="sm"
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page >= totalPages || loading}
              >
                Siguiente <CaretRight size={12} />
              </Button>
            </div>
          </div>
        )}
      </Panel>

      <Dialog
        open={selected != null}
        onClose={() => setSelected(null)}
        title={selected ? `Reporte ${selected.code}` : "Reporte"}
        description={selected ? reportSubtitle(selected) : undefined}
        size="lg"
        overlay={
          resolving ? (
            <LoadingOverlay
              scope="container"
              size={84}
              title="Registrando la decisión"
              detail="Se actualizará el reporte y el caso pasará al reentrenamiento."
            />
          ) : null
        }
      >
        {selected && (
          <ReportRecord
            report={selected}
            resolving={resolving}
            onResolve={resolveReport}
            loopFailed={loopFailed}
          />
        )}
      </Dialog>
    </div>
  );
}
