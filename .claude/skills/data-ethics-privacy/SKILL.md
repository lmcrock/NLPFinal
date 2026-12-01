---
name: data-ethics-privacy
description: "Non-negotiable ethics rules for OR Insight: no PHI, fictional manufacturers in synthetic data, honest MAUDE wording, synthetic labeling. Use when creating data, text, charts, or reviewing any output for privacy or misleading claims."
metadata:
  primary-owners: ["meta-agent", "data-engineer", "viz-specialist", "qa-engineer"]
  working-knowledge: ["orchestrator"]
---

# Data ethics & privacy

**Primary owner(s):** meta-agent, data-engineer, viz-specialist, qa-engineer · **Also used by:** orchestrator

## Rules (block the merge if violated)
1. **No PHI**: no patient names, MRNs, DOBs, ages tied to cases, addresses, phone/email, record numbers, or the other HIPAA Safe Harbor identifiers. Drop MAUDE `patient` data at ingest.
2. **No real people or facilities**: no staff or hospital names; rooms are "OR 1"–"OR 12".
3. **Synthetic complaints use fictional manufacturers only.** Real manufacturer and brand names appear only where they came from real FDA records.
4. Every synthetic record has `is_synthetic: true`; the UI shows a "synthetic" badge and a source filter.
5. MAUDE wording: "share of reports", "reports mentioning" — **never** "failure rate", "defect rate", "safer/worse device".
6. About page disclaimer: synthetic data is for demonstration only; MAUDE reports are unverified and cannot establish rates.

## Automated checks (QA)
Regex scan over all published JSON/text for emails, phone numbers, SSN-like and MRN-like digit runs, dates of birth patterns, and the words "failure rate".

## References
`docs/03-dataset.md` "Ethics and safety rules", `knowledge/data-engineer/07-deidentification-hipaa.md`.
