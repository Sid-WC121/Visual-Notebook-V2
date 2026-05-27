import { memo } from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";
import { TextCellView } from "@/components/notebook/cells/TextCellView";
import type { TextCellData } from "@/types/notebook";

export const TextNode = memo(function TextNode({ data }: NodeProps) {
  const cell = data as unknown as TextCellData;

  return (
    <div className="relative">
      <Handle type="target" position={Position.Top} className="!w-2 !h-2 !bg-accent" />
      <TextCellView cell={cell} />
      <Handle type="source" position={Position.Bottom} className="!w-2 !h-2 !bg-accent" />
    </div>
  );
});
