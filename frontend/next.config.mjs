import path from "node:path";
import { fileURLToPath } from "node:url";

const dirname = path.dirname(fileURLToPath(import.meta.url));

/** @type {import('next').NextConfig} */
const nextConfig = {
  // standalone solo en Docker (symlinks pnpm fallan en Windows)
  output: process.env.BUILD_STANDALONE ? "standalone" : undefined,
  // raíz fija: evita warning de múltiples lockfiles
  outputFileTracingRoot: dirname,
  experimental: {
    // Phosphor no está en la lista por defecto de Next: sin esto, `next build`
    // resuelve el barril de ~1500 iconos para sacar los diez que se usan.
    optimizePackageImports: ["@phosphor-icons/react"],
  },
};

export default nextConfig;
