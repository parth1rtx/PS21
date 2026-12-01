# Fusion evaluation plan

## What can be measured
- URL-only vs email-only vs combined, on SIMULATED pairs.
- Pairs: a URL from the URL model's held-out test split and an email from the independent
  source CEAS_08, paired at random within the same true label.

## What cannot be measured
- Screenshot and credential modules: no labelled data. Only a handful of synthetic samples.
- Real incidents: no dataset has all modalities for the same incident.

## Assumption (favours fusion)
The two modalities are independent given the true label and never disagree about the truth.
Real attacks can have a clean-looking URL with a bad email, or the reverse.
So any gain here is a best-case demonstration of the mechanism, not real-world evidence.

## Method
- Pairs split in half. Half A chooses thresholds (1% false-positive target). Half B reports.
- Methods: url_only, email_only, rule_fusion (the served rules), stacked_lr (experiment only).
- Paired bootstrap (1000 resamples) for the PR-AUC difference between rule_fusion and the
  better single modality (chosen on half A).