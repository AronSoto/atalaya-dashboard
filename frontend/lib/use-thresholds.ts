"use client";

import { useEffect, useState } from "react";
import {
  getHealthShared,
  getRiskIndex,
  getThresholds,
  type DecisionThresholds,
  type RiskIndex,
} from "@/lib/api";

/** Qué contiene cada banda; null mientras llega o si el backend no lo sirve. */
export function useRiskIndex(): RiskIndex | null {
  const [index, setIndex] = useState<RiskIndex | null>(null);
  useEffect(() => {
    let alive = true;
    getRiskIndex()
      .then((r) => alive && setIndex(r))
      .catch(() => null);
    return () => {
      alive = false;
    };
  }, []);
  return index;
}

/** Umbrales vigentes de `/health`. `initial`: los ya resueltos en el render de servidor. */
export function useThresholds(initial?: DecisionThresholds): DecisionThresholds {
  const [thresholds, setThresholds] = useState<DecisionThresholds>(
    () => initial ?? getThresholds(),
  );

  useEffect(() => {
    let alive = true;
    getHealthShared()
      .then((h) => {
        if (alive && h.thresholds) setThresholds(h.thresholds);
      })
      .catch(() => null);
    return () => {
      alive = false;
    };
  }, []);

  return thresholds;
}
