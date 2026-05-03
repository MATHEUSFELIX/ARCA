import { notFound } from "next/navigation";
import { IframeViewer } from "@/components/iframe-viewer";
import { getServerApiBase } from "@/lib/api-base";

type SharedResponse = {
  artifactId: string;
  name: string;
  kind: string;
  html: string;
  versionId: string;
};

async function getShared(token: string): Promise<SharedResponse | null> {
  try {
    const apiBase = getServerApiBase();
    const response = await fetch(`${apiBase}/api/v1/shared/${token}`, {
      cache: "no-store"
    });
    if (!response.ok) {
      return null;
    }
    return (await response.json()) as SharedResponse;
  } catch {
    return null;
  }
}

export default async function SharedArtifactPage({
  params
}: {
  params: { token: string };
}) {
  const shared = await getShared(params.token);
  if (!shared) {
    notFound();
  }

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">{shared.name}</h1>
      <p className="text-sm text-neutral-600">
        Artefato compartilhado ({shared.kind}) • versão {shared.versionId}
      </p>
      <IframeViewer html={shared.html} title={shared.name} />
    </section>
  );
}
