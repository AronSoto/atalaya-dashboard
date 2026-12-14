"use client";

import { Dialog } from "@/components/ui/dialog";

const ROWS: [string, string][] = [
  [
    "Qué hace",
    "Puntúa cada inicio de sesión, decide permitir / verificar / bloquear y explica la decisión con SHAP.",
  ],
  [
    "Modelos",
    "XGBoost, LSTM y Autoencoder, comparados por AUPRC porque los ataques son minoría (≈ 10 % de los accesos).",
  ],
  [
    "Adaptación",
    "Detecta concept drift con ADWIN y reentrena cuando cambian las tácticas del atacante.",
  ],
  [
    "Datos",
    "Dataset RBA (Wiefling et al.): 33 M de accesos sintetizados a partir de un servicio real, con cuentas seudonimizadas.",
  ],
];

export function AboutDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Acerca del sistema"
      description="Atalaya · detección adaptativa de apropiación de cuenta"
    >
      <dl className="space-y-3.5">
        {ROWS.map(([k, v]) => (
          <div key={k}>
            <dt className="microlabel">{k}</dt>
            <dd className="text-ink mt-1 text-sm">{v}</dd>
          </div>
        ))}
      </dl>
      <p className="border-line text-ink-3 mt-5 border-t pt-4 text-xs">
        Tesis 2026 · José Aron Soto Picón
      </p>
    </Dialog>
  );
}
