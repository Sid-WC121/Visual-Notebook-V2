/**
 * Types for multi-dataset / join feature.
 * Mirror the Pydantic models in `api/schemas.py`.
 */

export interface SecondaryColumnInfo {
  name: string;
  dtype: string;
}

export interface SecondaryDatasetInfo {
  name: string;
  rows: number;
  columns: SecondaryColumnInfo[];
}

export interface SecondaryDatasetList {
  datasets: SecondaryDatasetInfo[];
}

export interface SecondaryPreviewResponse {
  name: string;
  rows: number;
  columns: SecondaryColumnInfo[];
  sample_columns: string[];
  sample_rows: unknown[][];
}

export interface JoinCompatRequest {
  secondary_dataset: string;
  left_on: string;
  right_on: string;
  primary_state_id?: string | null;
}

export interface JoinCompatPrimary {
  rows: number;
  distinct_keys: number;
  null_keys: number;
  dtype: string;
}

export interface JoinCompatSecondary {
  name: string;
  rows: number;
  distinct_keys: number;
  null_keys: number;
  dtype: string;
}

export interface JoinCompatOverlap {
  matching_keys: number;
  match_rate_left: number;
  match_rate_right: number;
  sample: string[];
  truncated: boolean;
}

export interface JoinCompatResponse {
  left_on: string;
  right_on: string;
  primary: JoinCompatPrimary;
  secondary: JoinCompatSecondary;
  overlap: JoinCompatOverlap;
  unique_right: boolean;
  warnings: string[];
  compatible: boolean;
}

export type JoinKind = "join_inner" | "join_left" | "join_outer" | "join_anti" | "union_rows";
