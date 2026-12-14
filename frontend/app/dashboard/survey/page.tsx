"use client";

import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { PageHeader } from "@/components/dashboard/page-header";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Panel } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";
import { SectionHeaderSkeleton } from "@/components/ui/skeleton";
import { Stat, StatSkeleton } from "@/components/ui/stat";
import { Table, Td, Th } from "@/components/ui/table";
import {
  DIMENSIONS,
  LIKERT,
  N_ITEMS,
  OPEN_QUESTIONS,
  QUESTIONS,
  type DimensionKey,
  type SurveyOverview,
  type SurveyStats,
} from "@/lib/survey";
import { cn, formatNum } from "@/lib/utils";

type Answers = Record<number, number>;

function Scale({
  labelledBy,
  value,
  onChange,
}: {
  labelledBy: string;
  value: number | undefined;
  onChange: (v: number) => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const selected = LIKERT.findIndex((o) => o.value === value);

  // Un radiogroup se recorre con flechas, no con Tab (SC 2.1.1).
  function onKeyDown(e: KeyboardEvent<HTMLDivElement>) {
    const step =
      e.key === "ArrowRight" || e.key === "ArrowDown"
        ? 1
        : e.key === "ArrowLeft" || e.key === "ArrowUp"
          ? -1
          : 0;
    if (step === 0) return;
    e.preventDefault();
    const next = selected < 0 ? 0 : (selected + step + LIKERT.length) % LIKERT.length;
    onChange(LIKERT[next].value);
    ref.current?.querySelectorAll("button")[next]?.focus();
  }

  return (
    <div
      ref={ref}
      role="radiogroup"
      aria-labelledby={labelledBy}
      onKeyDown={onKeyDown}
      className="flex flex-wrap gap-1.5"
    >
      {LIKERT.map((opt, i) => {
        const active = value === opt.value;
        return (
          <button
            key={opt.value}
            type="button"
            role="radio"
            aria-checked={active}
            aria-label={`${opt.value} · ${opt.label}`}
            title={opt.label}
            tabIndex={selected < 0 ? (i === 0 ? 0 : -1) : active ? 0 : -1}
            onClick={() => onChange(opt.value)}
            className={cn(
              "h-9 w-9 rounded-md border font-mono text-xs tabular-nums transition-colors",
              active
                ? "border-accent bg-accent text-accent-ink font-semibold"
                : "border-line-strong text-ink-2 hover:border-ink hover:bg-surface-2 hover:text-ink",
            )}
          >
            {opt.value}
          </button>
        );
      })}
    </div>
  );
}

function Results({ stats }: { stats: SurveyStats }) {
  const dims = stats.porDimension;
  const alfa = stats.alfaCronbach;

  return (
    <div className="space-y-5 p-4">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <Stat
          nested
          label="ISA"
          value={formatNum(stats.isa, 1)}
          unit="%"
          tone="accent"
          tip="Índice de satisfacción: ISA = (Σxi / (n × 5)) × 100, con n = nº de ítems × nº de encuestados."
        />
        <Stat
          nested
          label="Alfa de Cronbach · 19 ítems"
          value={formatNum(alfa, 3)}
          tone={alfa != null && alfa >= 0.7 ? "ok" : undefined}
          hint={alfa == null ? "requiere 2 respuestas" : "global; por dimensión en la tabla"}
          tip="Confiabilidad del instrumento completo: α = K/(K−1) · (1 − ΣSi²/ST²) con K = 19. Se espera α ≥ 0,70; cada dimensión tiene el suyo en la tabla."
        />
        <Stat nested label="Respuestas" value={stats.n} />
      </div>

      {dims && (
        <>
          <Table minWidth={620}>
            <thead>
              <tr>
                <Th>Dimensión</Th>
                <Th>Ítems</Th>
                <Th align="right">Media</Th>
                <Th align="right">Desv.</Th>
                <Th align="right">ISA</Th>
                {/* «α» en mayúsculas sería «Α», que se lee como una A */}
                <Th align="right">Alfa</Th>
              </tr>
            </thead>
            <tbody>
              {DIMENSIONS.map((d) => {
                const dim = dims[d.key as DimensionKey];
                const low = dim.alfa != null && dim.alfa < 0.7;
                return (
                  <tr key={d.key}>
                    <Td className="text-ink whitespace-normal">
                      <span className="text-ink-3 text-2xs mr-1.5 font-mono">
                        {d.key.toUpperCase()}
                      </span>
                      {d.name}
                    </Td>
                    <Td className="font-mono text-xs">
                      {d.items[0]}–{d.items[d.items.length - 1]}
                    </Td>
                    <Td className="text-ink text-right font-mono tabular-nums">
                      {formatNum(dim.media, 2)}
                    </Td>
                    <Td className="text-right font-mono tabular-nums">{formatNum(dim.sd, 2)}</Td>
                    <Td className="text-right font-mono tabular-nums">{formatNum(dim.isa, 1)} %</Td>
                    <Td
                      className={`text-right font-mono tabular-nums ${low ? "text-warn" : "text-ink"}`}
                    >
                      {formatNum(dim.alfa, 3)}
                    </Td>
                  </tr>
                );
              })}
            </tbody>
          </Table>
          <p className="text-ink-3 text-xs">
            ISA y α de cada dimensión se calculan solo con sus ítems. Se espera α ≥ 0,70; en tono de
            aviso, las que quedan por debajo. Con {stats.n} respuestas el α de cada dimensión es
            inestable: su intervalo de confianza está en el análisis fechado.
          </p>
        </>
      )}
    </div>
  );
}

export default function SurveyPage() {
  const [answers, setAnswers] = useState<Answers>({});
  const [open, setOpen] = useState<string[]>(["", "", ""]);
  const [respondent, setRespondent] = useState("");
  const [stats, setStats] = useState<SurveyOverview | null>(null);
  // Distingue «aún no ha llegado» de «no hay respuestas»: sin esto el panel de
  // resultados aparecía de golpe al final de la página, sin haber ocupado sitio.
  const [statsLoading, setStatsLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState<{ tone: "ok" | "bad"; text: string } | null>(null);

  const loadStats = () => {
    setStatsLoading(true);
    fetch("/api/survey")
      .then((r) => (r.ok ? r.json() : null))
      .then(setStats)
      .catch(() => setStats(null))
      .finally(() => setStatsLoading(false));
  };

  useEffect(loadStats, []);

  const answered = Object.keys(answers).length;
  const missing = useMemo(
    () => QUESTIONS.map((_, i) => i + 1).filter((n) => answers[n] === undefined),
    [answers],
  );
  const complete = answered === N_ITEMS && respondent.trim().length > 0;

  const pending: string[] = [];
  if (missing.length > 0) {
    pending.push(
      missing.length <= 6
        ? `faltan los ítems ${missing.join(", ")}`
        : `faltan ${missing.length} ítems`,
    );
  }
  if (!respondent.trim()) pending.push("falta el identificador");

  async function submit() {
    setSending(true);
    setMessage(null);
    try {
      const payload: Record<string, unknown> = { respondent: respondent.trim() };
      for (let i = 1; i <= N_ITEMS; i += 1) payload[`q${i}`] = answers[i];
      open.forEach((text, i) => {
        payload[`open${i + 1}`] = text;
      });

      const res = await fetch("/api/survey", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail ?? `HTTP ${res.status}`);
      }
      setAnswers({});
      setOpen(["", "", ""]);
      setRespondent("");
      setMessage({ tone: "ok", text: "Respuesta registrada. Gracias por su participación." });
      loadStats();
    } catch (e) {
      setMessage({ tone: "bad", text: e instanceof Error ? e.message : "Error al enviar" });
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Cuestionario de satisfacción"
        summary="Instrumento del Anexo 2 aplicado al personal de una fintech; confidencial y de análisis agregado."
      />

      <Reveal>
        <Panel>
          <SectionHeader
            title="Ítems del instrumento"
            meta={`${answered}/${N_ITEMS} respondidos`}
          />

          <div className="border-line border-b px-4 py-4">
            <label className="text-ink-2 text-xs" htmlFor="respondent">
              Identificador correlativo
            </label>
            <Input
              id="respondent"
              value={respondent}
              onChange={(e) => setRespondent(e.target.value)}
              placeholder="p. ej. P-01"
              className="mt-1.5 block w-56 font-mono"
            />
          </div>

          {DIMENSIONS.map((dim) => (
            <section key={dim.key} className="border-line border-b last:border-b-0">
              <div className="bg-surface-2 border-line border-b px-4 py-3">
                <span className="microlabel">
                  Variable {dim.variable} · {dim.key.toUpperCase()}
                </span>
                <h2 className="text-ink mt-0.5 text-base font-semibold">{dim.name}</h2>
                <p className="text-ink-3 mt-0.5 text-xs">Indicador: {dim.indicator}</p>
              </div>
              <ol className="divide-line divide-y">
                {dim.items.map((item) => (
                  <li
                    key={item}
                    className="flex flex-col gap-2.5 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between sm:gap-6"
                  >
                    <span id={`item-${item}`} className="text-ink text-sm">
                      <span className="text-ink-3 mr-2 font-mono text-xs">{item}.</span>
                      {QUESTIONS[item - 1]}
                    </span>
                    <Scale
                      labelledBy={`item-${item}`}
                      value={answers[item]}
                      onChange={(v) => setAnswers((prev) => ({ ...prev, [item]: v }))}
                    />
                  </li>
                ))}
              </ol>
            </section>
          ))}
        </Panel>
      </Reveal>

      <Reveal>
        <Panel>
          <SectionHeader title="Preguntas abiertas" />
          <div className="space-y-4 p-4">
            {OPEN_QUESTIONS.map((q, i) => (
              <div key={q}>
                <label className="text-ink text-sm" htmlFor={`open${i + 1}`}>
                  {i + 1}. {q}
                </label>
                <textarea
                  id={`open${i + 1}`}
                  rows={3}
                  value={open[i]}
                  onChange={(e) =>
                    setOpen((prev) => prev.map((v, j) => (j === i ? e.target.value : v)))
                  }
                  className="bg-surface border-line-strong text-ink hover:border-ink focus:border-ink focus:ring-ink/15 mt-1.5 block w-full rounded-md border px-3 py-2 text-sm transition-[border-color,box-shadow] outline-none focus:ring-2"
                />
              </div>
            ))}
          </div>
        </Panel>
      </Reveal>

      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <Button variant="primary" disabled={!complete || sending} onClick={submit}>
          {sending ? "Enviando…" : "Enviar respuesta"}
        </Button>
        {pending.length > 0 && <span className="text-ink-3 text-xs">{pending.join(" · ")}</span>}
      </div>

      {message?.tone === "ok" && (
        <p role="status" className="bg-ok-bg text-ok rounded-md px-4 py-3 text-sm">
          {message.text}
        </p>
      )}
      {message?.tone === "bad" && (
        <Alert title="No se pudo enviar la respuesta." hint={message.text} />
      )}

      {statsLoading && (
        <Panel>
          <SectionHeaderSkeleton />
          <div className="grid grid-cols-2 gap-3 p-4 lg:grid-cols-4">
            {[0, 1, 2, 3].map((i) => (
              <StatSkeleton key={i} />
            ))}
          </div>
        </Panel>
      )}

      {!statsLoading && stats && (
        <Reveal>
          <Panel>
            <SectionHeader
              title="Resultados de la aplicación real"
              tip="ISA y alfa de Cronbach sobre las respuestas de evaluadores reales. Solo estas alimentan la dimensión D6 y la hipótesis HE4."
              action={
                stats.n > 0 ? (
                  <a href="/api/survey?format=csv" className={buttonClasses("secondary", "sm")}>
                    Exportar CSV
                  </a>
                ) : null
              }
            />
            {stats.n > 0 ? (
              <Results stats={stats} />
            ) : (
              <p className="text-ink-3 p-4 text-sm">
                Aún no hay respuestas reales: el ISA oficial queda sin medir.
              </p>
            )}
          </Panel>
        </Reveal>
      )}

      {/* Con respuestas reales el piloto ya cumplió su papel y solo confundiría. */}
      {!statsLoading && stats && stats.pilot.n > 0 && stats.n === 0 && (
        <Reveal>
          <Panel>
            <SectionHeader
              title="Piloto simulado"
              meta={<Badge tone="warn">Simulación</Badge>}
              action={
                <a
                  href="/api/survey?format=csv&source=simulated"
                  className={buttonClasses("secondary", "sm")}
                >
                  Exportar CSV
                </a>
              }
            />
            <p className="text-ink-2 border-line border-b px-4 py-3 text-xs">
              {stats.pilot.n} respuestas generadas con perfiles de evaluador para validar el
              instrumento y el análisis. No son respuestas de personas: no alimentan el ISA oficial
              ni contrastan HE4.
            </p>
            <Results stats={stats.pilot} />
          </Panel>
        </Reveal>
      )}
    </div>
  );
}
