# Accessibility (target: WCAG 2.2 AA)

| Practice                                             | Status         |
| ---------------------------------------------------- | -------------- |
| Semantic landmarks (header, main, footer)            | Done (P0)      |
| Skip link to main content                            | Done (preview) |
| Keyboard-operable view navigation with current state | Done (preview) |
| Sample action feedback exposed as a status message   | Done (preview) |
| Live region for backend status                       | Done (P0)      |
| Automated axe checks in tests                        | Done (P0)      |
| `eslint-plugin-jsx-a11y` strict in CI                | Done (P0)      |
| Keyboard-operable map and video controls             | P9             |
| Reduced-motion support                               | Done (preview) |
| Visible focus styling                                | Done (preview) |
| Colour-blind-safe damage palette plus shape/pattern  | P9             |
| `aria-live` agent trace                              | P9             |
| Manual contrast and screen-reader pass               | P10            |

The current preview has no interactive geographic map or video controls. jsdom cannot render canvas, so axe colour-contrast checks are incomplete in unit tests. A manual screen-reader, keyboard, and contrast review remains outstanding.
