type FileTreeProps = {
  files: string[];
  selected: string | null;
  onSelect: (path: string) => void;
};

export default function FileTree({ files, selected, onSelect }: FileTreeProps) {
  if (files.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-accentSoft bg-panel/40 p-4 text-sm text-muted">
        Files will appear after generation.
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-accentSoft bg-panel/70 p-2">
      <ul className="max-h-[360px] overflow-auto">
        {files.map((filePath) => {
          const isActive = selected === filePath;
          return (
            <li key={filePath}>
              <button
                type="button"
                onClick={() => onSelect(filePath)}
                className={`w-full rounded-lg px-3 py-2 text-left text-xs transition ${
                  isActive
                    ? "bg-accentSoft/50 text-accent"
                    : "text-slate-200 hover:bg-slate-800/60 hover:text-white"
                }`}
              >
                {filePath}
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
