# Design tokens

A design token is one named design value: a color, a font, a text size, a gap, a corner radius or a shadow. Every component of the web app reads these names and never writes a raw value, so the look is defined once and changes in one place. This is M0, step 3 of `docs/roadmap.md`.

## Files

| File | What it is |
| --- | --- |
| `tokens.json` | The single source. Edit only this file. |
| `tokens.css` | Generated. CSS custom properties for the web app. |
| `tokens.ts` | Generated. The same values for TypeScript code. |

After any edit to `tokens.json`, run `python3 tools/build_tokens.py`, then `python3 tools/check.py`. The tests fail if the generated files are out of date or if any color pair falls below its contrast floor.

To see every token on one page, run `python3 tools/build_specimen.py` and open `build/design-specimen.html` in a browser. The page shows both themes with the measured contrast ratio beside each color.

## Where the values come from

**Carried over exactly from the demo** (`demo/template.html`, the `:root` rule): the dark theme's colors, the four font stacks (Public Sans for interface and body text, Source Serif 4 for headings and for bill text), the text sizes, weights and line heights, the two shadows, the corner radii, the line-length limits and the two layout breakpoints (480 and 900 pixels). The spacing steps are the gap and padding values the demo uses.

**Two values differ from the demo, for accessibility:**

1. The focus ring on a white sheet is `#3b5f9e`. The demo used one focus color everywhere, `#9cc2ff`, which is clear on the dark ground but too faint on white. On the ground it is unchanged.
2. `fg3` (`#8a93a1`) measures 3.1 to 1 on white. That is enough for borders, icons and other marks but not for text, so components must use `fg2` for any text. The demo used this color for text in seven places.

**Proposed, not yet reviewed by the project lead:** the whole light theme. The demo has no light theme, and the roadmap asks for one. The proposal keeps the white sheets and every sheet color, and replaces the dark blue ground with the demo's pale gray (`#f1f3f6`), with softer shadows. The dark theme stays the default. The light theme applies only where `data-theme="light"` is set, and nothing sets it yet. Interface design is being worked on in a separate conversation (see `START-HERE.md`, section 4), and its decisions replace these values by editing `tokens.json`.

## How surfaces work

The design has two surfaces: the ground (the page itself) and sheets (cards that lie on it: the bill text, each finding). Components use short names only: `--bg`, `--fg`, `--fg2`, `--rule`, `--fill`, `--link`, `--primary-bg`, `--primary-fg`, `--focus`, `--support`, `--oppose`. On the ground these hold the ground's values. Inside any element with the class `sheet` they switch to the sheet's values. A component therefore looks right on either surface with no extra code.

Status colors (`--status-defect`, `--status-risk`, `--status-tradeoff`, `--status-notice`, `--status-ok`) are for use on sheets and on the tag background (`--status-tag-bg`). A status is never shown by color alone: a word always accompanies it.

## Contrast floors

Checked by `tests/test_design_tokens.py` in both themes, on both surfaces: 4.5 to 1 for text, links, and support and oppose labels; 3 to 1 for `fg3` and focus rings; 4.5 to 1 for primary button text and for each status color on a sheet and on a tag. These are the WCAG 2.2 level AA minimums.

## Not decided here

The fonts load from Google Fonts in the demo. Whether the web app serves them from its own files is decided when the app is built in M2.
