export type Modality = 'url' | 'email' | 'screenshot' | 'credential'
export type Label = 'phishing' | 'legitimate' | 'unknown'
export type RiskCategory = 'low' | 'medium' | 'high' | 'insufficient_evidence'

export interface Evidence {
  id: string
  description: string
  severity: string
  observed_value: string | null
  kind: string
  source: string | null
  observed_at: string
}

export interface ModalityResult {
  modality: Modality
  available: boolean
  label: Label
  probability: number | null
  probability_calibrated: boolean
  score: number | null
  confidence: number | null
  evidence: Evidence[]
  limitations: string[]
  model_version: string | null
  latency_ms: number | null
}

export interface FusionResult {
  risk_category: RiskCategory
  risk_score: number | null
  risk_score_definition: string
  calibrated_probability: number | null
  confidence: number
  uncertainty_reasons: string[]
  contradictions: string[]
  missing_modalities: Modality[]
  drivers: string[]
  fusion_method: string
}

export interface AnalysisReport {
  analysis_id: string
  request_id: string | null
  created_at: string
  inputs_provided: Modality[]
  saved: boolean
  modalities: ModalityResult[]
  fusion: FusionResult
  summary: string
  recommended_action: string
  model_versions: Record<string, string>
}

export interface Health {
  status: string
  version: string
  env?: string
  time: string
}

export interface AnalysisListItem {
  analysis_id: string
  created_at: string
  risk_category: RiskCategory
  risk_score: number | null
  confidence: number
  inputs_provided: string[]
  url_host: string | null
}

export interface AnalysisList {
  items: AnalysisListItem[]
  total: number
  limit: number
  offset: number
}

export interface Stats {
  total: number
  by_category: Record<string, number>
}

export interface FeedbackOut {
  id: number
  analysis_id: string
  rating: string
  created_at: string
}

export interface EvalModel {
  name: string
  chosen: boolean
  pr_auc: number
  precision: number
  recall: number
  f1: number
  false_positive_rate: number | null
  ece_raw: number
  ece_calibrated: number
  latency_ms: number
}

export interface EvalIndependent {
  source: string
  n: number | null
  pr_auc: number | null
  precision: number | null
  recall: number | null
  false_positive_rate: number | null
  fraction_correct: number | null
  only_class: number | null
}

export interface EvalModule {
  version: string
  split_sizes: Record<string, number> | null
  models: EvalModel[]
  independent: EvalIndependent[]
  sanity_scrambled_label_pr_auc: number | null
}

export interface EvalFusionRow {
  method: string
  pr_auc: number | null
  precision: number | null
  recall: number | null
  false_positive_rate: number | null
}

export interface EvalFusion {
  caveat: string | null
  pairs_per_class: number | null
  rows: EvalFusionRow[]
  best_single: string | null
  pr_auc_diff: { mean: number; ci95: [number, number] } | null
  not_evaluated: string[]
}

export interface Evaluation {
  url: EvalModule | null
  email: EvalModule | null
  fusion: EvalFusion | null
  notes: string[]
}