# Gen-e2 Template Reference

Visual specification for the Gen-e2 HTML presentation template, derived from the Gen-e2 brand design system (`plugin/skills/perf-gen-e2-brand/brand-reference.md`).

## Table of Contents

- [Brand Colour Palette](#brand-colour-palette)
    - [Primary Colours](#primary-colours)
    - [Signal Colours](#signal-colours)
    - [Neutrals](#neutrals)
    - [CSS Variables](#css-variables)
    - [Colour Application Rules](#colour-application-rules)
- [Typography](#typography)
    - [Font Stack](#font-stack)
    - [Type Scale](#type-scale)
- [Gen-e2 Logo](#gen-e2-logo)
    - [Text Logo Mark](#text-logo-mark)
    - [Logo CSS](#logo-css)
    - [PALO IT Tagline (title slide only, optional)](#palo-it-tagline-title-slide-only-optional)
    - [PALO IT Signature (cover and closing slides)](#palo-it-signature-cover-and-closing-slides)
    - [Middle-Page Footer Icons](#middle-page-footer-icons)
- [Gradient Accent Bar](#gradient-accent-bar)
- [Slide Layout Examples](#slide-layout-examples)
    - [Title Slide (Actual Master Match)](#title-slide-actual-master-match)
    - [Section Header Slide (Ocean Blue Background)](#section-header-slide-ocean-blue-background)
    - [Content Slide - Two Columns](#content-slide---two-columns)
    - [Three Cards / Pillars](#three-cards--pillars)
    - [Big Number Slide](#big-number-slide)
    - [Closing Slide (Actual Master Match)](#closing-slide-actual-master-match)
- [Do's and Don'ts](#dos-and-donts)
    - [Do](#do)
    - [Don't](#dont)

---

## Brand Colour Palette

### Primary Colours

| Name | Hex | Usage |
|------|-----|-------|
| Dark Blue | `#0E2841` | Primary dark — headings, title/ask slide backgrounds |
| Ocean Blue | `#156082` | Primary accent — section accents, links, table headers, bullet dots |
| Cyan Blue | `#0F9ED5` | Secondary accent — highlights, info cards, interactive elements |
| White | `#FFFFFF` | Light slide backgrounds, text on dark slides |

### Signal Colours

| Name | Hex | Usage |
|------|-----|-------|
| Forest Green | `#196B24` | Positive — achievements, mitigated risks, success |
| Lime Green | `#4EA72E` | Light positive — progress bars, secondary success |
| Warm Orange | `#E97132` | Caution — warnings, risks, attention-needed |
| Deep Purple | `#A02B93` | Decorative — gradient endpoint, highlight cards |

### Neutrals

| Name | Hex | Usage |
|------|-----|-------|
| Black | `#1A1A1A` | Headings (light theme), bold text |
| Body | `#374151` | Paragraph body text |
| Muted | `#6B7280` | Source labels, dates, secondary info |
| Light Gray | `#E8E8E8` | Borders, dividers |
| Card BG | `#EFF6FF` | Light blue card background |
| Light BG | `#F9FAFB` | Alternating sections |

### CSS Variables

```css
:root {
    --dark-blue: #0E2841;
    --ocean-blue: #156082;
    --cyan-blue: #0F9ED5;
    --white: #FFFFFF;
    --forest-green: #196B24;
    --lime-green: #4EA72E;
    --warm-orange: #E97132;
    --deep-purple: #A02B93;
    --black: #1A1A1A;
    --body-color: #374151;
    --muted: #6B7280;
    --light-gray: #E8E8E8;
    --card-bg: #EFF6FF;
    --light-bg: #F9FAFB;

    --bg-dark: var(--dark-blue);
    --bg-light: var(--white);
    --bg-subtle: var(--card-bg);
    --text-on-dark: var(--white);
    --text-on-light: var(--black);
    --brand-accent: var(--ocean-blue);
    --brand-accent-secondary: var(--cyan-blue);
}
```

### Colour Application Rules

- **Title slide (official master match)**: White background with top-left Gen-e2 lockup, a thin horizontal divider, a large blue-to-purple ribbon `P` form on the right, and the PALO IT/footer/badge block anchored at the bottom
- **Content slides**: White background with dark text
- **Section header slides**: Ocean Blue background (`--ocean-blue`) with white text
- **Closing slide (official master match)**: White background with the oversized ribbon `P` used as the hero graphic and a centered PALO IT + Gen-e2 lockup inside it
- **Ask slide**: Use Dark Blue background only when the deck truly ends on a decision / approval moment
- **Cards on white slides**: Use `--card-bg` (#EFF6FF) as card background
- **Accent elements** (borders, underlines, icons): Use `--ocean-blue` or `--cyan-blue`
- **Gradient accent bar**: Every slide has a 3px top bar — Ocean Blue → Cyan Blue → Deep Purple
- **Never use**: PALO IT green, beige, cream, or generic corporate blue

---

## Typography

### Font Stack

```css
:root {
    --font-heading: 'Montserrat', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    --font-body: 'Montserrat', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
}
```

For the actual middle-page template, use **Montserrat** for title and subtitle treatments, then a lighter copy face for paragraph and footer text. In the PPTX master, the branded title/subtitle placeholders use `Montserrat`, while the content and footer placeholders use `Source Sans Pro`.

For HTML output, keep headings in Montserrat and use a web-safe equivalent for copy/footer text. `Source Sans 3` is the closest browser-hosted match to `Source Sans Pro`. The official PPTX masters still carry Office theme fonts (`Aptos` / `Aptos Display`) and some footer/system references (`Calibri`) in the XML, so the HTML template should describe the rendered result rather than claim the raw theme metadata is uniform.

Google Fonts import:

```html
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap" rel="stylesheet">
```

### Type Scale

| Element | Weight | Size | Colour |
|---------|--------|------|--------|
| Main heading (label) | 600 | `clamp(0.7rem, 1.2vw, 0.95rem)` | `--ocean-blue` on light, `--cyan-blue` on dark |
| Sub-heading (insight) | 700 | `clamp(1.25rem, 3.5vw, 2.5rem)` | Inherits from slide |
| Body text | 400 | `clamp(0.75rem, 1.5vw, 1.125rem)` | `--body-color` on light, inherits on dark; use copy font on middle pages |
| Small / caption | 400 | `clamp(0.65rem, 1vw, 0.875rem)` | `--muted`; use copy font for footer/confidential text |
| Big number | 800 | `clamp(3rem, 10vw, 8rem)` | `--ocean-blue` |
| Card title | 600 | `clamp(0.85rem, 1.5vw, 1.1rem)` | `--dark-blue` |
| Card body | 400 | `clamp(0.7rem, 1.2vw, 0.95rem)` | `--body-color` |

---

## Gen-e2 Logo

### Text Logo Mark

Use a CSS-styled text element on every slide. Place it bottom-left.

```html
<div class="slide-logo">
    <span class="logo-gen">Gen-</span><span class="logo-e2">e2</span><span class="logo-tm">™</span>
</div>
```

### Logo CSS

```css
.slide-logo {
    position: absolute;
    bottom: 1.5rem;
    left: 1.5rem;
    font-family: var(--font-heading);
    font-weight: 700;
    font-size: 0.85rem;
    z-index: 10;
    opacity: 0.6;
    letter-spacing: -0.02em;
}

.logo-gen { color: var(--dark-blue); }
.logo-e2 { color: var(--ocean-blue); }
.logo-tm {
    color: var(--ocean-blue);
    font-size: 0.5em;
    vertical-align: super;
    font-weight: 400;
}

.slide-dark .logo-gen { color: var(--light-gray); }
.slide-dark .logo-e2 { color: var(--cyan-blue); }
.slide-dark .logo-tm { color: var(--cyan-blue); }

.slide-accent .logo-gen,
.slide-accent .logo-e2,
.slide-accent .logo-tm { color: var(--white); }
.slide-accent .logo-e2 { opacity: 0.8; }
```

### PALO IT Tagline (title slide only, optional)

```html
<p class="tagline">Crafting tech as a force for good.</p>
```

```css
.tagline {
    font-family: var(--font-body);
    font-style: italic;
    font-size: var(--small-size);
    color: var(--ocean-blue);
    opacity: 0.7;
    margin-top: 0.5rem;
}

.slide-dark .tagline { color: var(--cyan-blue); }
```

### PALO IT Signature (cover and closing slides)

```html
<div class="palo-signature">
    <span class="palo-word">PALO</span><span class="it-word">IT</span>
</div>
<p class="palo-tagline">Crafting tech as a force for good.</p>
```

```css
.palo-signature {
    position: absolute;
    left: var(--slide-padding);
    bottom: 1.6rem;
    display: inline-flex;
    gap: 0.2rem;
    font-family: var(--font-heading);
    font-weight: 700;
    font-size: 0.82rem;
    letter-spacing: 0.18em;
}

.palo-word { color: var(--dark-blue); }
.it-word { color: var(--ocean-blue); }

.palo-tagline {
    position: absolute;
    left: var(--slide-padding);
    bottom: 0.8rem;
    font-family: var(--font-body);
    font-style: italic;
    font-size: var(--small-size);
    color: var(--ocean-blue);
    opacity: 0.72;
}
```

### Middle-Page Footer Icons

Middle pages should use the small bottom-left PALO IT + Gen-e2 brand stack from the template, plus centered confidentiality text.

```html
<div class="content-footer-brand">
    <div class="mini-palo"><span class="palo">PALO</span><span class="it">IT</span></div>
    <div class="mini-gene2"><span class="gen">Gen-</span><span class="e2">e2</span><span class="tm">™</span></div>
</div>
<div class="content-confidential">CONFIDENTIAL - This document contains sensitive business information. Copyright © 2025 PALO IT and/or its affiliates. All rights reserved</div>
```

---

## Gradient Accent Bar

Every slide has a 3px gradient bar at the top for Gen-e2 brand identity.

```css
.slide::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: linear-gradient(90deg, var(--ocean-blue) 0%, var(--cyan-blue) 50%, var(--deep-purple) 100%);
    z-index: 20;
}
```

---

## Slide Layout Examples

### Title Slide (Actual Master Match)

```html
<section class="slide slide-light slide-cover-template" data-notes="Welcome." data-duration="1min">
    <div class="hero-p-ribbon" aria-hidden="true">
        <div class="p-stem"></div>
        <div class="inner-cut"></div>
    </div>
    <div class="brand-lockup cover-brand-lockup">
        <span class="logo-gen">Gen-</span><span class="logo-e2">e2</span><span class="logo-tm">™</span>
    </div>
    <div class="cover-divider" aria-hidden="true"></div>
    <div class="cover-footer">
        <div class="palo-mark"><span class="palo">PALO</span><span class="it">IT</span></div>
        <div class="palo-underline"></div>
        <p class="palo-tagline">Crafting tech as a force for good.</p>
    </div>
    <div class="cover-badges" aria-hidden="true">…</div>
    <div class="cover-confidential">CONFIDENTIAL …</div>
</section>
```

This slide is intentionally sparse. Unlike content slides, it should not introduce extra headings, body copy, or card layouts unless the user explicitly wants a title/version line added.

### Section Header Slide (Ocean Blue Background)

```html
<section class="slide slide-accent" data-notes="Transition." data-duration="0.5min">
    <div class="slide-content" style="justify-content: center;">
        <p class="main-heading reveal">SECTION 01</p>
        <h2 class="sub-heading reveal" style="color: var(--white);">Section title here</h2>
        <p class="reveal body-text" style="color: rgba(255,255,255,0.7); max-width: 600px;">
            Optional section description
        </p>
    </div>
    <div class="slide-logo">
        <span class="logo-gen">Gen-</span><span class="logo-e2">e2</span><span class="logo-tm">™</span>
    </div>
</section>
```

### Content Slide — Two Columns

```html
<section class="slide slide-light" data-notes="Comparison." data-duration="2min">
    <div class="slide-content">
        <p class="main-heading reveal">COMPARISON</p>
        <h2 class="sub-heading reveal">Option A costs less but Option B scales further</h2>
        <div class="two-column reveal">
            <div class="column">
                <h3 class="card-title">Option A</h3>
                <p class="body-text">Description with key trade-offs.</p>
            </div>
            <div class="column">
                <h3 class="card-title">Option B</h3>
                <p class="body-text">Description with key trade-offs.</p>
            </div>
        </div>
    </div>
    <div class="slide-logo">
        <span class="logo-gen">Gen-</span><span class="logo-e2">e2</span><span class="logo-tm">™</span>
    </div>
</section>
```

### Three Cards / Pillars

```html
<section class="slide slide-light" data-notes="Pillars." data-duration="2min">
    <div class="slide-content">
        <p class="main-heading reveal">STRATEGIC PILLARS</p>
        <h2 class="sub-heading reveal">Three focus areas to drive growth</h2>
        <div class="card-grid reveal">
            <div class="card">
                <div class="card-icon" style="color: var(--ocean-blue);">01</div>
                <h3 class="card-title">Pillar One</h3>
                <p class="card-body">Brief description.</p>
            </div>
            <div class="card">
                <div class="card-icon" style="color: var(--cyan-blue);">02</div>
                <h3 class="card-title">Pillar Two</h3>
                <p class="card-body">Brief description.</p>
            </div>
            <div class="card">
                <div class="card-icon" style="color: var(--warm-orange);">03</div>
                <h3 class="card-title">Pillar Three</h3>
                <p class="card-body">Brief description.</p>
            </div>
        </div>
    </div>
    <div class="slide-logo">
        <span class="logo-gen">Gen-</span><span class="logo-e2">e2</span><span class="logo-tm">™</span>
    </div>
</section>
```

### Big Number Slide

```html
<section class="slide slide-light" data-notes="Impact stat." data-duration="1.5min">
    <div class="slide-content" style="text-align: center; align-items: center;">
        <p class="main-heading reveal">IMPACT</p>
        <div class="big-number reveal">$40M</div>
        <h2 class="sub-heading reveal" style="font-size: var(--h3-size);">
            Revenue at risk if we don't act by Q2
        </h2>
    </div>
    <div class="slide-logo">
        <span class="logo-gen">Gen-</span><span class="logo-e2">e2</span><span class="logo-tm">™</span>
    </div>
</section>
```

### Closing Slide (Actual Master Match)

```html
<section class="slide slide-light slide-closing-template" data-notes="Close and leave contact details." data-duration="1min">
    <div class="end-p-ribbon" aria-hidden="true">
        <div class="p-stem"></div>
        <div class="inner-cut"></div>
    </div>
    <div class="end-brand-cluster">
        <div class="palo-mark"><span class="palo">PALO</span><span class="it">IT</span></div>
        <div class="brand-lockup"><span class="logo-gen">Gen-</span><span class="logo-e2">e2</span><span class="logo-tm">™</span></div>
    </div>
</section>
```

If the deck is a decision deck, use a dark “THE ASK” slide before this closing slide rather than replacing the ask entirely. The actual closing slide itself is almost logo-only and should stay visually quiet.

---

## Do's and Don'ts

### Do

- Use the Gen-e2 text logo on every slide (bottom-left)
- Include the gradient accent bar on every slide (auto via CSS `::before`)
- Match the official master on cover and closing slides with the large ribbon `P`, minimal text, and the exact lockup hierarchy shown in the real PPTX template
- Vary slide backgrounds intentionally: white for content, Ocean Blue for section headers, Dark Blue only for emphasis or explicit ask slides
- Use Montserrat for visible slide content; treat other font references in PPTX metadata as implementation detail, not brand direction
- Use the dual-heading system on every slide
- Use brand colours for visual variety on content slides, but keep the master-matched cover/closing focused on black, white, and the blue-to-purple ribbon gradient

### Don't

- Don't use PALO IT green — this is Gen-e2, not PALO IT
- Don't color the `e2` mark purple on light slides — it should stay Ocean Blue in the Gen-e2 lockup
- Don't skip the gradient accent bar
- Don't put the logo in the top-right or center
- Don't make all slides the same background colour
- Don't use more than 2 accent colours per slide
- Don't make the main-heading larger than the sub-heading
