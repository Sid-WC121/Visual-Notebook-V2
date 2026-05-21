import { useRef, useState } from "react";
import clsx from "clsx";
import { CheckCircle2, Database, Plus, Trash2, X } from "lucide-react";
import {
  useDeleteSecondary,
  useSecondaryDatasets,
  useUploadSecondary,
} from "@/hooks/api/useSecondaryDatasets";
import { ButtonSpinner } from "@/components/ui/Button";
import { formatCount } from "@/utils/format";

export interface SecondaryPickerProps {
  selectedName: string | null;
  onSelect: (name: string | null) => void;
}

/**
 * Manages the list of secondary datasets attached to the session.
 * - Drop or click to upload a new CSV/Parquet.
 * - Cards for each dataset, selectable, with delete button.
 * - On upload success, auto-selects the new dataset.
 */
export function SecondaryPicker({ selectedName, onSelect }: SecondaryPickerProps) {
  const list = useSecondaryDatasets();
  const uploadMut = useUploadSecondary();
  const deleteMut = useDeleteSecondary();
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const datasets = list.data?.datasets ?? [];

  async function handleFile(file: File | null | undefined) {
    if (!file) return;
    try {
      const res = await uploadMut.mutateAsync(file);
      onSelect(res.name);
    } catch {
      /* error surfaces via mutation state */
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <h4 className="text-[11px] uppercase tracking-wider font-semibold text-textmute">
        Secondary dataset
      </h4>

      {/* Existing dataset cards */}
      {datasets.length > 0 && (
        <div className="grid grid-cols-1 gap-1.5">
          {datasets.map((ds) => {
            const selected = ds.name === selectedName;
            return (
              <button
                key={ds.name}
                onClick={() => onSelect(ds.name)}
                className={clsx(
                  "group flex items-center justify-between gap-3 px-3 py-2 rounded-lg border text-left transition-colors",
                  selected
                    ? "border-accent bg-accent50"
                    : "border-border bg-panel hover:bg-panel2 hover:border-border2",
                )}
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <div
                    className={clsx(
                      "w-7 h-7 rounded-md flex items-center justify-center shrink-0",
                      selected ? "bg-accent text-white" : "bg-accent50 text-accent",
                    )}
                  >
                    {selected ? <CheckCircle2 size={15} /> : <Database size={14} />}
                  </div>
                  <div className="min-w-0">
                    <div className="text-[12px] font-medium text-text truncate">{ds.name}</div>
                    <div className="text-[10px] text-textmute font-mono">
                      {formatCount(ds.rows, "row")} · {ds.columns.length} cols
                    </div>
                  </div>
                </div>
                <span
                  role="button"
                  tabIndex={0}
                  onClick={(e) => {
                    e.stopPropagation();
                    if (selected) onSelect(null);
                    deleteMut.mutate(ds.name);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.stopPropagation();
                      if (selected) onSelect(null);
                      deleteMut.mutate(ds.name);
                    }
                  }}
                  className="p-1 rounded text-textmute hover:text-danger hover:bg-danger/5 opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer"
                  aria-label="Remove dataset"
                >
                  <Trash2 size={13} />
                </span>
              </button>
            );
          })}
        </div>
      )}

      {/* Drop zone — compact */}
      <div
        className={clsx(
          "flex items-center justify-center gap-2 px-3 py-2.5 rounded-lg",
          "border border-dashed cursor-pointer select-none transition-colors duration-150",
          isDragging ? "border-accent bg-accent50" : "border-border2 hover:border-accent bg-panel",
        )}
        onClick={() => inputRef.current?.click()}
        onDragEnter={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragOver={(e) => e.preventDefault()}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          handleFile(e.dataTransfer.files?.[0]);
        }}
      >
        <span className="text-accent">
          {uploadMut.isPending ? <ButtonSpinner className="m-0" /> : <Plus size={14} />}
        </span>
        <span className="text-[12px] font-medium text-text">
          {uploadMut.isPending ? "Uploading…" : "Add a dataset"}
        </span>
        <span className="text-[10px] text-textmute">CSV · TSV · Parquet</span>
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.tsv,.parquet"
          className="hidden"
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
      </div>

      {uploadMut.isError && (
        <div className="flex items-start gap-2 text-[11px] text-danger bg-danger/5 border border-danger/20 rounded-md px-2.5 py-1.5">
          <X size={12} className="shrink-0 mt-0.5" />
          <span className="font-mono">
            {(uploadMut.error as Error)?.message ?? "Upload failed"}
          </span>
        </div>
      )}
    </div>
  );
}
