export const K = {
  session: ["session"] as const,
  schema: (stateId?: string) => ["schema", stateId ?? "current"] as const,
  preview: (stateId: string, n: number, offset: number) => ["preview", stateId, n, offset] as const,
  ops: ["operations"] as const,
  vizCatalog: ["viz-catalog"] as const,
  history: ["history"] as const,
  colStats: (col: string, stateId?: string) => ["column-stats", col, stateId ?? "current"] as const,
  secondaryList: ["secondary"] as const,
  secondaryPreview: (name: string) => ["secondary-preview", name] as const,
  joinCompat: (name: string, left: string, right: string, stateId?: string) =>
    ["join-compat", name, left, right, stateId ?? "current"] as const,
};
