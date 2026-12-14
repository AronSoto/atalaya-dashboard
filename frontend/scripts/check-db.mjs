// Preflight: avisa (sin bloquear) si Postgres no responde antes de `pnpm dev`.
import net from "node:net";
import { readFileSync } from "node:fs";

function databaseUrl() {
  if (process.env.DATABASE_URL) return process.env.DATABASE_URL;
  try {
    const env = readFileSync(new URL("../.env", import.meta.url), "utf8");
    const match = env.match(/^DATABASE_URL\s*=\s*"?([^"\r\n]+)"?/m);
    return match ? match[1] : null;
  } catch {
    return null;
  }
}

const url = databaseUrl();
if (!url) {
  console.warn(
    "⚠ check-db: sin DATABASE_URL (¿falta frontend/.env?) — Usuarios/Reportes fallarán.",
  );
  process.exit(0);
}

const { hostname, port } = new URL(url);
const socket = net.createConnection({ host: hostname, port: Number(port || 5432), timeout: 1500 });

const fail = () => {
  console.warn(
    `\n⚠ Postgres no responde en ${hostname}:${port || 5432}.\n` +
      "  Las páginas de Usuarios y Reportes se colgarán esperando timeouts de Prisma.\n" +
      "  Arranca Docker Desktop y corre:  docker compose up -d db\n",
  );
  socket.destroy();
  process.exit(0);
};

socket.once("connect", () => {
  socket.end();
  process.exit(0);
});
socket.once("timeout", fail);
socket.once("error", fail);
