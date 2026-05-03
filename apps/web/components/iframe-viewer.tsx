"use client";

type IframeViewerProps = {
  html: string;
  title?: string;
};

export function IframeViewer({ html, title = "ARCA Artifact" }: IframeViewerProps) {
  return (
    <iframe
      title={title}
      className="h-[560px] w-full rounded-md border border-neutral-300 bg-white"
      sandbox="allow-scripts"
      srcDoc={html}
    />
  );
}
