import clsx from "clsx";
import { useCallback, useRef, useState } from "react";

import { useUpload } from "@/api/hooks";

/**
 * Drop zone + click-to-browse. Light minimalist style: white card, dashed
 * grey border that turns indigo on hover/drag. No heavy gradients.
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
    <div className="mx-auto max-w-[680px] mt-20 px-6">
      <div
        className={clsx(
          "relative flex flex-col items-center justify-center text-center",
          "rounded-2xl px-10 py-16 bg-panel",
          "border-2 border-dashed transition-colors duration-150 cursor-pointer select-none",
          isDragging
            ? "border-accent bg-accent50"
            : "border-border2 hover:border-accent"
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
        <div className="w-16 h-16 rounded-2xl flex items-center justify-center mb-5
                        bg-accent50 text-accent text-3xl border border-indigo-100">
          ⬆
        </div>
        <h2 className="text-xl font-semibold mb-2 text-text">
          {upload.isPending ? "Uploading…" : "Drop a file here"}
        </h2>
        <p className="text-sm text-textdim mb-5">
          or click anywhere in this area to browse
        </p>
        <div className="inline-flex gap-2 flex-wrap justify-center">
          {[".csv", ".tsv", ".parquet"].map((ext) => (
            <span
              key={ext}
              className="font-mono text-[11px] tracking-wide px-2.5 py-1 rounded-full
                         bg-panel2 border border-border text-textdim"
            >
              {ext}
            </span>
          ))}
        </div>

        {upload.isError && (
          <p className="mt-4 font-mono text-[12px] text-danger">
            {(upload.error as Error)?.message ?? "Upload failed"}
          </p>
        )}

        <p className="mt-7 flex items-center gap-2 text-[11px] text-textmute">
          <span className="w-1.5 h-1.5 rounded-full bg-success" />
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
