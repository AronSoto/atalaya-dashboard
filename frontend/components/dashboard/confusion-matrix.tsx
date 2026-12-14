import type { ConfusionMatrix as ConfusionMatrixData } from "@/lib/api";
import { cn, formatInt, formatNum } from "@/lib/utils";

function pct(part: number, whole: number): string {
  return whole > 0 ? `${formatNum((part / whole) * 100, 1)} %` : "—";
}

function Quadrant({
  name,
  value,
  share,
  correct,
}: {
  name: string;
  value: number;
  /** Porcentaje sobre su propia fila, no sobre el total: es el que responde algo. */
  share: string;
  correct: boolean;
}) {
  return (
    <div className={cn("px-3.5 py-3", correct ? "bg-ok-bg" : "bg-bad-bg")}>
      <div className="text-ink-3 text-2xs tracking-[0.05em] uppercase">{name}</div>
      <div
        className={cn(
          "mt-1 font-mono text-xl font-semibold tracking-tight tabular-nums",
          correct ? "text-ok" : "text-bad",
        )}
      >
        {formatInt(value)}
      </div>
      <div className="text-ink-2 text-2xs mt-1">{share}</div>
    </div>
  );
}

function Derived({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-surface px-3 py-2.5">
      <div className="text-ink-3 text-2xs tracking-[0.05em] uppercase">{label}</div>
      <div className="text-ink mt-0.5 font-mono text-base font-semibold tabular-nums">{value}</div>
    </div>
  );
}

/**
 * Matriz 2×2 con los porcentajes normalizados POR FILA.
 *
 * La versión anterior los sacaba sobre el total —«falsos positivos 14,94 %»—, que
 * no responde a ninguna pregunta útil. La cifra que importa es qué fracción de los
 * usuarios legítimos recibe fricción (16,4 %) y qué fracción de las IP atacantes se escapa.
 */
export function ConfusionMatrix({ cm }: { cm: ConfusionMatrixData }) {
  const legit = cm.tn + cm.fp;
  const fraud = cm.fn + cm.tp;
  const total = legit + fraud;

  return (
    <div>
      <div className="border-line divide-line grid grid-cols-[auto_1fr_1fr] divide-x divide-y overflow-hidden rounded-md border">
        <div className="bg-surface" />
        <div className="bg-surface text-ink-3 text-2xs px-3.5 py-2 tracking-[0.05em] uppercase">
          Predicho legítimo
        </div>
        <div className="bg-surface text-ink-3 text-2xs px-3.5 py-2 tracking-[0.05em] uppercase">
          Predicho atacante
        </div>

        <div className="bg-surface flex flex-col justify-center px-3.5 py-3">
          <span className="text-ink text-xs font-semibold">Legítimo</span>
          <span className="text-ink-3 text-2xs font-mono tabular-nums">{formatInt(legit)}</span>
        </div>
        <Quadrant
          name="Verdaderos negativos"
          value={cm.tn}
          share={`${pct(cm.tn, legit)} de los legítimos`}
          correct
        />
        <Quadrant
          name="Falsos positivos"
          value={cm.fp}
          share={`${pct(cm.fp, legit)} de los legítimos`}
          correct={false}
        />

        <div className="bg-surface flex flex-col justify-center px-3.5 py-3">
          <span className="text-ink text-xs font-semibold">IP atacante</span>
          <span className="text-ink-3 text-2xs font-mono tabular-nums">{formatInt(fraud)}</span>
        </div>
        <Quadrant
          name="Falsos negativos"
          value={cm.fn}
          share={`${pct(cm.fn, fraud)} de las IP atacantes`}
          correct={false}
        />
        <Quadrant
          name="Verdaderos positivos"
          value={cm.tp}
          share={`${pct(cm.tp, fraud)} de las IP atacantes`}
          correct
        />
      </div>

      <div className="border-line divide-line mt-3 grid grid-cols-2 divide-x divide-y overflow-hidden rounded-md border sm:grid-cols-4 sm:divide-y-0">
        <Derived label="Recall" value={pct(cm.tp, fraud)} />
        <Derived label="Precisión" value={pct(cm.tp, cm.tp + cm.fp)} />
        <Derived label="FPR" value={pct(cm.fp, legit)} />
        <Derived label="Umbral" value={formatNum(cm.threshold, 2)} />
      </div>

      <p className="text-ink-3 mt-2.5 text-xs">
        {formatInt(total)} eventos de test, de los que {formatInt(fraud)} venían de IP atacantes (la
        etiqueta del benchmark, no ATO confirmado). Los falsos negativos son ataques que pasaron
        desapercibidos; los falsos positivos, la fricción sobre usuarios legítimos.
      </p>
    </div>
  );
}
