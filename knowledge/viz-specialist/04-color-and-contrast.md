# Color and contrast: WCAG 2.2 and colorblind-safe diverging palettes

Sources:
- https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html (SC 1.4.3)
- https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html (SC 1.4.11)
- https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html (SC 1.4.1)
- https://www.w3.org/WAI/WCAG22/Techniques/general/G111 (Using color and pattern)
- https://colorbrewer2.org/learnmore/schemes_full.html (scheme types)
- https://colorbrewer2.org/colorbrewer_schemes.js (exact palette values and `blind` flags)

Retrieved: 2026-12-01

## SC 1.4.3 Contrast (Minimum), Level AA: text

- "The visual presentation of text and images of text has a contrast ratio of at least 4.5:1", with these exceptions:
  - large-scale text needs 3:1;
  - incidental text (inactive, pure decoration, invisible, part of a picture) has no requirement;
  - logotypes have no requirement.
- Large text: "18 point text or 14 point bold text". `1pt = 1.333px`, so "approximately `18.5px` and `24px`".
- "the computed values should not be rounded (e.g., 4.499:1 would not meet the 4.5:1 threshold)."
- "Although this success criterion only applies to text, similar issues occur for content presented in charts, graphs …
  which is covered by Success Criterion 1.4.11."
- This applies to the text Chart.js draws on the canvas: ticks, axis titles and legend labels (Chart.js text is rendered as an image of text).

## SC 1.4.11 Non-text Contrast, Level AA: 3:1 for graphical objects

- Graphical Objects: "Parts of graphics required to understand the content" need 3:1 against adjacent colors.
- "the important parts of a more complex diagram such as each line in a graph" count as graphical objects.
  "Not every graphical object needs to contrast with its surroundings - only those that are required for a user to understand".
- Line chart example: "The lines should have 3:1 contrast against their background, but as there is little overlap with
  other lines they do not need to contrast with each other or the graduated lines."
- Pie chart example: the slices must be distinguishable from each other, unless "the pie chart has visible labels *and* values
  that convey equivalent information". In that case the criterion does not apply.
- Testing: "Check the contrast of the graphical object against its adjacent colors"; "If there are multiple colors and/or a
  gradient, choose the least contrasting area to test".
- The threshold is not rounded: "2.999:1 would not meet the 3:1 threshold".

## SC 1.4.1 Use of Color, Level A

- "Color is not used as the only visual means of conveying information, indicating an action, prompting a response, or
  distinguishing a visual element."
- The intent gives "Mary's sales are in red, Tom's are in blue" as an example of information conveyed by color alone.
- Techniques listed: G14, G205, G182, G183, G111, C15; failures F13, F73, F81.
- **G111 Using color and pattern**: "when color differences are used to convey information within non-text content,
  patterns are included to convey the same information". Example 1 is a bar chart where each bar has a different color
  *and* pattern, and the legend uses both. Example 2 is a map that marks routes with different icons (diamond, square, circle).

## ColorBrewer: diverging schemes

- "Diverging schemes put equal emphasis on mid-range critical values and extremes at both ends … The critical class or break
  in the middle … is emphasized with light colors and low and high extremes are emphasized with dark colors that have
  contrasting hues."
- "Use the break … to represent a critical value in the data such as the mean, median, or zero."
- You can use an asymmetric scheme by dropping classes from one side of a larger scheme.
- "Qualitative schemes … are best suited to representing nominal or categorical data." Use these for source or manufacturer, not for sentiment.
- In `colorbrewer_schemes.js`, **RdBu, PuOr, BrBG and PiYG** all have `'blind':[1]`.
  The JS file does not define this flag. I read it as matching the site's "colorblind safe" filter (**inferred, not stated in the file**).

Exact values (from `colorbrewer_schemes.js`). The contrast against #ffffff was computed with the WCAG relative-luminance formula:

| Scheme / class | Hex | vs white |
|---|---|---|
| RdBu-5 neg end | #ca0020 | 5.95:1 |
| RdBu-5 light neg | #f4a582 | 1.99:1 |
| RdBu-5 mid | #f7f7f7 | 1.07:1 |
| RdBu-5 light pos | #92c5de | 1.86:1 |
| RdBu-5 pos end | #0571b0 | 5.26:1 |
| RdBu-7 ends | #b2182b / #2166ac | 6.87 / 5.90 |
| PuOr-7 ends | #b35806 / #542788 | 4.87 / 10.38 |
| BrBG-5 ends | #a6611a / #018571 | 4.83 / 4.57 |

RdBu-7 full: `#b2182b #ef8a62 #fddbc7 #f7f7f7 #d1e5f0 #67a9cf #2166ac`.
PuOr-7 full: `#b35806 #f1a340 #fee0b6 #f7f7f7 #d8daeb #998ec3 #542788`.

## Gotchas

- The light middle classes (about 1.1 to 2:1 against white) **fail 3:1** on a white background. Near-zero bars become almost invisible.
  Fix this with a darker border (`borderColor` set to the end color, `borderWidth:1`) or by not using the lightest classes for bars.
- Red against green is the classic problem pair for color vision deficiency. RdBu and PuOr avoid it, which is why they are preferred over a "RdYlGn" look.
- Color alone cannot carry the sign. Add a zero line, a signed value in the label or tooltip, and/or a pattern (G111).
- Dark mode: check the end colors again against the dark background. The values above are only for white.

## Applying this in OR Insight

- Use the **RdBu** diverging palette (or PuOr) for VADER compound, centered at 0: negative #b2182b side, positive #2166ac side,
  with the axis fixed at [-1, 1] and a visible zero gridline.
- For per-bar colors, use only the darker classes (about 4.5:1 or better), so bars and their meaning pass 1.4.11.
  Map the strength of sentiment to bar length, not to lightness.
- For real vs synthetic, use a qualitative pair *plus* a non-color cue: a pattern or hatch on the synthetic bars,
  or a "(synthetic)" suffix on the label (SC 1.4.1).
- Tick, legend and caption text must be at least 4.5:1, e.g. #444 or darker on white. Never use light grey axis text.
