import "./globals.css";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata = {
  title: "ARCA",
  description: "Artifact & Report Creation Atelier"
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <div className="min-h-screen">
          <header className="border-b border-neutral-200 bg-white">
            <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
              <div className="flex items-center gap-3">
                <div className="h-6 w-6 rounded-full bg-mcRed/90" />
                <div className="h-6 w-6 -ml-2 rounded-full bg-mcOrange/90" />
                <span className="font-semibold">ARCA</span>
              </div>
              <nav className="flex items-center gap-6 text-sm">
                <Link href="/">Home</Link>
                <Link href="/dashboards">Dashboards</Link>
                <Link href="/slides">Slides</Link>
              </nav>
            </div>
          </header>
          <main className="mx-auto max-w-7xl px-6 py-8">{children}</main>
        </div>
      </body>
    </html>
  );
}
