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