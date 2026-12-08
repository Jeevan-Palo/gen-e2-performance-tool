# HTML Architecture Reference — Gen-e2

Complete boilerplate for self-contained HTML presentations with Gen-e2 branding. Copy this structure as the starting point, then customise content per the Gen-e2 template specification.

## Table of Contents

- [Full HTML Boilerplate](#full-html-boilerplate)
- [Key Architecture Notes](#key-architecture-notes)
    - [Dual-Mode Architecture](#dual-mode-architecture)
    - [Viewport Fitting (Presentation Mode)](#viewport-fitting-presentation-mode)
    - [Gen-e2 Brand Differentiators vs PALO IT](#gen-e2-brand-differentiators-vs-palo-it)
    - [Navigation](#navigation)
    - [Reveal Animations](#reveal-animations)
    - [Speaker Notes](#speaker-notes)
    - [Checklist](#checklist)

### Boilerplate Section Jump Labels

Use file search for these markers inside the boilerplate block:

- `SECTION 1: CSS VARIABLES`
- `SECTION 2: RESET & DOCUMENT MODE (DEFAULT)`
- `SECTION 3: GRADIENT ACCENT BAR`
- `SECTION 4: SLIDE BACKGROUNDS`
- `SECTION 5: DUAL HEADING SYSTEM`
- `SECTION 6: BODY, CARDS & LAYOUT`
- `SECTION 7: GEN-E2 LOGO`
- `SECTION 8: NAVIGATION & MODE TOGGLE`
- `SECTION 9: ANIMATIONS`
- `SECTION 10: RESPONSIVE`
- `SECTION 11: PRINT / PDF EXPORT`

---

## Full HTML Boilerplate

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Presentation Title</title>
    <meta name="description" content="Presentation description">

    <!-- Google Fonts: Montserrat -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap" rel="stylesheet">

    <style>
        /* ═══════════════════════════════════════
           SECTION 1: CSS VARIABLES
           ═══════════════════════════════════════ */

        :root {
            /* Gen-e2 Brand Palette */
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
            --light-muted: #9CA3AF;
            --light-gray: #E8E8E8;
            --card-bg: #EFF6FF;
            --light-bg: #F9FAFB;

            /* Semantic Colours */
            --bg-dark: var(--dark-blue);
            --bg-light: var(--white);
            --bg-subtle: var(--card-bg);
            --text-on-dark: var(--white);
            --text-on-light: var(--black);
            --brand-accent: var(--ocean-blue);
            --brand-accent-secondary: var(--cyan-blue);

            /* Typography — Montserrat only */
            --font-heading: 'Montserrat', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            --font-body: 'Montserrat', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;

            /* Type Scale */
            --title-size: clamp(1.75rem, 5vw, 4rem);
            --main-heading-size: clamp(0.7rem, 1.2vw, 0.95rem);
            --sub-heading-size: clamp(1.25rem, 3.5vw, 2.5rem);
            --h3-size: clamp(1rem, 2.5vw, 1.5rem);
            --body-size: clamp(0.75rem, 1.5vw, 1.125rem);
            --small-size: clamp(0.65rem, 1vw, 0.875rem);
            --big-number-size: clamp(3rem, 10vw, 8rem);

            /* Spacing */
            --slide-padding: clamp(2rem, 5vw, 5rem);
            --content-gap: clamp(0.75rem, 2vw, 2rem);
        }

        /* ═══════════════════════════════════════
           SECTION 2: RESET & DOCUMENT MODE (DEFAULT)
           ═══════════════════════════════════════ */

        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

        html, body {
            height: 100%;
            overflow-x: hidden;
        }

        body {
            font-family: var(--font-body);
            font-weight: 400;
            background: #F0F2F5;
            color: var(--body-color);
            -webkit-font-smoothing: antialiased;
        }

        /* Document mode: slides render as centered cards */
        .slide {
            width: 960px;
            min-height: 540px;
            margin: 32px auto;
            background: var(--bg-light);
            border-radius: 12px;
            box-shadow: 0 8px 32px rgba(14, 40, 65, 0.12);
            overflow: hidden;
            display: flex;
            flex-direction: column;
            position: relative;
        }

        .slide-content {
            flex: 1;
            display: flex;
            flex-direction: column;
            justify-content: center;
            max-height: 100%;
            overflow: hidden;
            padding: var(--slide-padding);
        }

        /* ═══════════════════════════════════════
           SECTION 3: GRADIENT ACCENT BAR
           ═══════════════════════════════════════ */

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

        /* ═══════════════════════════════════════
           SECTION 4: SLIDE BACKGROUNDS
           ═══════════════════════════════════════ */

        .slide-dark {
            background: var(--bg-dark);
            color: var(--text-on-dark);
        }

        .slide-light {
            background: var(--bg-light);
            color: var(--text-on-light);
        }

        .slide-accent {
            background: var(--brand-accent);
            color: var(--text-on-dark);
        }

        /* ═══════════════════════════════════════
           SECTION 5: DUAL HEADING SYSTEM
           ═══════════════════════════════════════ */

        .main-heading {
            font-family: var(--font-heading);
            font-weight: 600;
            font-size: var(--main-heading-size);
            text-transform: uppercase;
            letter-spacing: 0.15em;
            color: var(--brand-accent);
            margin-bottom: 0.5rem;
        }

        .slide-dark .main-heading { color: var(--cyan-blue); }
        .slide-accent .main-heading { color: rgba(255, 255, 255, 0.7); }

        .sub-heading {
            font-family: var(--font-heading);
            font-weight: 700;
            font-size: var(--sub-heading-size);
            line-height: 1.2;
            margin-bottom: var(--content-gap);
            color: var(--dark-blue);
        }

        .slide-dark .sub-heading { color: var(--white); }
        .slide-accent .sub-heading { color: var(--white); }

        /* ═══════════════════════════════════════
           SECTION 6: BODY, CARDS & LAYOUT
           ═══════════════════════════════════════ */

        .body-text {
            font-family: var(--font-body);
            font-size: var(--body-size);
            line-height: 1.6;
            color: var(--body-color);
        }

        .slide-dark .body-text,
        .slide-accent .body-text {
            color: rgba(255, 255, 255, 0.8);
        }

        .body-content {
            margin-top: var(--content-gap);
            max-width: 700px;
        }

        .two-column {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: var(--content-gap);
            margin-top: var(--content-gap);
        }

        .column {
            padding: clamp(1rem, 2vw, 1.5rem);
            background: var(--bg-subtle);
            border-radius: 12px;
            border-left: 3px solid var(--brand-accent);
        }

        .card-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: var(--content-gap);
            margin-top: var(--content-gap);
        }

        .card {
            background: var(--bg-subtle);
            border-radius: 12px;
            padding: clamp(1rem, 2vw, 1.5rem);
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }

        .card-icon {
            font-family: var(--font-heading);
            font-weight: 800;
            font-size: clamp(1.5rem, 3vw, 2rem);
        }

        .card-title {
            font-family: var(--font-heading);
            font-weight: 600;
            font-size: clamp(0.85rem, 1.5vw, 1.1rem);
            color: var(--dark-blue);
        }

        .card-body {
            font-family: var(--font-body);
            font-size: clamp(0.7rem, 1.2vw, 0.95rem);
            color: var(--body-color);
            opacity: 0.85;
            line-height: 1.5;
        }

        .big-number {
            font-family: var(--font-heading);
            font-weight: 800;
            font-size: var(--big-number-size);
            color: var(--brand-accent);
            line-height: 1;
            margin: var(--content-gap) 0;
        }

        /* Table of Contents */
        .toc-list {
            display: flex;
            flex-direction: column;
            gap: clamp(0.5rem, 1.5vw, 1rem);
            margin-top: var(--content-gap);
            max-width: 600px;
        }

        .toc-item {
            display: flex;
            align-items: baseline;
            gap: 1.5rem;
            padding: 0.75rem 0;
            border-bottom: 1px solid rgba(21, 96, 130, 0.15);
        }

        .toc-number {
            font-family: var(--font-heading);
            font-weight: 700;
            font-size: clamp(1.5rem, 3vw, 2rem);
            color: var(--brand-accent);
            min-width: 2.5rem;
        }

        .toc-label {
            font-family: var(--font-body);
            font-size: var(--body-size);
            color: var(--body-color);
        }

        /* Bullet list (max 4 items) */
        .slide-list {
            list-style: none;
            margin-top: var(--content-gap);
            display: flex;
            flex-direction: column;
            gap: 0.75rem;
        }

        .slide-list li {
            font-family: var(--font-body);
            font-size: var(--body-size);
            line-height: 1.5;
            padding-left: 1.5rem;
            position: relative;
        }

        .slide-list li::before {
            content: '';
            position: absolute;
            left: 0;
            top: 0.6em;
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: var(--brand-accent);
        }

        /* ═══════════════════════════════════════
           SECTION 7: GEN-E2 LOGO
           ═══════════════════════════════════════ */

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

        .tagline {
            font-family: var(--font-body);
            font-style: italic;
            font-size: var(--small-size);
            color: var(--ocean-blue);
            opacity: 0.7;
            margin-top: 0.5rem;
        }

        .slide-dark .tagline { color: var(--cyan-blue); }

        .content-template .slide-content {
            padding-bottom: calc(var(--slide-padding) + 2.75rem);
        }

        .content-template .main-heading {
            color: var(--deep-purple);
            font-size: clamp(1rem, 1.7vw, 1.45rem);
            letter-spacing: 0.04em;
            margin-bottom: 0.85rem;
        }

        .content-template .sub-heading {
            color: #000000;
            font-size: clamp(2rem, 3.9vw, 3.15rem);
            letter-spacing: -0.03em;
            margin-bottom: 1.55rem;
        }

        .content-template .body-text,
        .content-template .slide-list li,
        .content-template .card-body,
        .content-template .quote-attribution {
            font-family: 'Source Sans 3', 'Segoe UI', Arial, sans-serif;
            color: #111111;
        }

        .content-footer-brand {
            position: absolute;
            left: 2.9rem;
            bottom: 1rem;
            z-index: 12;
            display: flex;
            flex-direction: column;
            gap: 0.1rem;
            color: #0B1118;
        }

        .mini-palo {
            display: inline-flex;
            align-items: flex-start;
            gap: 0.08rem;
            font-family: var(--font-heading);
            font-weight: 500;
            line-height: 0.9;
        }

        .mini-palo .palo {
            font-size: 1.3rem;
            letter-spacing: -0.07em;
        }

        .mini-palo .it {
            font-size: 0.68rem;
            color: rgba(0,0,0,0.45);
            padding-top: 0.08rem;
        }

        .mini-gene2 {
            font-family: var(--font-heading);
            font-weight: 700;
            font-size: 0.66rem;
            letter-spacing: -0.04em;
        }

        .mini-gene2 .gen { color: #000000; }
        .mini-gene2 .e2 {
            background: linear-gradient(90deg, #5667CC 0%, var(--deep-purple) 100%);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
        }
        .mini-gene2 .tm {
            color: rgba(0,0,0,0.55);
            font-size: 0.42em;
            vertical-align: super;
            font-weight: 600;
        }

        .content-confidential {
            position: absolute;
            left: 50%;
            bottom: 0.22rem;
            transform: translateX(-50%);
            z-index: 12;
            font-family: 'Source Sans 3', 'Segoe UI', Arial, sans-serif;
            font-size: 0.62rem;
            color: rgba(0,0,0,0.34);
            white-space: nowrap;
        }

        /* Optional helpers when matching the official PPTX title/closing masters */
        .brand-lockup {
            position: absolute;
            z-index: 12;
            font-family: var(--font-heading);
            font-weight: 700;
            letter-spacing: -0.045em;
        }

        .brand-lockup .logo-gen { color: #000000; }
        .brand-lockup .logo-e2 {
            background: linear-gradient(90deg, #5667CC 0%, var(--deep-purple) 100%);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
        }
        .brand-lockup .logo-tm {
            color: #000000;
            font-size: 0.26em;
            vertical-align: super;
            font-weight: 600;
            margin-left: 0.08em;
        }

        .cover-brand-lockup {
            top: 3.15rem;
            left: 4.95rem;
            font-size: clamp(2.8rem, 5.4vw, 4.8rem);
        }

        .cover-divider {
            position: absolute;
            left: 5rem;
            right: 19.2rem;
            top: 9.15rem;
            height: 2px;
            background: rgba(15, 17, 24, 0.82);
            z-index: 11;
        }

        .hero-p-ribbon,
        .end-p-ribbon {
            position: absolute;
            inset: 0;
            pointer-events: none;
            z-index: 1;
        }

        .hero-p-ribbon::before,
        .hero-p-ribbon::after,
        .end-p-ribbon::before,
        .end-p-ribbon::after {
            content: '';
            position: absolute;
            background: linear-gradient(90deg, #5667CC 0%, var(--deep-purple) 100%);
        }

        .hero-p-ribbon::before {
            top: -2.2rem;
            right: -1.9rem;
            width: 40rem;
            height: 6rem;
            border-bottom-left-radius: 5rem;
        }

        .hero-p-ribbon::after {
            top: 0.85rem;
            right: -6.15rem;
            width: 43rem;
            height: 34rem;
            border-radius: 15rem;
            box-shadow: inset 0 0 0 6.05rem #ffffff;
        }

        .hero-p-ribbon .p-stem,
        .end-p-ribbon .p-stem {
            position: absolute;
            background: linear-gradient(180deg, var(--deep-purple) 0%, #8d27d7 100%);
            border-top-left-radius: 4rem;
            border-top-right-radius: 4rem;
        }

        .hero-p-ribbon .p-stem {
            left: 58.6%;
            bottom: -6.35rem;
            width: 10.15rem;
            height: 18.25rem;
        }

        .hero-p-ribbon .inner-cut,
        .end-p-ribbon .inner-cut {
            position: absolute;
            background: #ffffff;
        }

        .hero-p-ribbon .inner-cut {
            top: 2.95rem;
            right: 2.65rem;
            width: 31.7rem;
            height: 24.3rem;
            border-radius: 0 11.9rem 11.9rem 0;
        }

        .cover-footer {
            position: absolute;
            left: 5.15rem;
            bottom: 1.65rem;
            z-index: 12;
        }

        .palo-mark {
            display: inline-flex;
            align-items: flex-start;
            gap: 0.18rem;
            font-family: var(--font-heading);
            font-weight: 500;
            line-height: 0.9;
            color: #0B1118;
        }

        .palo-mark .palo {
            font-size: 3.2rem;
            letter-spacing: -0.07em;
        }

        .palo-mark .it {
            font-size: 1.65rem;
            color: rgba(0, 0, 0, 0.5);
            letter-spacing: -0.02em;
            padding-top: 0.2rem;
        }

        .palo-underline {
            width: 9.1rem;
            height: 0.34rem;
            margin: 0.8rem 0 0.95rem;
            border-radius: 999px;
            background: linear-gradient(90deg, #5667CC 0%, var(--deep-purple) 100%);
        }

        .palo-tagline {
            font-family: var(--font-body);
            max-width: 10.8rem;
            font-size: 0.84rem;
            line-height: 1.15;
            color: #0B1118;
            font-weight: 600;
        }

        .cover-badges {
            position: absolute;
            right: 4.8rem;
            bottom: 1.75rem;
            display: flex;
            align-items: flex-end;
            gap: 2.5rem;
            z-index: 12;
            color: #0B1118;
        }

        .cover-confidential {
            position: absolute;
            left: 50%;
            bottom: 0.15rem;
            transform: translateX(-50%);
            font-size: 0.64rem;
            line-height: 1;
            color: rgba(0,0,0,0.32);
            white-space: nowrap;
            z-index: 12;
        }

        .end-p-ribbon::before {
            top: -2rem;
            left: 22.5rem;
            width: 33rem;
            height: 6.1rem;
            border-bottom-left-radius: 5rem;
        }

        .end-p-ribbon::after {
            top: -0.65rem;
            left: 21.6rem;
            width: 37.8rem;
            height: 35.3rem;
            border-radius: 18rem;
            box-shadow: inset 0 0 0 6.25rem #ffffff;
        }

        .end-p-ribbon .p-stem {
            left: 24.9rem;
            bottom: -7.15rem;
            width: 10.1rem;
            height: 18.5rem;
        }

        .end-p-ribbon .inner-cut {
            top: 4.1rem;
            right: 4.2rem;
            width: 26.9rem;
            height: 21.8rem;
            border-radius: 0 11.2rem 11.2rem 0;
        }

        .end-brand-cluster {
            position: absolute;
            top: 8.1rem;
            left: 50%;
            transform: translateX(-50%);
            z-index: 12;
            display: flex;
            flex-direction: column;
            align-items: flex-start;
            gap: 1.25rem;
        }

        .end-brand-cluster .palo-mark {
            transform: scale(1.34);
            transform-origin: left top;
        }

        .end-brand-cluster .brand-lockup {
            position: static;
            font-size: 4.3rem;
        }

        /* ═══════════════════════════════════════
           SECTION 8: NAVIGATION & MODE TOGGLE
           ═══════════════════════════════════════ */

        /* Mode toggle button — always visible */
        .mode-toggle {
            position: fixed;
            top: 1rem;
            right: 1rem;
            z-index: 3000;
            padding: 0.5rem 1rem;
            border-radius: 8px;
            border: 1px solid rgba(128, 128, 128, 0.3);
            background: rgba(14, 40, 65, 0.85);
            backdrop-filter: blur(8px);
            color: var(--white);
            font-family: var(--font-heading);
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            letter-spacing: 0.5px;
            transition: all 0.2s;
        }

        .mode-toggle:hover {
            background: rgba(14, 40, 65, 0.95);
            transform: scale(1.05);
        }

        /* Navigation footer — hidden in document mode */
        .nav {
            position: fixed;
            bottom: 1.5rem;
            left: 0;
            right: 0;
            display: none;
            align-items: center;
            justify-content: center;
            gap: 16px;
            z-index: 1000;
        }

        .nav button {
            background: rgba(128, 128, 128, 0.15);
            color: var(--text-on-light);
            border: 1px solid rgba(128, 128, 128, 0.3);
            backdrop-filter: blur(8px);
            padding: 8px 16px;
            border-radius: 6px;
            font-size: 13px;
            font-family: var(--font-heading);
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
        }

        .nav button:hover:not(:disabled) {
            background: rgba(128, 128, 128, 0.35);
        }

        .nav button:active { transform: scale(0.95); }
        .nav button:disabled { opacity: 0.3; cursor: not-allowed; }

        /* Dot scrollbar */
        .slide-jump {
            display: flex;
            gap: 4px;
            align-items: center;
        }

        .slide-jump .dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: rgba(128, 128, 128, 0.4);
            cursor: pointer;
            transition: all 0.2s;
        }

        .slide-jump .dot.active {
            width: 24px;
            border-radius: 4px;
            background: var(--cyan-blue);
        }

        .slide-jump .dot:hover:not(.active) { background: rgba(128, 128, 128, 0.7); }

        /* Page counter */
        .nav .progress {
            font-size: 13px;
            font-family: var(--font-heading);
            font-weight: 500;
            font-variant-numeric: tabular-nums;
            opacity: 0.6;
            min-width: 3em;
            text-align: left;
        }

        /* Top progress bar — hidden in document mode */
        .progress-bar {
            position: fixed;
            top: 0;
            left: 0;
            height: 3px;
            background: linear-gradient(90deg, var(--ocean-blue), var(--cyan-blue), var(--deep-purple));
            width: 0%;
            z-index: 1000;
            transition: width 0.3s;
            display: none;
        }

        /* Speaker Notes Panel */
        .notes-panel {
            position: fixed;
            bottom: 0;
            left: 0;
            right: 0;
            background: rgba(14, 40, 65, 0.95);
            backdrop-filter: blur(12px);
            padding: 1.25rem 2rem;
            transform: translateY(100%);
            transition: transform 0.3s ease;
            z-index: 2000;
            max-height: 40vh;
            overflow-y: auto;
            border-top: 2px solid var(--cyan-blue);
        }

        .notes-panel.open { transform: translateY(0); }

        .notes-panel h4 {
            color: var(--cyan-blue);
            margin: 0 0 0.5rem 0;
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            font-family: var(--font-heading);
        }

        .notes-panel p {
            color: rgba(255, 255, 255, 0.85);
            margin: 0;
            line-height: 1.7;
            font-size: var(--body-size);
            font-family: var(--font-body);
        }

        .notes-panel .next-slide {
            margin-top: 1rem;
            padding-top: 1rem;
            border-top: 1px solid rgba(255, 255, 255, 0.1);
            color: rgba(255, 255, 255, 0.5);
            font-size: var(--small-size);
        }

        /* ═══════════════════════════════════════
           SECTION 8b: PRESENTATION MODE (ACTIVE)
           ═══════════════════════════════════════ */

        html.presentation-mode {
            scroll-snap-type: y mandatory;
            scroll-behavior: smooth;
            overflow-x: hidden;
        }

        html.presentation-mode body {
            background: var(--bg-light);
            overflow-x: hidden;
        }

        html.presentation-mode .slide {
            width: 100vw;
            max-width: 100vw;
            height: 100vh;
            height: 100dvh;
            min-height: 100vh;
            margin: 0;
            border-radius: 0;
            box-shadow: none;
            overflow: hidden;
            scroll-snap-align: start;
        }

        html.presentation-mode .nav {
            display: flex;
        }

        html.presentation-mode .progress-bar {
            display: block;
        }

        /* ═══════════════════════════════════════
           SECTION 9: ANIMATIONS
           ═══════════════════════════════════════ */

        .reveal {
            opacity: 0;
            transform: translateY(20px);
            transition: opacity 0.6s ease, transform 0.6s ease;
        }

        .visible .reveal { opacity: 1; transform: translateY(0); }
        .visible .reveal:nth-child(1) { transition-delay: 0.1s; }
        .visible .reveal:nth-child(2) { transition-delay: 0.2s; }
        .visible .reveal:nth-child(3) { transition-delay: 0.3s; }
        .visible .reveal:nth-child(4) { transition-delay: 0.4s; }
        .visible .reveal:nth-child(5) { transition-delay: 0.5s; }
        .visible .reveal:nth-child(6) { transition-delay: 0.6s; }

        /* ═══════════════════════════════════════
           SECTION 10: RESPONSIVE
           ═══════════════════════════════════════ */

        @media (max-height: 700px) {
            :root {
                --slide-padding: clamp(1rem, 3vw, 3rem);
                --sub-heading-size: clamp(1.1rem, 3vw, 2rem);
            }
        }

        @media (max-height: 600px) {
            :root {
                --sub-heading-size: clamp(1rem, 2.5vw, 1.75rem);
                --body-size: clamp(0.7rem, 1.2vw, 0.95rem);
            }
            .nav { display: none !important; }
        }

        @media (max-height: 500px) {
            :root {
                --sub-heading-size: clamp(0.9rem, 2vw, 1.5rem);
                --slide-padding: clamp(0.5rem, 2vw, 1.5rem);
            }
        }

        @media (max-width: 768px) {
            .two-column { grid-template-columns: 1fr; }
            .card-grid { grid-template-columns: 1fr; }
        }

        @media (prefers-reduced-motion: reduce) {
            .reveal { opacity: 1; transform: none; transition: none; }
        }

        /* ═══════════════════════════════════════
           SECTION 11: PRINT / PDF EXPORT
           ═══════════════════════════════════════ */

        @media print {
            .slide { height: 100vh; page-break-after: always; }
            .nav, .progress-bar,
            .notes-panel, .mode-toggle { display: none !important; }
            .reveal { opacity: 1; transform: none; }
        }
    </style>
</head>
<body>

    <!-- Mode Toggle -->
    <button class="mode-toggle" id="modeToggle" title="Switch to presentation mode (P)">&#9654; Present</button>

    <!-- Top Progress Bar -->
    <div class="progress-bar" id="progressBar"></div>

    <!-- ═══════════════════════════════════════
         SLIDES GO HERE
         Each slide is a <section class="slide">
         ═══════════════════════════════════════ -->

    <!-- Slide 1: Title (actual master match) -->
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

    <!-- More slides... -->

    <!-- Navigation Footer (visible in presentation mode only) -->
    <div class="nav" id="navBar">
        <button id="prevBtn" title="Previous (Left Arrow)">&#8592; Prev</button>
        <div class="slide-jump" id="dots"></div>
        <button id="nextBtn" title="Next (Right Arrow)">Next &#8594;</button>
        <span class="progress" id="progressInfo">1 / 1</span>
    </div>

    <!-- Speaker Notes Panel -->
    <div class="notes-panel" id="notesPanel">
        <h4>Speaker Notes</h4>
        <p id="notesContent">Press N to toggle notes.</p>
        <div class="next-slide" id="nextSlidePreview">Next: ...</div>
    </div>

    <script>
        /* ═══════════════════════════════════════
           DUAL-MODE SLIDE ENGINE
           Document mode (default) ↔ Presentation mode (toggle)
           ═══════════════════════════════════════ */
        (() => {
            'use strict';

            const slides = document.querySelectorAll('.slide');
            const total = slides.length;
            let current = 0;
            let presenting = false;

            const toggle = document.getElementById('modeToggle');
            const prevBtn = document.getElementById('prevBtn');
            const nextBtn = document.getElementById('nextBtn');
            const progressBar = document.getElementById('progressBar');
            const progressInfo = document.getElementById('progressInfo');
            const notesContent = document.getElementById('notesContent');
            const nextSlidePreview = document.getElementById('nextSlidePreview');
            const notesPanel = document.getElementById('notesPanel');

            // Generate dot scrollbar
            const dotsContainer = document.getElementById('dots');
            for (let i = 0; i < total; i++) {
                const d = document.createElement('div');
                d.className = 'dot';
                d.onclick = () => go(i);
                dotsContainer.appendChild(d);
            }
            const dots = dotsContainer.querySelectorAll('.dot');

            function findClosestSlide() {
                const mid = window.innerHeight / 2;
                let best = 0, bestDist = Infinity;
                slides.forEach((s, i) => {
                    const r = s.getBoundingClientRect();
                    const dist = Math.abs(r.top + r.height / 2 - mid);
                    if (dist < bestDist) { bestDist = dist; best = i; }
                });
                return best;
            }

            function enterPresentation() {
                presenting = true;
                current = findClosestSlide();
                document.documentElement.style.scrollBehavior = 'auto';
                document.documentElement.classList.add('presentation-mode');
                toggle.innerHTML = '&#10005; Exit';
                toggle.title = 'Exit presentation mode (Esc)';
                requestAnimationFrame(() => requestAnimationFrame(() => {
                    window.scrollTo(0, slides[current].offsetTop);
                    document.documentElement.style.scrollBehavior = '';
                    update();
                }));
            }

            function exitPresentation() {
                presenting = false;
                document.documentElement.classList.remove('presentation-mode');
                toggle.innerHTML = '&#9654; Present';
                toggle.title = 'Switch to presentation mode (P)';
            }

            function go(index) {
                current = Math.max(0, Math.min(index, total - 1));
                slides[current].scrollIntoView({ behavior: 'smooth' });
                update();
            }

            function update() {
                prevBtn.disabled = current === 0;
                nextBtn.disabled = current === total - 1;
                Array.from(dots).forEach((d, i) => d.classList.toggle('active', i === current));
                const pct = ((current + 1) / total) * 100;
                progressBar.style.width = pct + '%';
                progressInfo.textContent = (current + 1) + ' / ' + total;

                // Speaker notes
                const slide = slides[current];
                notesContent.textContent = slide?.dataset?.notes || 'No notes for this slide.';
                const nextSlide = slides[current + 1];
                nextSlidePreview.textContent = nextSlide
                    ? 'Next: ' + (nextSlide.querySelector('.sub-heading, h1, h2')?.textContent?.trim() || 'Untitled')
                    : 'End of presentation';

                // Adapt nav colours to slide background
                const isDark = slide.classList.contains('slide-dark') || slide.classList.contains('slide-accent');
                for (const btn of document.querySelectorAll('.nav button')) {
                    btn.style.color = isDark ? 'var(--text-on-dark)' : 'var(--text-on-light)';
                    btn.style.borderColor = isDark ? 'rgba(255,255,255,0.2)' : 'rgba(0,0,0,0.15)';
                    btn.style.background = isDark ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.06)';
                }
                Array.from(dots).forEach(d => {
                    if (!d.classList.contains('active'))
                        d.style.background = isDark ? 'rgba(255,255,255,0.3)' : 'rgba(0,0,0,0.25)';
                    else
                        d.style.background = '';
                });
                progressInfo.style.color = isDark ? 'var(--text-on-dark)' : 'var(--text-on-light)';
            }

            // Observe slides for reveal animations and current-slide tracking
            const observer = new IntersectionObserver(entries => {
                for (const entry of entries) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('visible');
                        const idx = Array.from(slides).indexOf(entry.target);
                        if (idx !== -1) { current = idx; update(); }
                    }
                }
            }, { threshold: 0.5 });
            for (const slide of slides) observer.observe(slide);

            // Mode toggle
            toggle.addEventListener('click', () => presenting ? exitPresentation() : enterPresentation());

            // Navigation buttons
            prevBtn.addEventListener('click', () => go(current - 1));
            nextBtn.addEventListener('click', () => go(current + 1));

            // Keyboard
            document.addEventListener('keydown', e => {
                if (!presenting && (e.key === 'p' || e.key === 'P')) { enterPresentation(); return; }
                if (!presenting) return;
                switch (e.key) {
                    case 'ArrowDown': case ' ': case 'ArrowRight':
                        e.preventDefault(); go(current + 1); break;
                    case 'ArrowUp': case 'ArrowLeft':
                        e.preventDefault(); go(current - 1); break;
                    case 'n': case 'N':
                        notesPanel.classList.toggle('open'); break;
                    case 'f': case 'F':
                        if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
                        else document.exitFullscreen?.();
                        break;
                    case 'Escape':
                        notesPanel.classList.remove('open');
                        exitPresentation();
                        break;
                }
            });

            // Touch swipe (presentation mode only)
            let startY = 0;
            document.addEventListener('touchstart', e => { startY = e.touches[0].clientY; }, { passive: true });
            document.addEventListener('touchend', e => {
                if (!presenting) return;
                const dy = startY - e.changedTouches[0].clientY;
                if (Math.abs(dy) > 50) dy > 0 ? go(current + 1) : go(current - 1);
            }, { passive: true });

            // Initial state
            if (slides[0]) slides[0].classList.add('visible');
            update();
        })();
    </script>
</body>
</html>
```

---

## Key Architecture Notes

### Dual-Mode Architecture

The deck supports two modes:

| Mode | Default | Trigger | Layout |
|------|---------|---------|--------|
| **Document** | Yes | Page load | 960px centered cards, grey background, scroll freely |
| **Presentation** | No | Click "▶ Present" or press `P` | Full viewport slides, scroll-snap, nav controls visible |

Presentation mode is toggled via `html.presentation-mode` CSS class. The JS engine:
1. Finds the closest visible slide when entering presentation mode
2. Uses double `requestAnimationFrame` + `scrollTo` for reliable snap after layout recalculation
3. Temporarily disables `scroll-behavior: smooth` during mode transition to prevent animation glitches

### Viewport Fitting (Presentation Mode)

Every slide MUST fit exactly within the viewport when in presentation mode. No scrolling within slides.

Critical CSS (applied via `.presentation-mode`):
- `html.presentation-mode { scroll-snap-type: y mandatory; }`
- `html.presentation-mode .slide { width: 100vw; max-width: 100vw; height: 100vh; height: 100dvh; overflow: hidden; scroll-snap-align: start; }`

In document mode, slides render as 960px cards with `min-height: 540px`.

If content does not fit, **split into multiple slides**. Never add `overflow: auto` or `overflow-y: scroll`.

### Gen-e2 Brand Differentiators vs PALO IT

| Feature | PALO IT | Gen-e2 |
|---------|---------|--------|
| Dark background | `#191919` (near black) | `#0E2841` (Dark Blue) |
| Primary accent | `#008F68` (green) | `#156082` (Ocean Blue) |
| Accent slide | `.slide-green` | `.slide-accent` (Ocean Blue) |
| Fonts | Montserrat + Open Sans | Visible slide content in Montserrat; PPTX master metadata may still reference Office / system fonts |
| Logo | SVG "P" icon | "Gen-e2™" text mark |
| Cover / end styling | Generic title or logo end slides | Sparse hero pages built around the oversized gradient ribbon `P` |
| Top bar | None | 3px gradient (Ocean Blue → Cyan Blue → Deep Purple) |
| Progress bar | Top, 3px | Below gradient bar, 2px |
| Notes panel bg | `rgba(0,0,0,0.92)` | `rgba(14,40,65,0.95)` (Dark Blue tint) |

### Navigation

| Key | Action |
|-----|--------|
| `P` | Enter presentation mode (from document mode) |
| `Left` / `Up` | Previous slide (presentation mode) |
| `Right` / `Down` / `Space` | Next slide (presentation mode) |
| `N` | Toggle speaker notes (presentation mode) |
| `F` | Toggle fullscreen (presentation mode) |
| `Esc` | Exit presentation mode / close panels |

### Reveal Animations

Add `class="reveal"` to elements that should animate in. Staggered automatically by `nth-child` order (0.1s increment).

### Speaker Notes

Add `data-notes="..."` and optionally `data-duration="2min"` to each `<section class="slide">`. Notes panel toggled with `N`.

### Checklist

1. `<!DOCTYPE html>` present
2. `<meta name="viewport">` present
3. Google Fonts link for Montserrat (no Open Sans)
4. All CSS variables defined in `:root` using Gen-e2 palette
5. Gradient accent bar via `.slide::before`
6. Document mode default: 960px cards, grey background, no scroll-snap
7. Presentation mode CSS: viewport fitting, scroll-snap, nav visible (via `html.presentation-mode`)
8. Mode toggle button present (`#modeToggle`)
9. Every `<section>` has `class="slide"` + background class (`slide-dark`, `slide-light`, `slide-accent`)
10. Every slide has the Gen-e2 text logo mark
11. Navigation footer present (`#navBar`): `#prevBtn`, `#dots` container, `#nextBtn`, `#progressInfo` span
12. Top progress bar (`#progressBar`) and dot scrollbar (`#dots`) present
13. DualModeEngine instantiated inline (no DOMContentLoaded needed — script at end of body)
14. No external CSS or JS files — everything inline
15. No scrollbars visible on any slide in presentation mode
16. No PALO IT green (`#008F68`) anywhere
