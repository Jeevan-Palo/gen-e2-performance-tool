# Gen-e2 Brand Design System — Unified Reference

Single source of truth for all Gen-e2 branded outputs (Word, PowerPoint, HTML).
Derived from the official Gen-e2 PowerPoint master templates (Light + Dark themes).

## Core Palette

### Primary Colors

| Token | Hex | RGB | Role |
|-------|-----|-----|------|
| DARK_BLUE | `#0E2841` | 14, 40, 65 | Primary dark — headings, title text, dark-theme backgrounds |
| OCEAN_BLUE | `#156082` | 21, 96, 130 | Primary accent — section accents, links, table headers, bullet dots |
| CYAN_BLUE | `#0F9ED5` | 15, 158, 213 | Secondary accent — highlights, info cards, interactive elements |

### Signal Colors

| Token | Hex | RGB | Role |
|-------|-----|-----|------|
| FOREST_GREEN | `#196B24` | 25, 107, 36 | Positive signals — achievements, mitigated risks, success |
| LIME_GREEN | `#4EA72E` | 78, 167, 46 | Light positive — progress bars, secondary success |
| WARM_ORANGE | `#E97132` | 233, 113, 50 | Caution — warnings, risks, attention-needed |
| DEEP_PURPLE | `#A02B93` | 160, 43, 147 | Decorative / accent — gradient endpoints, highlight cards |

### Neutrals

| Token | Hex | RGB | Role |
|-------|-----|-----|------|
| BLACK | `#1A1A1A` | 26, 26, 26 | Headings (light theme), bold text |
| BODY | `#374151` | 55, 65, 81 | Paragraph body text |
| MUTED | `#6B7280` | 107, 114, 128 | Source labels, dates, secondary info |
| LIGHT_MUTED | `#9CA3AF` | 156, 163, 175 | Footer secondary text, separators |
| LIGHT_GRAY | `#E8E8E8` | 232, 232, 232 | Borders, dividers, subtle backgrounds |
| CARD_BG | `#EFF6FF` | 239, 246, 255 | Light blue card background |
| LIGHT_BG | `#F9FAFB` | 249, 250, 251 | Alternating table rows, section backgrounds |
| WHITE | `#FFFFFF` | 255, 255, 255 | Backgrounds (light theme), text on dark fills |

### Interactive

| Token | Hex | RGB | Role |
|-------|-----|-----|------|
| LINK | `#467886` | 70, 120, 134 | Hyperlinks |
| LINK_VISITED | `#96607D` | 150, 96, 125 | Visited links |

## Typography

**Primary font: Montserrat** (Google Font, geometric sans-serif)
- Weights: Regular (400), SemiBold (600), Bold (700)
- Fallback stack (HTML): `Montserrat, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif`
- Fallback (DOCX): Arial (if Montserrat unavailable on the system)

### Type Scale

| Element | Size | Weight | Color |
|---------|------|--------|-------|
| Cover title | 32pt / 64 half-pts | Bold 700 | DARK_BLUE |
| Cover subtitle | 16pt / 32 half-pts | Regular 400 | MUTED |
| H1 section heading | 24pt / 48 half-pts | Bold 700 | DARK_BLUE |
| H2 sub-heading | 18pt / 36 half-pts | Bold 700 | DARK_BLUE |
| H3 sub-sub-heading | 14pt / 28 half-pts | SemiBold 600 | OCEAN_BLUE |
| Section label | 10pt / 20 half-pts | Bold 700 | Varies (uppercase, letter-spaced) |
| Body text | 11pt / 22 half-pts | Regular 400 | BODY |
| Card title | 12pt / 24 half-pts | Bold 700 | DARK_BLUE |
| Card body | 10.5pt / 21 half-pts | Regular 400 | BODY |
| Table header | 10pt / 20 half-pts | Bold 700 | WHITE (on OCEAN_BLUE bg) |
| Table cell | 10pt / 20 half-pts | Regular 400 | BODY |
| Footer | 8pt / 16 half-pts | Regular 400 | MUTED |

## Branding Elements

### Gen-e2 Logo Mark
- "Gen-" in DARK_BLUE + "e2" in OCEAN_BLUE + "™" superscript in OCEAN_BLUE

### PALO IT Signature
- "PALO" in DARK_BLUE (letter-spacing 80/2px) + "IT" in OCEAN_BLUE (same)

### Tagline
- "Crafting tech as a force for good." — italic, OCEAN_BLUE

## Functional Color Mapping

| Role | Token | Hex |
|------|-------|-----|
| Primary accent (headings, links, bullets, branding) | OCEAN_BLUE | `#156082` |
| Secondary accent (H3, left borders, subtitles) | CYAN_BLUE | `#0F9ED5` |
| Table headers, card borders | OCEAN_BLUE | `#156082` |
| Positive / success / mitigated | FOREST_GREEN | `#196B24` |
| Light positive / achievements | LIME_GREEN | `#4EA72E` |
| Warning / caution / risk | WARM_ORANGE | `#E97132` |
| Decorative gradient endpoint | DEEP_PURPLE | `#A02B93` |
| Heading text (light theme) | DARK_BLUE | `#0E2841` |
| Body text | BODY | `#374151` |
| Card backgrounds | CARD_BG | `#EFF6FF` |

## Theme Variants

### Light Theme
- Background: WHITE — Text: DARK_BLUE (headings), BODY (paragraphs)
- Accents: OCEAN_BLUE, CYAN_BLUE — Cards: CARD_BG (#EFF6FF)

### Dark Theme
- Background: DARK_BLUE (#0E2841) — Text: WHITE (headings), LIGHT_GRAY (#E8E8E8)
- Accents: CYAN_BLUE, OCEAN_BLUE — Cards: rgba(255,255,255,0.08) overlay

## Dimensions

### PowerPoint (16:9)
- Width: 13.333 in (12,192,000 EMU) — Height: 7.5 in (6,858,000 EMU)

### Word (US Letter)
- Page: 12240 × 15840 DXA (8.5 × 11 in) — Margins: 1440 DXA (1 in) — Content: 9360 DXA

## Gradient Accent Bar
- Start: OCEAN_BLUE (#156082) → Mid: CYAN_BLUE (#0F9ED5) → End: DEEP_PURPLE (#A02B93)
