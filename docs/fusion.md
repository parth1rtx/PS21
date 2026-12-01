# Fusion rules (rule_based_v1)

## Inputs
One result per modality (url, email, screenshot, credential). A modality is "usable"
when it ran and produced a score. Anything else counts as missing.

## Definitions
- flagged: a usable module whose label is "phishing"
- risk_score: highest module score, plus 10 for each additional flagged module (max 100)
- calibrated_probability: always empty (no trained, calibrated fusion model exists)
- confidence: by number of usable modules: 1 -> 0.35, 2 -> 0.55, 3 -> 0.75, 4 -> 0.90,
  minus 0.15 per contradiction (minimum 0.10). Hand-chosen; not a statistical measure.

## Risk category
- insufficient_evidence: no usable module
- high: 2 or more flagged; or 1 flagged with score >= 75 and no contradiction
- medium: 1 flagged (otherwise); or nothing flagged but risk_score >= 40
- low: nothing flagged and risk_score < 40 ("no strong indicators found", never "safe")

## Contradiction
At least one module flagged phishing while another usable module did not.

## Limitations
- Module scores are on different scales (model probabilities x 100 versus rule points)
- Weights and thresholds are hand-chosen, with no data behind them
- Modules are not independent (the same URL feeds several of them)
- Not evaluated against the single modules yet