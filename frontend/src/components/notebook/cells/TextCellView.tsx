import { useState, useCallback, useRef, useEffect } from "react";
import { marked } from "marked";
import DOMPurify from "dompurify";
import { Pencil, Eye, Trash2, Maximize2 } from "lucide-react";
import { useNotebookStore } from "@/store/notebook";
import type { TextCellData } from "@/types/notebook";

marked.setOptions({ breaks: true, gfm: true });

export interface TextCellViewProps {
  cell: TextCellData;
}

export function TextCellView({ cell }: TextCellViewProps) {
  const [editing, setEditing] = useState(false);
  const [content, setContent] = useState(cell.content);
  const [size, setSize] = useState({
    w: cell.width || 320,
    h: cell.height || 160,
  });
  const [resizing, setResizing] = useState(false);
  const sizeRef = useRef(size);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const updateCell = useNotebookStore((s) => s.updateCell);
  const deleteSubtree = useNotebookStore((s) => s.deleteSubtree);

  useEffect(() => {
    sizeRef.current = size;
  }, [size]);

  useEffect(() => {
    if (editing && textareaRef.current) {
      textareaRef.current.focus();
      textareaRef.current.select();
    }
  }, [editing]);

  const save = useCallback(() => {
    updateCell(cell.id, { content, width: sizeRef.current.w, height: sizeRef.current.h });
    setEditing(false);
  }, [cell.id, content, updateCell]);

  const handleResizeStart = useCallback(
    (e: React.MouseEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setResizing(true);
      const startX = e.clientX;
      const startY = e.clientY;
      const startW = sizeRef.current.w;
      const startH = sizeRef.current.h;

      const onMove = (ev: MouseEvent) => {
        const newW = Math.max(200, startW + (ev.clientX - startX));
        const newH = Math.max(80, startH + (ev.clientY - startY));
        setSize({ w: newW, h: newH });
      };

      const onUp = () => {
        setResizing(false);
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
        const final = sizeRef.current;
        updateCell(cell.id, { width: final.w, height: final.h });
      };

      window.addEventListener("mousemove", onMove);
      window.addEventListener("mouseup", onUp);
    },
    [cell.id, updateCell],
  );

  const html = DOMPurify.sanitize(marked.parse(content || "") as string);

  return (
    <div
      className="relative flex flex-col bg-panel border border-border rounded-lg shadow-card group"
      style={{ width: `${size.w}px`, height: `${size.h}px` }}
    >
      {/* Header */}
      <div className="flex items-center justify-between gap-2 px-3 py-2 bg-panel2 border-b border-border shrink-0">
        <div className="flex items-center gap-1.5 min-w-0">
          <span className="text-[10px] font-medium text-textdim uppercase tracking-wider">
            Note
          </span>
        </div>
        <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
          {editing ? (
            <button
              onClick={save}
              className="p-1 rounded hover:bg-panel text-accent"
              title="Save (Ctrl+Enter)"
            >
              <Eye size={12} />
            </button>
          ) : (
            <button
              onClick={() => setEditing(true)}
              className="p-1 rounded hover:bg-panel text-textmute hover:text-text"
              title="Edit"
            >
              <Pencil size={12} />
            </button>
          )}
          <button
            onClick={() => deleteSubtree(cell.id)}
            className="p-1 rounded hover:bg-panel text-textmute hover:text-danger"
            title="Delete"
          >
            <Trash2 size={12} />
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 min-h-0 overflow-auto">
        {editing ? (
          <textarea
            ref={textareaRef}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="# Heading&#10;&#10;Write markdown here..."
            className="w-full h-full bg-transparent text-text text-[13px] font-mono leading-relaxed resize-none focus:outline-hidden p-3"
            onKeyDown={(e) => {
              if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
                save();
              }
            }}
          />
        ) : (
          <div
            className="w-full h-full p-3 text-[13px] leading-relaxed text-text markdown-body"
            style={{ overflowWrap: "break-word" }}
            dangerouslySetInnerHTML={{ __html: html }}
          />
        )}
      </div>

      {/* Resize handle */}
      <div
        className={`absolute right-0 bottom-0 w-5 h-5 cursor-nwse-resize flex items-end justify-end pr-1 pb-1 select-none ${
          resizing ? "text-accent" : "text-textmute opacity-0 group-hover:opacity-60"
        } hover:opacity-100 transition-opacity`}
        onMouseDown={handleResizeStart}
      >
        <Maximize2 size={10} />
      </div>
    </div>
  );
}
