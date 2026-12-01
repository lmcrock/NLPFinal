---
name: surgical-domain-vocabulary
description: "OR terminology for instruments, supplies, equipment, roles, service lines and failure modes used to build the gazetteer, synthetic data and dashboard labels. Use when naming, categorizing or recognizing surgical items."
metadata:
  primary-owners: ["spacy-expert", "data-engineer"]
  working-knowledge: ["nltk-expert", "viz-specialist", "qa-engineer"]
---

# Surgical domain vocabulary

**Primary owner(s):** spacy-expert, data-engineer · **Also used by:** nltk-expert, viz-specialist, qa-engineer

## Categories
- **INSTRUMENT** (reusable/handheld): Kelly clamp, hemostat, Mayo / Metzenbaum scissors, Allis, Babcock, DeBakey / Adson forceps, needle driver, scalpel / #10 blade, Richardson / Deaver / Weitlaner / Balfour retractor, trocar, laparoscopic grasper, linear / circular / skin stapler, Bovie (electrosurgical) pencil, Yankauer suction.
- **SUPPLY** (disposable): suture, staple cartridge / reload, lap sponge, Raytec, drape, gown, gloves, Foley, grounding pad, mesh, specimen bag, bone wax, hemostatic agent.
- **EQUIPMENT** (capital): OR table, C-arm, insufflator, ESU generator, light source, camera tower, monitor, robot, tourniquet, suction canister, warming blanket, sterilizer, microscope, headlight.
- **Roles**: circulating RN, scrub tech, surgeon, resident, anesthesia, sterile processing tech, materials manager, OR charge nurse.
- **Service lines**: general, ortho, cardiac, neuro, OB/GYN, urology, ENT, plastics, vascular.
- **Issues**: misfire, jam, dull, fray, tear, leak, wet pack, missing instrument, incomplete tray, back order, expired, bioburden, delay, turnover.

## Rules
- Eponymous generic names (Kelly, Metzenbaum) are fine; trademarked brands (Vicryl, LigaSure, Harmonic, Bair Hugger) only from real FDA text, never in synthetic complaints.
- Canonical ids are snake_case (`metzenbaum_scissors`) and shared by gazetteer, synthetic data and charts.

## References
`docs/02-spacy.md` §2, `docs/03-dataset.md` §3.
