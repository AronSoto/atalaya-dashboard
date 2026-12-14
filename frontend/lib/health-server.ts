/** Umbrales leídos en servidor. `/health` es el único endpoint público de FastAPI. */
import { FALLBACK_THRESHOLDS, type DecisionThresholds, type HealthResponse } from "@/lib/api";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const REVALIDATE_S = 10;

export async function serverThresholds(): Promise<DecisionThresholds> {
  try {
    const res = await fetch(`${API_URL}/health`, { next: { revalidate: REVALIDATE_S } });
    if (!res.ok) return FALLBACK_THRESHOLDS;
    const health = (await res.json()) as HealthResponse;
    return health.thresholds ?? FALLBACK_THRESHOLDS;
  } catch {
    return FALLBACK_THRESHOLDS;
  }
}
