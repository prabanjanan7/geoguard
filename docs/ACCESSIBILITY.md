# Accessibility (target: WCAG 2.2 AA)

| Practice | Status |
|---|---|
| Semantic landmarks (header, main, footer) | Done (P0) |
| Live region for backend status | Done (P0) |
| Automated axe checks in tests | Done (P0) |
| `eslint-plugin-jsx-a11y` strict in CI | Done (P0) |
| Keyboard-operable map and video controls | P9 |
| Visible focus, reduced-motion support | P9 |
| Colour-blind-safe damage palette plus shape/pattern | P9 |
| `aria-live` agent trace | P9 |
| Manual contrast and screen-reader pass | P10 |

jsdom cannot render canvas, so axe colour-contrast checks are incomplete in unit tests. Contrast is checked manually in P10.
