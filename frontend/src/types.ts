// Types mirroring the backend API contract exactly

export interface Facets {
  types: string[];
  generation: number | null;
  min_base_stat_total: number | null;
  max_base_stat_total: number | null;
  min_height_m: number | null;
  max_height_m: number | null;
  min_weight_kg: number | null;
  max_weight_kg: number | null;
  abilities: string[];
  is_legendary: boolean | null;
  is_mythical: boolean | null;
  name_contains: string | null;
  limit: number;
}

export interface PokemonResult {
  id: number;
  name: string;
  sprite: string | null;
  types: string[];
  base_stat_total: number;
  stats: Record<string, number>;
  height_m: number;
  weight_kg: number;
  generation: number | null;
  is_legendary: boolean;
  is_mythical: boolean;
}

export interface SearchMeta {
  extraction_ms: number;
  fetch_ms: number;
  result_count: number;
}

export interface SearchResponse {
  input: string;
  facets: Facets;
  generated_query: string;
  results: PokemonResult[];
  meta: SearchMeta;
}

export interface ErrorResponse {
  error: string;
}
