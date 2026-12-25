import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "NEXORA · Operação comercial",
  description: "Atendimento, catálogo e pedidos em um só lugar.",
  applicationName: "NEXORA",
};

export const viewport: Viewport = {
  themeColor: "#0b1118",
  colorScheme: "dark light",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
