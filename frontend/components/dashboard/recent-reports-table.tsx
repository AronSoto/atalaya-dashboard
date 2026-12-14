"use client";

import { useState } from "react";
import { ReportRecord, reportSubtitle } from "@/components/dashboard/report-record";
import { Dialog } from "@/components/ui/dialog";
import { Flag, countryName } from "@/components/ui/flag";
import { LocalTime } from "@/components/ui/local-time";
import { StatusBadge } from "@/components/ui/status-badge";
import { RowButton, Table, Td, Th } from "@/components/ui/table";
import { MaskedId } from "@/components/ui/masked-id";
import type { ReportDTO } from "@/lib/api";
import { DECISION_TEXT } from "@/lib/decisions";
import { ACTION_LABEL } from "@/lib/reports-labels";
import { cn, formatRisk } from "@/lib/utils";

/** Tabla interactiva del panel: la fila abre el acta del reporte, en solo lectura. */
export function RecentReportsTable({ rows }: { rows: ReportDTO[] }) {
  const [selected, setSelected] = useState<ReportDTO | null>(null);

  return (
    <>
      <Table minWidth={560}>
        <thead>
          <tr>
            <Th>Reporte</Th>
            <Th>Cuenta</Th>
            <Th align="right">Riesgo</Th>
            <Th>Decisión</Th>
            <Th>Acción</Th>
            <Th align="right">Resuelto</Th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <RowButton
              key={r.id}
              label={`Abrir el reporte ${r.code}`}
              onActivate={() => setSelected(r)}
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
              <Td className={cn("text-right font-mono font-semibold", DECISION_TEXT[r.decision])}>
                {formatRisk(r.riskScore, 1)}
              </Td>
              <Td>
                <StatusBadge decision={r.decision} />
              </Td>
              <Td className="text-xs">{r.action ? ACTION_LABEL[r.action] : "—"}</Td>
              <Td className="text-ink-3 text-right font-mono text-xs">
                <LocalTime iso={r.resolvedAt ?? r.updatedAt} />
              </Td>
            </RowButton>
          ))}
        </tbody>
      </Table>

      <Dialog
        open={selected != null}
        onClose={() => setSelected(null)}
        title={selected ? `Reporte ${selected.code}` : "Reporte"}
        description={selected ? reportSubtitle(selected) : undefined}
        size="lg"
      >
        {/* Sin `onResolve`: aquí solo hay casos ya cerrados. */}
        {selected && <ReportRecord report={selected} />}
      </Dialog>
    </>
  );
}
