"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Iridescence } from "@/components/ui/iridescence";
import { preloadCubes } from "@/components/ui/loader-cubes";
import { LoadingOverlay } from "@/components/ui/loading-overlay";
import { Logo, LogoMark } from "@/components/ui/logo";
import { login } from "@/lib/api";
import { openSession, saveToken, saveUser } from "@/lib/auth";
import { formatInt } from "@/lib/utils";

/** Cifras del panel */
const FACTS: { k: string; v: string; d: string }[] = [
  {
    k: "Accesos puntuados",
    v: formatInt(209959),
    d: "del dataset RBA, por el modelo servido",
  },
  {
    k: "AUPRC · XGBoost",
    v: "0,485",
    d: "mejor de los tres baselines del benchmark",
  },
  {
    k: "Latencia P95",
    v: "13 ms",
    d: "objetivo < 100 ms (D5)",
  },
];

/** `auth` es la llamada al backend; `nav` es la carga del dashboard, la larga. */
type Phase = "auth" | "nav";

const PHASE_COPY: Record<Phase, { title: string; detail: string }> = {
  auth: {
    title: "Verificando credenciales",
    detail: "Comprobando el usuario contra el servicio de autenticación.",
  },
  nav: {
    title: "Abriendo la consola",
    detail: "Preparando el resumen de detección.",
  },
};

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("analyst");
  const [password, setPassword] = useState("");
  const [phase, setPhase] = useState<Phase | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [expired, setExpired] = useState(false);

  // `lib/api` redirige aquí con ?expired=1 cuando el backend devuelve 401.
  useEffect(() => {
    setExpired(new URLSearchParams(window.location.search).has("expired"));
    preloadCubes();
  }, []);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!username.trim() || !password) {
      setError("Escribe el usuario y la contraseña.");
      return;
    }
    setPhase("auth");
    setError(null);
    try {
      const token = await login(username, password);
      await openSession(token);
      saveToken(token);
      saveUser(username);
      // Aquí empieza la espera larga: `push` vuelve enseguida, pero el dashboard
      // todavía se resuelve en el servidor. El estado no se limpia a propósito
      // —lo desmonta la navegación—. Apagarlo en un `finally` devolvía el botón
      // a «Entrar» con la ruta a medio cargar, y ese hueco mudo era lo que
      // parecía que el login se quedaba pegado.
      setPhase("nav");
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo iniciar sesión");
      setPhase(null);
    }
  }

  const loading = phase !== null;

  return (
    <div className="bg-canvas grid min-h-dvh grid-cols-1 lg:grid-cols-2">
      {phase && <LoadingOverlay {...PHASE_COPY[phase]} />}

      {/* Panel animado. En móvil se reduce a una franja: el formulario manda. */}
      <div className="relative h-40 overflow-hidden lg:h-auto">
        <Iridescence className="absolute inset-0" />

        <div className="relative flex h-full flex-col justify-between p-6 text-white lg:p-9">
          <span className="flex items-center gap-2.5 text-base font-semibold tracking-[-0.02em] drop-shadow-[0_1px_10px_rgba(0,0,0,0.4)]">
            <LogoMark className="text-white" size={26} />
            Atalaya
          </span>

          <div className="hidden lg:block">
            <p className="max-w-[19ch] text-xl font-semibold tracking-[-0.02em] drop-shadow-[0_1px_14px_rgba(0,0,0,0.4)]">
              Tesis 2026
            </p>
            <p className="mt-2 max-w-[34ch] text-sm text-white/85 drop-shadow-[0_1px_10px_rgba(0,0,0,0.4)]">
              Detección adaptativa de apropiación de cuenta para cualquier plataforma con inicio de
              sesión.
            </p>
          </div>

          <ul className="hidden gap-2.5 lg:flex lg:flex-col">
            {FACTS.map((f) => (
              <li
                key={f.k}
                className="w-full max-w-72 rounded-lg border border-white/55 bg-white/85 px-3.5 py-2.5 shadow-[0_6px_20px_-8px_rgba(0,0,0,0.35)] backdrop-blur-md"
              >
                <div className="text-ink-3 text-2xs tracking-[0.1em] uppercase">{f.k}</div>
                <div className="text-ink mt-0.5 font-mono text-lg font-semibold tracking-tight tabular-nums">
                  {f.v}
                </div>
                <div className="text-ink-2 text-2xs mt-0.5">{f.d}</div>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Formulario: es el contenido principal (landmark para lectores de pantalla) */}
      <main className="flex items-center justify-center px-6 py-10 lg:py-16">
        <div className="reveal w-full max-w-[21rem]">
          <Logo className="mb-8 lg:hidden" />

          <div className="hidden lg:mb-9 lg:block">
            <LogoMark className="text-ink" size={30} />
          </div>

          <h1 className="text-ink text-2xl font-bold tracking-[-0.035em]">
            Acceso del administrador
          </h1>
          <p className="text-ink-2 mt-2 text-sm">
            Consola de detección de fraude por apropiación de cuenta.
          </p>

          {expired && (
            <Alert
              tone="warn"
              className="mt-6"
              title="Tu sesión caducó. Vuelve a entrar para continuar."
            />
          )}

          <form onSubmit={onSubmit} className="mt-8 space-y-5">
            <div className="flex flex-col gap-2">
              <label htmlFor="username" className="text-ink text-xs font-semibold">
                Usuario
              </label>
              <Input
                id="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username"
                invalid={!!error}
                aria-describedby={error ? "login-error" : undefined}
              />
            </div>

            <div className="flex flex-col gap-2">
              <label htmlFor="password" className="text-ink text-xs font-semibold">
                Contraseña
              </label>
              <Input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                invalid={!!error}
                aria-describedby={error ? "login-error" : undefined}
              />
            </div>

            {/* El error ahora señala también los campos con `aria-invalid`: antes
                vivía suelto y no se sabía cuál de los dos revisar. */}
            {error && <Alert id="login-error" title={error} />}

            <Button type="submit" variant="primary" loading={loading} className="h-11 w-full">
              {loading ? "Verificando…" : "Entrar"}
            </Button>
          </form>

          <div className="border-line mt-8 flex items-center gap-2.5 border-t pt-5">
            <span className="microlabel shrink-0">Demo</span>
            <code className="bg-surface-2 border-line-2 text-ink rounded-sm border px-1.5 py-0.5 font-mono text-xs">
              analyst
            </code>
            <span className="text-ink-3 text-xs">/</span>
            <code className="bg-surface-2 border-line-2 text-ink rounded-sm border px-1.5 py-0.5 font-mono text-xs">
              atalaya-demo
            </code>
          </div>
        </div>
      </main>
    </div>
  );
}
