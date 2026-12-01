// Chart palette (owner: viz-specialist / Iris). Reads the CSS custom properties so charts
// follow light/dark mode. Sentiment is a colour-blind-safe diverging blue/grey/orange scale,
// always paired with labels and signs (never colour alone).
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

export function palette() {
  return {
    text: css("--text"),
    muted: css("--text-muted"),
    grid: css("--grid"),
    surface: css("--surface"),
    pos: css("--pos"),
    neu: css("--neu"),
    neg: css("--neg"),
    accent: css("--accent"),
    syn: css("--syn"),
    ent: {
      INSTRUMENT: css("--ent-instrument"),
      SUPPLY: css("--ent-supply"),
      EQUIPMENT: css("--ent-equipment"),
      MANUFACTURER: css("--ent-manufacturer"),
      ISSUE: css("--ent-issue"),
    },
  };
}

/** Colour for a VADER compound score (diverging, centred on 0). */
export function sentimentColor(v, p = palette()) {
  if (v >= 0.05) return p.pos;
  if (v <= -0.05) return p.neg;
  return p.neu;
}

export function labelOf(v) {
  return v >= 0.05 ? "positive" : v <= -0.05 ? "negative" : "neutral";
}
