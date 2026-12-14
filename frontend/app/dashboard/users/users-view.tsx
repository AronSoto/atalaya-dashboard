"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { MagnifyingGlass } from "@phosphor-icons/react";
import { PageHeader } from "@/components/dashboard/page-header";
import { UserCaseDialog, type ResolvedCase } from "@/components/dashboard/user-case-dialog";
import { Alert } from "@/components/ui/alert";
import { Toast } from "@/components/ui/toast";
import { Badge } from "@/components/ui/badge";
import { Panel } from "@/components/ui/card";
import { MaskedId } from "@/components/ui/masked-id";
import { EmptyState } from "@/components/ui/empty-state";
import { Flag, countryName } from "@/components/ui/flag";
import { Input } from "@/components/ui/input";
import { TableSkeleton } from "@/components/ui/skeleton";
import { Tabs } from "@/components/ui/tabs";
import { StatusBadge } from "@/components/ui/status-badge";
import { RowButton, Table, Td, Th } from "@/components/ui/table";
import {
  decisionFromScore,
  getUsers,
  updateReport,
  type DecisionThresholds,
  type RiskBand,
  type UserProfile,
  type UsersList,
} from "@/lib/api";
import { DECISION_LABEL, DECISION_TEXT } from "@/lib/decisions";
import { ACTION_LABEL } from "@/lib/reports-labels";
import { useThresholds } from "@/lib/use-thresholds";
import { cn, formatInt, formatRisk, maskId } from "@/lib/utils";

const FILTERS: { value: RiskBand; label: string }[] = [
  { value: "all", label: "Todas" },
  { value: "allow", label: DECISION_LABEL.allow },
  { value: "step_up", label: DECISION_LABEL.step_up },
  { value: "block", label: DECISION_LABEL.block },
];

/** Cliente por la interacción; la primera página llega servida en `initial`. */
export function UsersView({
  initial,
  initialThresholds,
  pageSize,
}: {
  initial: UsersList;
  initialThresholds: DecisionThresholds;
  /** Por prop, no por import: una const de un módulo "use client" llega como referencia. */
  pageSize: number;
}) {
  const thresholds = useThresholds(initialThresholds);
  const [input, setInput] = useState("");
  const [query, setQuery] = useState("");
  const [risk, setRisk] = useState<RiskBand>("all");

  const [items, setItems] = useState<UserProfile[]>(initial.users);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(1 < initial.totalPages);
  const [total, setTotal] = useState(initial.count);
  const [loading, setLoading] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [selected, setSelected] = useState<UserProfile | null>(null);
  const [resolved, setResolved] = useState<ResolvedCase | null>(null);
  // La API oculta las cuentas con caso resuelto: tras resolver hay que recargar
  // o la fila se queda visible aunque el triage ya la haya sacado.
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    const t = setTimeout(() => setQuery(input.trim()), 300);
    return () => clearTimeout(t);
  }, [input]);

  // La primera pasada ya viene servida.
  const seeded = useRef(true);
  useEffect(() => {
    if (seeded.current) {
      seeded.current = false;
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    getUsers({ q: query, risk, page: 1, pageSize })
      .then((d) => {
        if (cancelled) return;
        setItems(d.users);
        setTotal(d.count);
        setPage(1);
        setHasMore(1 < d.totalPages);
      })
      .catch((e) => !cancelled && setError(e instanceof Error ? e.message : "Error"))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [query, risk, reloadKey, pageSize]);

  const loadMore = useCallback(() => {
    if (loading || loadingMore || !hasMore) return;
    const next = page + 1;
    setLoadingMore(true);
    getUsers({ q: query, risk, page: next, pageSize })
      .then((d) => {
        setItems((prev) => [...prev, ...d.users]);
        setPage(next);
        setHasMore(next < d.totalPages);
      })
      .catch(() => setHasMore(false))
      .finally(() => setLoadingMore(false));
  }, [loading, loadingMore, hasMore, page, query, risk, pageSize]);

  const sentinelRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = sentinelRef.current;
    if (!el) return;
    const obs = new IntersectionObserver((e) => e[0].isIntersecting && loadMore(), {
      rootMargin: "300px",
    });
    obs.observe(el);
    return () => obs.disconnect();
  }, [loadMore]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Usuarios"
        summary={`${formatInt(total)} cuentas puntuadas por el modelo. Las que ya tienen un caso resuelto no aparecen en la lista.`}
      />

      {error && (
        <Alert title={`No se pudo consultar la base: ${error}`} hint="docker compose up -d db" />
      )}

      <Tabs
        items={FILTERS}
        value={risk}
        onChange={setRisk}
        label="Filtrar por banda de riesgo"
        action={
          <div className="w-56 sm:w-72">
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Buscar cuenta…"
              aria-label="Buscar cuenta por identificador"
              icon={<MagnifyingGlass size={15} />}
              className="h-8 text-xs"
            />
          </div>
        }
      />

      <Panel className="overflow-hidden">
        {loading ? (
          <TableSkeleton weights={[22, 21, 13, 11, 17, 17]} rows={8} />
        ) : items.length === 0 ? (
          <EmptyState
            title="Ninguna cuenta coincide"
            hint={query ? `No hay resultados para «${query}».` : "Prueba con otra banda de riesgo."}
          />
        ) : (
          <Table minWidth={720}>
            <thead>
              <tr>
                <Th>Cuenta</Th>
                <Th>País habitual</Th>
                <Th align="right">Accesos</Th>
                <Th align="right">Países</Th>
                <Th align="right">Riesgo máx.</Th>
                <Th>Decisión</Th>
              </tr>
            </thead>
            <tbody>
              {items.map((u) => {
                const decision = decisionFromScore(u.risk_max, thresholds);
                const home = u.home_country ?? u.countries[0];
                return (
                  <RowButton
                    key={u.user_id}
                    label={`Ver la ficha de la cuenta ${maskId(u.user_id)}`}
                    onActivate={() => setSelected(u)}
                  >
                    <Td>
                      <span className="flex items-center gap-2">
                        <MaskedId id={u.user_id} className="text-ink text-xs" />
                        {u.is_ato && <Badge tone="bad">ATO confirmado</Badge>}
                      </span>
                    </Td>
                    <Td>
                      {home ? (
                        <span className="flex items-center gap-2">
                          <Flag iso={home} className="h-3 w-4.5 shrink-0 rounded-xs" />
                          <span className="text-xs">{countryName(home)}</span>
                        </span>
                      ) : (
                        "—"
                      )}
                    </Td>
                    <Td className="text-right font-mono text-xs">{formatInt(u.n_logins)}</Td>
                    <Td className="text-right font-mono text-xs">{u.n_countries}</Td>
                    <Td
                      className={cn("text-right font-mono font-semibold", DECISION_TEXT[decision])}
                    >
                      {formatRisk(u.risk_max)}
                    </Td>
                    <Td>
                      <StatusBadge decision={decision} />
                    </Td>
                  </RowButton>
                );
              })}
            </tbody>
          </Table>
        )}

        {!loading && items.length > 0 && (
          <div
            ref={sentinelRef}
            className="border-line text-ink-3 border-t py-3 text-center text-xs"
          >
            {loadingMore
              ? "Cargando…"
              : hasMore
                ? "Desliza para ver más"
                : `${formatInt(items.length)} de ${formatInt(total)}`}
          </div>
        )}
      </Panel>

      <UserCaseDialog
        user={selected}
        open={selected !== null}
        onClose={() => setSelected(null)}
        onResolved={(info) => {
          setResolved(info);
          setReloadKey((k) => k + 1);
        }}
      />

      <Toast
        open={resolved !== null}
        title={resolved ? `Resuelto · ${ACTION_LABEL[resolved.action]}` : ""}
        detail={
          resolved && (
            <>
              {resolved.reportCode && <>Reporte {resolved.reportCode} · </>}
              {resolved.feedbackOk === false
                ? "no se pudo enviar al loop adaptativo"
                : "la cuenta sale de la lista"}
            </>
          )
        }
        actionLabel="Deshacer"
        onAction={() => {
          const id = resolved?.reportId;
          setResolved(null);
          if (id == null) return;
          updateReport(id, { status: "investigating" })
            .then(() => setReloadKey((k) => k + 1))
            .catch(() => {});
        }}
        onClose={() => setResolved(null)}
      />
    </div>
  );
}
