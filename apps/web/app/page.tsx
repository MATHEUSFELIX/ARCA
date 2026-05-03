import Link from "next/link";

export default function HomePage() {
  return (
    <div className="grid gap-6 md:grid-cols-2">
      <article className="rounded-xl border border-neutral-200 bg-white p-6">
        <h2 className="text-xl font-semibold">Live Dashboards</h2>
        <p className="mt-2 text-sm text-neutral-600">
          Gere dashboards HTML interativos com conectores e prompt em linguagem natural.
        </p>
        <Link
          href="/dashboards"
          className="mt-4 inline-flex rounded-md bg-mcRed px-4 py-2 text-sm font-medium text-white"
        >
          Abrir módulo
        </Link>
      </article>
      <article className="rounded-xl border border-neutral-200 bg-white p-6">
        <h2 className="text-xl font-semibold">Slide Presentations</h2>
        <p className="mt-2 text-sm text-neutral-600">
          Gere apresentações HTML com base em outline de conteúdo e sistema visual.
        </p>
        <Link
          href="/slides"
          className="mt-4 inline-flex rounded-md bg-mcOrange px-4 py-2 text-sm font-medium text-white"
        >
          Abrir módulo
        </Link>
      </article>
    </div>
  );
}
