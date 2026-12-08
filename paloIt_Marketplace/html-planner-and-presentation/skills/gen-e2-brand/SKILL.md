---
name: gen-e2-brand
description: Use when resolving Gen-e2 brand colours, typography, or guidelines, or when another skill needs the canonical brand token reference.
---

# Gen-e2 Brand Design System

Canonical reference for the PALO IT Gen-e2 visual identity. All format-specific skills (docx, html, pptx) derive from this.

## When to Use

- Another skill references the brand palette or typography
- User asks about Gen-e2 colors, fonts, or brand guidelines
- Need to resolve a brand token (e.g. "what hex is OCEAN_BLUE?")

## Reference

For Claude-compatible runtimes, resolve references from the installed plugin root:

- `${CLAUDE_PLUGIN_ROOT}/skills/gen-e2-brand/brand-reference.md`
- `${CLAUDE_PLUGIN_ROOT}/skills/gen-e2-html-deck/reference/GEN_E2_TEMPLATE.md`

For other runtimes (for example GitHub Copilot), resolve the same relative paths from that runtime's plugin installation root:

- `skills/gen-e2-brand/brand-reference.md`
- `skills/gen-e2-html-deck/reference/GEN_E2_TEMPLATE.md`

Read it for:
- Core palette (primary, signal, neutral, interactive colors)
- Typography scale (font, sizes, weights per element)
- Branding elements (logo mark, PALO IT signature, tagline)
- Functional color mapping (which color for which role)
- Theme variants (light and dark)
- Dimensions (PowerPoint 16:9, Word US Letter)
- Gradient accent bar specification
