type CodeViewerProps = {
  filePath: string | null;
  content: string;
};

export default function CodeViewer({ filePath, content }: CodeViewerProps) {
  return (
    <section className="rounded-2xl border border-accentSoft bg-panel/75">
      <header className="border-b border-accentSoft/50 px-4 py-3 text-xs uppercase tracking-[0.2em] text-muted">
        {filePath || "No file selected"}
      </header>
      <pre className="max-h-[460px] overflow-auto p-4 text-xs leading-6 text-ink">
        <code>{content || "Generated file content appears here."}</code>
      </pre>
    </section>
  );
}
