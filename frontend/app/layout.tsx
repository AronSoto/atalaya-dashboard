import type { Metadata } from "next";
import { JetBrains_Mono, Schibsted_Grotesk } from "next/font/google";
import { MotionProvider } from "@/components/motion-provider";
import "./globals.css";

const ui = Schibsted_Grotesk({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-ui",
});
const data = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-data",
});

export const metadata: Metadata = {
  title: "Atalaya · Detección de ATO",
  description:
    "Consola de detección adaptativa de fraude por apropiación de cuenta (account takeover) para plataformas con inicio de sesión.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="es" className={`${ui.variable} ${data.variable}`}>
      {/* suppressHydrationWarning: extensiones de navegador (ColorZilla, Grammarly, …) inyectan
          atributos en <body> antes de que React hidrate (p.ej. cz-shortcut-listen) — falso
          positivo conocido, no un mismatch real de contenido. */}
      <body className="font-sans" suppressHydrationWarning>
        <MotionProvider>{children}</MotionProvider>
      </body>
    </html>
  );
}
