export type Bucket = 'PRIORITIZE' | 'CONSIDER' | 'NOTE';

export interface ScoreData {
  value: number;
  bucket: Bucket;
  reasons: string[];
}

export interface IntelData {
  headcount: number | null;
  funding_stage: string | null;
  industry: string | null;
  headcount_growth_pct: number | null;
  is_hiring: boolean;
  open_roles: string[];
  open_roles_count: number;
  web_fact: string | null;
}

export interface ChurnAlert {
  account: string;
  why_it_matters: string;
  recommended_action: string;
  draft_message: string;
}

export interface ExpansionOpportunity {
  company: string;
  why_warm: string;
  context: string;
  recommended_action: string;
  draft_message: string;
}

export interface DigestEntry {
  champion: string;
  customer_account: string;
  old_employer: string;
  new_employer: string;
  churn_risk: string;
  surfaced: boolean;
  score: ScoreData;
  intel: IntelData;
  insight_source: string;
  churn_alert: ChurnAlert;
  expansion_opportunity: ExpansionOpportunity;
}

export interface LogEntry {
  level: 'INFO' | 'WARN' | 'ERROR';
  stage: string;
  message: string;
  champion: string;
  ts: string;
}

export interface DigestStats {
  tracked: number;
  moves: number;
  surfaced: number;
  buckets: Partial<Record<Bucket, number>>;
}

export interface Watchlist {
  key: string;
  label: string;
  count: number;
}

export interface WatchlistRef {
  key: string;
  label: string;
}

export interface Digest {
  generated_at: string;
  mode: string;
  watchlist?: WatchlistRef;
  surface_top_n: number;
  stats: DigestStats;
  entries: DigestEntry[];
  logs: LogEntry[];
}

export interface RunMeta {
  id: string;
  seq: number;
  generated_at: string;
  mode: string;
  watchlist?: WatchlistRef;
  stats: DigestStats;
}
