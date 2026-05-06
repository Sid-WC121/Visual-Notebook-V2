import clsx from "clsx";
import { useCallback, useRef, useState } from "react";

import { useUpload } from "@/api/hooks";

/**
 * Drop zone + click-to-browse. Accepts CSV/TSV/Parquet.
 * Drag state is local (`isDragging`); upload mutation invalidates the
 * session/schema/preview queries on success → app transitions automatically.
 */
export function UploadPanel() {
  const upload = useUpload();
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const onSelect = useCallback(
    (file: File | null) => {
      if (!file) return;
      upload.mutate(file);
    },
    [upload]
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(false);
      const f = e.dataTransfer.files?.[0];
      if (f) onSelect(f);
    },
    [onSelect]
  );

  return (
    <div className="mx-auto max-w-[760px] mt-20 px-6">
      <div
        className={clsx(
          "relative flex flex-col items-center justify-center text-center",
          "rounded-2xl px-10 py-16",
          "border-2 border-dashed transition-all duration-200 cursor-pointer select-none",
          "shadow-card",
          isDragging
            ? "border-accentl bg-accent/10 scale-[1.005]"
            : "border-border2 bg-panel hover:border-accent hover:-translate-y-0.5"
        )}
        onClick={() => inputRef.current?.click()}
        onDragEnter={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
      >
        {/* Icon — gradient indigo card with up-arrow */}
        <div
          className="w-24 h-24 rounded-3xl flex items-center justify-center mb-6
                     border border-accent/30 text-accentl text-5xl
                     bg-gradient-to-br from-accent/15 to-accentl/10
                     shadow-[0_8px_32px_rgba(99,102,241,0.18)]"
        >
          ⬆
        </div>
        <h2 className="text-2xl font-semibold mb-2 vn-text-gradient">
          {upload.isPending ? "Uploading…" : "Drop a file here"}
        </h2>
        <p className="text-sm text-textdim mb-6">
          or click anywhere in this area to browse
        </p>
        <div className="inline-flex gap-2 flex-wrap justify-center">
          {[".csv", ".tsv", ".parquet"].map((ext) => (
            <span
              key={ext}
              className="font-mono text-[11px] tracking-wide px-3 py-1 rounded-full
                         bg-panel2 border border-border text-textd"
            >
              {ext}
            </span>
          ))}
        </div>

        {upload.isError && (
          <p className="mt-5 font-mono text-[13px] text-danger">
            {(upload.error as Error)?.message ?? "Upload failed"}
          </p>
        )}

        <p className="mt-8 flex items-center gap-2 text-[12px] text-textmute">
          <span className="w-1.5 h-1.5 rounded-full bg-success
                           shadow-[0_0_8px_#10b981]" />
          All processing runs locally — no data leaves your machine.
        </p>

        <input
          ref={inputRef}
          type="file"
          accept=".csv,.tsv,.parquet"
          className="hidden"
          onChange={(e) => onSelect(e.target.files?.[0] ?? null)}
        />
      </div>
    </div>
  );
}
