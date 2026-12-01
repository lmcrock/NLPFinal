# 07 — Accessibility basics for the dashboard (WCAG 2.2 + ARIA live regions)

Sources:
- https://www.w3.org/WAI/WCAG22/quickref/
- https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Guides/Live_regions

Retrieved: 2026-12-01

## WCAG 2.2 criteria that matter here (normative text quoted from the Quickref)

| SC | Level | Text (verbatim, trimmed) |
|---|---|---|
| 1.1.1 Non-text Content | A | "All non-text content that is presented to the user has a text alternative that serves the equivalent purpose" |
| 1.3.1 Info and Relationships | A | "Information, structure, and relationships conveyed through presentation can be programmatically determined or are available in text." |
| 1.4.1 Use of Color | A | "Color is not used as the only visual means of conveying information, indicating an action, prompting a response, or distinguishing a visual element." |
| 1.4.3 Contrast (Minimum) | AA | "text and images of text has a contrast ratio of at least 4.5:1, except for the following:" *(the exceptions, incl. large text at 3:1, were truncated in the retrieved extract; large text = 3:1 is standard WCAG but not re-quoted here)* |
| 1.4.10 Reflow | AA | "without requiring scrolling in two dimensions for: Vertical scrolling content at a width equivalent to 320 CSS pixels" (except content needing 2-D layout, e.g. data tables/charts) |
| 1.4.11 Non-text Contrast | AA | UI components and "Graphical Objects: Parts of graphics required to understand the content" need "at least 3:1 against adjacent color(s)" |
| 1.4.13 Content on Hover or Focus | AA | Tooltips must be Dismissible, Hoverable, Persistent |
| 2.1.1 Keyboard | A | "All functionality of the content is operable through a keyboard interface" |
| 2.2.2 Pause, Stop, Hide | A | auto-updating content started automatically needs a way to pause/stop/hide |
| 2.4.3 Focus Order | A | focus order "preserves meaning and operability" |
| 2.4.7 Focus Visible | AA | "the keyboard focus indicator is visible" |
| 2.4.11 Focus Not Obscured (Minimum) | AA | (new in 2.2) a focused component "is not entirely hidden due to author-created content" |
| 2.5.8 Target Size (Minimum) | AA | (new in 2.2) pointer targets "at least 24 by 24 CSS pixels", with exceptions (spacing, inline, equivalent…) |
| 3.3.2 Labels or Instructions | A | "Labels or instructions are provided when content requires user input." |
| 4.1.2 Name, Role, Value | A | name and role "can be programmatically determined" for all UI components, including scripted ones |
| 4.1.3 Status Messages | AA | "status messages can be programmatically determined through role or properties such that they can be presented to the user by assistive technologies without receiving focus." |

## ARIA live regions (MDN)

- "A live region is explicitly denoted using the `aria-live` attribute and provides a way to programmatically expose
  dynamic content changes in a way that can be announced by assistive technologies."
- `aria-live="polite"`: "The screen reader will speak changes whenever the user is idle." Use it for results.
- `aria-live="assertive"`: "Should only be used for time-sensitive/critical notifications ... can be extremely
  annoying and disruptive and should only be used sparingly."
- `aria-live="off"`: changes are announced only when focus is on or inside the element.
- `role="status"` is an implicit polite live region (MDN: add a redundant `aria-live="polite"` for compatibility).
  `role="alert"` is an implicit assertive live region.
- `aria-atomic` (default `false`): read the whole region instead of just the changed part.
  `aria-relevant`: default `additions text`.
- **Must exist before updating:** "Establish the live region before updating its content. Start with an empty live
  region, then allow time for it to be exposed to assistive technologies before updating its content."

```html
<label for="comment">Analyze a comment</label>
<textarea id="comment" aria-describedby="comment-hint"></textarea>
<p id="comment-hint">Type a free-text OR comment; analysis runs in your browser.</p>
<button id="analyze">Analyze</button>
<p id="live-status" role="status" aria-live="polite" aria-atomic="true"></p>  <!-- empty in HTML -->
<div id="live-result"><!-- detailed, non-live result markup --></div>
```

## Gotchas

- Don't make the whole result panel a live region. A long entity list read on every keystroke is noise. Announce a
  short summary ("Sentiment: negative (−0.62). 3 entities found.") in the status element; keep details in normal
  markup.
- Debounce announcements. Typing-driven re-analysis should update the status only after a pause or on button press.
- Sentiment colours (red/green) fail 1.4.1 if used alone. Add a text label or icon and a sign (+/−).
- Chart lines/bars and their borders need 3:1 against the background (1.4.11). Text labels on charts need 4.5:1.
- Charts are non-text content (1.1.1). Give each a text summary or an accessible data table alternative.
- Charts/tables may be exempt from 1.4.10's 320px reflow (2-D content), but the rest of the page must reflow.
- Hover tooltips on charts must also appear on keyboard focus and be dismissible with Esc (1.4.13, 2.1.1).

## Applying this in OR Insight

- Add a pre-rendered, empty `role="status"` element to `index.html` for the analyzer. Update its `textContent` for:
  "Loading Python NLP engine…", "Ready", the result summary, and errors. Use `role="alert"` only for a fatal worker
  failure.
- Every input gets a visible `<label>`; the Analyze button is a real `<button>` (keyboard and name for free).
- Each chart gets a heading, a one-sentence text takeaway, and a "View as table" toggle using the same JSON.
- Pick the palette to meet 4.5:1 text / 3:1 graphics, and never encode sentiment by colour alone. The viz specialist
  owns the palette; check contrast with them.
- Test at 320 CSS px wide (browser zoom 400% on 1280px) and with keyboard only (Tab / Shift+Tab / Enter / Esc).
