import { type NodeProps } from "@xyflow/react";

export function GhostNode(_: NodeProps) {
  return (
    <div
      className="w-[920px] rounded-lg pointer-events-none"
      style={{
        height: 560,
        border: "2px dashed #6366f1",
        background: "rgba(99,102,241,0.06)",
      }}
    />
  );
}
