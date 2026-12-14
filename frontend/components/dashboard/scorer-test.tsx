"use client";

import { useEffect, useState } from "react";
import { relevantSignals, signalLabel } from "@/components/dashboard/shap-explanation";
import { Alert } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";
import { StatusBadge } from "@/components/ui/status-badge";
import { explainEvent, type ExplainResponse, type LoginEvent } from "@/lib/api";
import { DECISION_LABEL, DECISION_TONE } from "@/lib/decisions";
import { useThresholds } from "@/lib/use-thresholds";
import { cn, formatNum, formatRisk } from "@/lib/utils";

type PresetKey = "legit" | "suspicious";

/** País y red salen del histórico: es lo que más pesa en el modelo (ver 2026-09-26-indice-de-riesgo.md). */
const PRESETS: {
  key: PresetKey;
  label: string;
  facts: string[];
  event: LoginEvent;
}[] = [
  {
    key: "legit",
    label: "Acceso habitual",
    facts: [
      "IP de Noruega, red AS29695",
      "País y dispositivo de siempre",
      "14 h UTC, 40 ms de RTT",
    ],
    event: {
      user_id: "demo",
      ip_country: "NO",
      ip_asn: "AS29695",
      account_home_country: "NO",
      is_new_device: false,
      mfa_used: true,
      login_hour: 14,
      rtt_ms: 40,
    },
  },
  {
    key: "suspicious",
    label: "Acceso sospechoso",
    facts: [
      "IP de EE. UU., red AS393398",
      "Cuenta noruega, dispositivo nuevo",
      "3 h UTC, 4 fallos previos",
    ],
    event: {
      user_id: "demo",
      ip_country: "US",
      ip_asn: "AS393398",
      account_home_country: "NO",
      is_new_device: true,
      failed_attempts_prior: 4,
      mfa_used: false,
      login_hour: 3,
    },
  },
];

const TONE_TEXT = { ok: "text-ok", warn: "text-warn", bad: "text-bad" } as const;
const TONE_BG = { ok: "bg-ok", warn: "bg-warn", bad: "bg-bad" } as const;

function Scenario({
  label,
  facts,
  result,
}: {
  label: string;
  facts: string[];
  result: ExplainResponse;
}) {
  const tone = DECISION_TONE[result.decision];
  return (
    <div className="min-w-0 p-4">
      <StatusBadge decision={result.decision} />
      <div
        className={cn(
          "mt-3 font-mono text-3xl font-semibold tracking-tight tabular-nums",
          TONE_TEXT[tone],
        )}
      >
        {formatRisk(result.risk_score, 1)}
        <span className="text-ink-3 ml-1 text-sm font-normal">/100</span>
      </div>
      <div className="text-ink-2 mt-1 text-xs font-medium">{label}</div>

      <ul className="divide-line mt-3 divide-y">
        {facts.map((f) => (
          <li key={f} className="text-ink-3 py-1.5 text-xs">
            {f}
          </li>
        ))}
      </ul>

      <p className="microlabel mt-3">Lo que más pesó</p>
      <ul className="mt-1 space-y-1">
        {relevantSignals(result.contributions, 2).map((c) => (
          <li
            key={c.feature}
            className={cn("text-xs", c.contribution > 0 ? "text-bad" : "text-ok")}
          >
            <span aria-hidden>{c.contribution > 0 ? "▲ " : "▼ "}</span>
            {signalLabel(c)}{" "}
            <span className="font-mono">
              {c.contribution > 0 ? "+" : "−"}
              {formatNum(Math.abs(c.contribution), 2)}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/* Los dos escenarios a la vez sobre la misma escala: el contraste es el mensaje. */
export function ScorerTest() {
  const thresholds = useThresholds();
  const [results, setResults] = useState<ExplainResponse[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all(PRESETS.map((p) => explainEvent(p.event)))
      .then((r) => !cancelled && setResults(r))
      .catch((e) => {
        if (cancelled) return;
        setError(e instanceof Error ? e.message : "Error desconocido");
        setResults(null);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (error) {
    return (
      <div className="p-4">
        <Alert
          title={`El scoring falló: ${error}`}
          hint={`¿Corre el backend en ${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}?`}
        />
      </div>
    );
  }

  if (!results) {
    return (
      <div className="grid flex-1 grid-cols-2 gap-4 p-4">
        {PRESETS.map((p) => (
          <div key={p.key} className="space-y-2.5">
            <Skeleton className="h-5 w-24 rounded-full" />
            <Skeleton className="h-8 w-20" />
            <Skeleton className="h-3 w-full" />
            <Skeleton className="h-3 w-4/5" />
          </div>
        ))}
      </div>
    );
  }

  const stepUp = thresholds.step_up * 100;
  const block = thresholds.block * 100;

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="divide-line grid flex-1 grid-cols-1 divide-y sm:grid-cols-2 sm:divide-x sm:divide-y-0">
        {PRESETS.map((p, i) => (
          <Scenario key={p.key} label={p.label} facts={p.facts} result={results[i]} />
        ))}
      </div>

      <div className="border-line border-t p-4">
        <div className="relative">
          <div className="flex h-2 overflow-hidden rounded-full">
            <span className="bg-ok-bg" style={{ width: `${stepUp}%` }} />
            <span className="bg-warn-bg" style={{ width: `${block - stepUp}%` }} />
            <span className="bg-bad-bg" style={{ width: `${100 - block}%` }} />
          </div>
          {results.map((r, i) => (
            <span
              key={PRESETS[i].key}
              aria-hidden
              className={cn(
                "absolute -top-1 h-4 w-0.5 rounded-full",
                TONE_BG[DECISION_TONE[r.decision]],
              )}
              style={{ left: `${Math.min(99.5, Math.max(0, r.risk_score * 100))}%` }}
            />
          ))}
        </div>
        <p className="text-ink-3 text-2xs mt-2">
          {DECISION_LABEL.allow} &lt; {formatRisk(thresholds.step_up)} · {DECISION_LABEL.step_up}{" "}
          {formatRisk(thresholds.step_up)}–{formatRisk(thresholds.block)} · {DECISION_LABEL.block} ≥{" "}
          {formatRisk(thresholds.block)}
        </p>
      </div>

      <div className="border-line text-ink-3 text-2xs truncate border-t px-4 py-2 font-mono">
        {results[0].model_version}
      </div>
    </div>
  );
}
