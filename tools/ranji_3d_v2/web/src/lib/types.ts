export type RoleClass = 'PANGLIMA' | 'REGENT' | 'PENGHULU' | 'DAREK' | 'RANTAU_TIMUR' | 'OTHER';
export type LensMode = 'role' | 'centrality' | 'exile' | 'archive';
export type ThemeMode = 'dark' | 'light';

export interface EraStratum {
  id: string;
  label: string;
  y_min: number;
  y_max: number;
  y3d: number;
  color: string;
}

export interface PolityNode {
  polity_id: string;
  label: string;
  macro_zone: 'LAUT_EXILE' | 'PASISIA' | 'DAREK' | 'RANTAU_TIMUR';
  x: number;
  z: number;
  n_holders: number;
  n_exiles: number;
  council_badge: string;
  major_label: boolean;
  shard_slug: string;
  betweenness_nx: number;
}

export interface HolderNode {
  id: string;
  l: string;
  r: RoleClass;
  k: string;
  e: string;
  p: string;
  y0: number;
  y1: number;
  lod: number;
  x: number;
  y: number;
  z: number;
  s: number;
  b: number;
  tl?: string;
}

export interface GraphEdge {
  edge_id: string;
  from_id: string;
  to_id: string;
  edge_kind: 'KIN' | 'TITLE_CHAIN' | 'EXILE_ARC' | 'RANTAU_ARC' | 'SMUGGLING_ARC';
  relation_type?: string;
  confidence?: string;
  year?: number;
  label?: string;
  locator?: string;
  caution: string;
}

export interface TourChapter {
  num: number;
  era: string;
  title: string;
  year: number;
  lens: LensMode;
  focus_polity: string;
  camera: [number, number, number];
  target: [number, number, number];
  summary: string;
}

export interface SceneCore {
  meta: {
    schema: string;
    seed_sha256: string;
    year_range: [number, number];
    epistemic_notice: string;
  };
  era_strata: EraStratum[];
  polities: PolityNode[];
  holders: HolderNode[];
  voc_excluded: { id: string; label: string; reason: string }[];
  edges: GraphEdge[];
  analytics: {
    engine_nx: string;
    modularity_q: number;
    n_communities: number;
    top_bridging_holders: { id: string; label: string; place_id: string; betweenness: number; degree: number }[];
    top_bridging_places: { polity_id: string; label: string; betweenness: number; degree: number }[];
    scipy_role_shift: { test: string; odds_ratio: number; p_value: number };
    survival_km?: { median_duration_years?: number; n_records?: number };
    spelling_reconciliation?: {
      matched_count: number;
      total_elites: number;
      caution: string;
      variant_pairs: { elite_id: string; regen_name: string; holder_id: string; holder_label: string; similarity: number }[];
    };
    caution: string;
  };
  tour_chapters: TourChapter[];
}

export interface PolityShard {
  holders: {
    id: string;
    label: string;
    period: string;
    role_class: string;
    identity_status: string;
    note: string;
    evidence: { quote: string; locator: { volume?: string; file: string; line_start?: number; line_end?: number; lines?: string } }[];
  }[];
  attestations: { id: string; year: number; actor: string; place: string; source: string }[];
  councils: { polity_name: string; leader_title_pre_voc: string; leader_title_voc: string; council_size: string; voc_oversight_mechanism: string; locator: string }[];
  transitions: { event_id: string; date_label: string; title: string; summary: string; locator: string }[];
  lifelines: { id: string; name: string; role: string; start_year: number; end_year: number; outcome_label: string; matched_holder_id?: string }[];
  exiles: { voyage_id: string; year: string; to_node_id: string; summary_id: string; locator: string; verbatim_quote?: string }[];
}
