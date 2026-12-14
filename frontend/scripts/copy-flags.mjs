/* Flags */
import { cp, mkdir, readdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const from = path.join(root, "node_modules", "country-flag-icons", "3x2");
const to = path.join(root, "public", "flags");

try {
  await mkdir(to, { recursive: true });
  await cp(from, to, { recursive: true });
  const n = (await readdir(to)).length;
  console.log(`[flags] ${n} banderas en public/flags/`);
} catch (err) {
  console.error("[flags] no se pudieron copiar:", err.message);
  console.error("[flags] ¿corriste pnpm install?");
  process.exit(1);
}
