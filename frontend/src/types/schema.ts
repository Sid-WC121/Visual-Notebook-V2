export type ColumnType =
  | "numeric"
  | "categorical"
  | "temporal"
  | "boolean"
  | "geo_lat"
  | "geo_lon"
  | "other";

export interface SchemaColumn {
  name: string;
  type: ColumnType;
  dtype: string;
}

export interface SchemaResponse {
  columns: SchemaColumn[];
}
