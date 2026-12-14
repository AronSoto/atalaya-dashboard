import type { Decision } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { DECISION_LABEL, DECISION_TONE } from "@/lib/decisions";

/** Decisión del modelo. Etiqueta y tono salen de `lib/decisions`, nunca de la página. */
export function StatusBadge({ decision, className }: { decision: Decision; className?: string }) {
  return (
    <Badge tone={DECISION_TONE[decision]} dot className={className}>
      {DECISION_LABEL[decision]}
    </Badge>
  );
}
