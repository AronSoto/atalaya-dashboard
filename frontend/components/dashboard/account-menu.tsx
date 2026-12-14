"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { CaretUpDown } from "@phosphor-icons/react";
import { AboutDialog } from "@/components/dashboard/about-dialog";
import { UserAvatar } from "@/components/ui/user-avatar";
import { clearToken, clearUser, closeSession, getUser } from "@/lib/auth";
import { cn } from "@/lib/utils";

export function AccountMenu({
  placement = "top",
  compact = false,
}: {
  placement?: "top" | "bottom";
  /** Rail colapsado: solo el avatar, con el nombre en el nombre accesible. */
  compact?: boolean;
}) {
  const router = useRouter();
  const [user, setUser] = useState("analyst");
  const [open, setOpen] = useState(false);
  const [about, setAbout] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  useEffect(() => setUser(getUser() ?? "analyst"), []);

  useEffect(() => {
    if (!open) return;
    function onPointer(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setOpen(false);
        triggerRef.current?.focus();
      }
    }
    document.addEventListener("mousedown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  async function logout() {
    clearToken();
    clearUser();
    await closeSession();
    router.push("/login");
  }

  const item = cn(
    "w-full rounded-sm px-2.5 py-2 text-left text-sm",
    "text-ink-2 hover:bg-surface-2 hover:text-ink transition-colors",
  );

  return (
    <div ref={ref} className="relative">
      <button
        ref={triggerRef}
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-haspopup="menu"
        aria-label={compact ? `Cuenta de ${user}` : undefined}
        className={cn(
          "hover:bg-surface-2 flex items-center rounded-md transition-colors",
          compact
            ? "w-full justify-center border border-transparent p-1"
            : "border-line-strong hover:border-ink w-full gap-2.5 border px-2 py-1.5",
        )}
      >
        <span className="shrink-0 leading-none">
          <UserAvatar name={user} size={compact ? 30 : 28} />
        </span>
        {!compact && (
          <>
            <span className="min-w-0 text-left">
              <span className="text-ink block truncate text-xs font-medium">{user}</span>
              <span className="text-ink-3 text-2xs block">Administrador de fraude</span>
            </span>
            <CaretUpDown size={13} className="text-ink-3 ml-auto shrink-0" />
          </>
        )}
      </button>

      {open && (
        <div
          role="menu"
          className={cn(
            "bg-surface border-line absolute right-0 left-auto z-50 w-52 rounded-md border p-1",
            compact ? "lg:left-0" : "lg:left-0 lg:w-full lg:min-w-52",
            placement === "top" ? "bottom-full mb-2" : "top-full mt-2",
            "shadow-pop",
          )}
        >
          <button
            role="menuitem"
            className={item}
            onClick={() => {
              setAbout(true);
              setOpen(false);
            }}
          >
            Acerca del sistema
          </button>
          <div className="bg-line my-1 h-px" />
          <button role="menuitem" onClick={logout} className={item}>
            Cerrar sesión
          </button>
        </div>
      )}

      <AboutDialog open={about} onClose={() => setAbout(false)} />
    </div>
  );
}
