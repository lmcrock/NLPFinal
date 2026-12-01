---
name: json-contract
description: "The static JSON files the Python build writes into site/data/ and the front-end reads, with field names and ownership. Use when producing or consuming any site/data/*.json file or changing its shape."
metadata:
  primary-owners: ["orchestrator"]
  working-knowledge: ["nltk-expert", "spacy-expert", "data-engineer", "frontend-engineer", "viz-specialist", "qa-engineer"]
---

# Pipeline ↔ site JSON contract

**Primary owner(s):** orchestrator · **Also used by:** nltk-expert, spacy-expert, data-engineer, frontend-engineer, viz-specialist, qa-engineer

## Files (all under `site/data/`, UTF-8, generated, git-ignored)
| File | Producer | Shape (top level) |
|---|---|---|
| `summary.json` | build_site_data | `{generated_at, counts:{by_source,by_category,by_role,by_service_line}, sentiment:{pos,neu,neg}}` |
| `entities.json` | spaCy + NLTK | `[{id,label,name,mentions,mean_compound,pos,neu,neg,top_issues,top_manufacturers,by_source}]` |
| `manufacturers.json` | spaCy + NLTK | `[{name,is_fictional,mentions,mean_compound,top_items,top_issues,by_source}]` |
| `terms.json`, `collocations.json` | NLTK | see skill `freqdist-collocations` |
| `comments.json` | all | `[{id,source,is_synthetic,text,sentences:[{text,compound}],entities:[{start,end,label,id}],aspects:[...]}]` |
| `displacy/<id>.html` | spaCy | static HTML fragments |
| `eval.json` | QA | `{vader_stock,vader_tuned,ruler:{per_label:{P,R,F1}},kappa}` |
| `or_lexicon.json`, `or_gazetteer.json` | NLTK / spaCy | shared with Pyodide |

## Rules
- The Orchestrator owns this table; any change = one PR that updates producer, consumer, this skill and a QA schema test together.
- snake_case keys, ISO dates, numbers rounded to 3 decimals, always include `n`/counts beside averages.
