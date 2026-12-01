---
name: accessibility-responsive
description: "WCAG 2.2 AA and phone-width requirements for the OR Insight site. Use when building or reviewing any UI, chart, color or interaction."
metadata:
  primary-owners: ["frontend-engineer", "viz-specialist"]
  working-knowledge: ["qa-engineer"]
---

# Accessibility & responsive layout

**Primary owner(s):** frontend-engineer, viz-specialist · **Also used by:** qa-engineer

## Checklist
- Text contrast ≥ 4.5:1 (large text 3:1); chart marks, focus rings and UI borders ≥ 3:1 (non-text contrast).
- Color never the only carrier of meaning (sentiment also by sign/label).
- Everything works by keyboard; visible focus; logical heading order; landmarks (`header`, `main`, `nav`).
- Form controls have labels; the live analyzer result region uses `aria-live="polite"`; loading state announced.
- Reflow at 320 CSS px without horizontal scroll (tables scroll inside their own container).
- Charts: `role="img"`, descriptive `aria-label`, plus an accessible table alternative.
- Respect `prefers-reduced-motion` (disable chart animation).

## References
`knowledge/frontend-engineer/07-accessibility-basics.md`, `knowledge/viz-specialist/03-04*.md`.
