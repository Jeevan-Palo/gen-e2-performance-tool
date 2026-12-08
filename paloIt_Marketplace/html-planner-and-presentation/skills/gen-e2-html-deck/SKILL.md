---
name: gen-e2-html-deck
description: Create polished Gen-e2 branded single-file HTML presentations and slide decks. Use when the user asks for a Gen-e2 branded HTML slide deck, executive presentation, or pitch deck. Do not use for project delivery plans or planning documents.
---

# HTML Presentation Skill — Gen-e2

Create zero-dependency, single-file HTML presentations with Gen-e2 branding that run entirely in the browser. Each slide fills the full viewport — no scrolling, ever. Output is a self-contained `.html` file with keyboard, button, and touch navigation.

**Template:** Gen-e2 (see `reference/GEN_E2_TEMPLATE.md`)
**Font:** Montserrat via Google Fonts CDN
**Full HTML boilerplate:** see `reference/HTML_ARCHITECTURE.md`
**Brand reference:** see `../gen-e2-brand/brand-reference.md` for the canonical palette

---

## Step 1 — Intake Interview

Before writing any HTML, gather information from the prompt or reference materials. If anything is missing or unclear, ask the user. Do NOT skip this step.

### Required Questions (ask all at once)

1. **Meeting length** — How long is the meeting? *(determines slide count)*
2. **Presentation topic** — Core subject being presented?
3. **The ask** — What decision or action do you need from the audience?
4. **Key messages** — 2–4 most important points they must leave with?
5. **Audience** — Who is in the room?
6. **Tone** — Urgent/bold, measured/analytical, or inspiring/visionary?
7. **Any data / supporting content** — Charts, numbers, images, or content to include?
8. **Speaker notes** — Does the presentation need speaker notes?
9. **Images** — Any images to include? (provide file paths)

Do not proceed until at least questions 1–4 are answered.

---

## Step 2 — Determine Slide Count

Use meeting length to set a firm slide budget. State the count before proceeding.

| Meeting Length | Slide Budget | Pacing Rule |
|----------------|--------------|-------------|
| 15 min         | 5–7 slides   | ~2 min/slide (leave time for Q&A) |
| 30 min         | 8–12 slides  | ~2 min/slide |
| 45 min         | 12–15 slides | ~2.5 min/slide |
| 60 min         | 15–18 slides | ~3 min/slide |
| 90 min (board) | 18–22 slides | Include backup appendix slides |

**Never exceed the budget.** If content exceeds the budget, prioritise — ask "which 3 points absolutely must land?" and move the rest to an appendix.

---

## Step 3 — Build the Narrative Arc

Before writing slides, map the story structure. Use one of these frameworks based on tone:

### Framework A — Situation / Complication / Resolution (default for strategy)
- Use for strategy decks: Situation -> Complication -> Resolution -> Implications -> Ask.

### Framework B — Problem / Options / Recommendation (for decision decks)
- Use for decision decks: Problem -> Options -> Recommendation -> Implementation -> Ask.

### Framework C — Vision / Gap / Bridge (for transformation/change decks)
- Use for transformation decks: Vision -> Gap -> Bridge -> Investment/Ask.

Always include:
- **Title slide** (not counted in budget)
- **"So what" headline on every content slide** — the conclusion, not the topic
- **Decision decks end on the ask; template-matched decks may add one final closing slide after it** — use the official “Thank you with contact” or “End” composition when the user wants the PPTX master look

---

## Step 4 — Slide Design Principles

### Anti-Patterns (never do these)

- No accent lines under slide titles
- No full-width coloured header/footer bars
- No cream/beige default backgrounds (`F5F5DC`, `FAF0E6`, etc.)
- No bullet-point dumps (more than 4 bullets = redesign as a visual)
- No equal-weight text throughout (vary size dramatically)
- No symmetrical 3-column icon grids for everything
- No PALO IT green — use Gen-e2 palette (Dark Blue / Ocean Blue / Cyan Blue)

### Gen-e2-Specific Slide Deltas

- Titles are insights, not topics (use conclusion-first sub-headings)
- No two consecutive slides share the same layout
- Use Dark Blue slides for deliberate emphasis only
- When mirroring the official master, prefer light asymmetrical cover and closing compositions

### Dual-Heading System (applies to ALL slides)

Every slide uses two headings:

1. **Main Heading** — smaller, uppercase, label-style (section/category label)
2. **Sub-Heading** — larger, sentence-case (the "so what" insight)

```html
<div class="slide-content">
    <p class="main-heading reveal">MARKET ANALYSIS</p>
    <h2 class="sub-heading reveal">Addressable market has doubled; we hold just 6%</h2>
</div>
```

### Slide Types

| Slide Type | Use When |
|-----------|----------|
| **Single Big Number** | One KPI or stat is the whole point |
| **Two-Column Split** | Comparing two things (before/after, option A/B) |
| **2×2 Matrix** | Prioritisation, trade-off mapping |
| **Timeline / Phased Roadmap** | Sequencing a strategy |
| **Quote Pull** | A customer voice, leadership vision statement |
| **Three Cards / Pillars** | Three parallel strategic themes |
| **Process Flow** | Sequential steps with clear hand-offs |
| **Feature Grid** | Up to 6 cards (2×3 or 3×2) |

---

## Step 5 — Colour & Typography

For Claude-compatible runtimes, read `${CLAUDE_PLUGIN_ROOT}/skills/gen-e2-html-deck/reference/GEN_E2_TEMPLATE.md` for the full colour and typography specification.
For other runtimes (for example GitHub Copilot), resolve `skills/gen-e2-html-deck/reference/GEN_E2_TEMPLATE.md` from the runtime's plugin installation root.

Key values:
- Primary dark: `#0E2841` (Dark Blue — headings, dark slide backgrounds)
- Primary accent: `#156082` (Ocean Blue — section accents, links, table headers)
- Secondary accent: `#0F9ED5` (Cyan Blue — highlights, info cards)
- Light background: `#FFFFFF`
- Card background: `#EFF6FF`
- Visible slide content: **Montserrat** with a safe system fallback stack. The PPTX masters still contain Office theme and footer font metadata, but branded title/body content is authored in Montserrat.
- Gradient accent bar: Ocean Blue → Cyan Blue → Deep Purple

---

## Step 6 — Slide-by-Slide Writing Rules

### Every Slide Must Have:
1. **Main heading** — section/category label (uppercase, small)
2. **Sub-heading** — "so what" insight (large, declarative, max 12 words)
3. **Visual element** — chart, icon, image, shape, large number, or diagram
4. **Minimal supporting text** — max 40 words of body copy per slide

### Sub-Heading Formula

| Bad (Topic Label) | Good (Insight Sub-Heading) |
|-------------------|---------------------------|
| Market Overview | Addressable market has doubled; we hold just 6% |
| Financial Performance | Q3 margin compression driven entirely by input costs |
| Strategic Options | Option B delivers 3× return at half the risk |
| Next Steps | We need board approval by Friday to hit Q1 launch |

### The Ask Slide (decision slide)
- Main heading: "THE ASK"
- Sub-heading: single sentence stating what you need
- Body: from whom, by when, what happens if they say yes

If the user wants the deck to mirror the official master template closely, place the ask as the last decision slide and add one final closing slide after it using the light-theme “Thank you with contact” or “End” composition.

---

## Step 7 — Build the HTML Presentation

For Claude-compatible runtimes, read `${CLAUDE_PLUGIN_ROOT}/skills/gen-e2-html-deck/reference/HTML_ARCHITECTURE.md` for the complete HTML/CSS/JS boilerplate.
For other runtimes (for example GitHub Copilot), resolve `skills/gen-e2-html-deck/reference/HTML_ARCHITECTURE.md` from the runtime's plugin installation root.

Key requirements:

1. **Single self-contained `.html` file** — all CSS and JS inline, no external dependencies except Google Fonts CDN
2. **Dual-mode architecture** — document mode (960px card layout) by default; presentation mode via toggle button
3. **Mode toggle** — "▶ Present" button (top-right) or `P` key to enter presentation mode; `Esc` or "✕ Exit" to return
4. **Presentation mode viewport fitting** — every slide is exactly `100vh` / `100dvh`, `overflow: hidden`, `scroll-snap-align: start`
5. **Navigation buttons** — visible Previous and Next buttons in presentation mode
6. **Keyboard navigation** — Arrow keys, Space (presentation mode); `P` to enter, `Esc` to exit
7. **Touch navigation** — swipe up/down to navigate in presentation mode
8. **Progress indicator** — slide counter (e.g., "3 / 12") visible in presentation mode
9. **Scroll-snap** — `scroll-snap-type: y mandatory` on `html.presentation-mode`
10. **Dual headings** — every slide has `.main-heading` (small) + `.sub-heading` (large)
11. **Reveal animations** — staggered fade-in via IntersectionObserver
12. **No scrolling within slides** — if content overflows, split into multiple slides
13. **Gradient accent bar** — 3px bar at top of each slide (Ocean Blue → Cyan Blue → Deep Purple)
14. **Gen-e2 text logo** — "Gen-e2™" text mark in the corner of each slide
15. **Template-matched cover/closing** — when asked to mirror the official master, use the light asymmetrical title and closing layouts rather than a generic centered dark cover/end slide

---

## Step 8 — QA Checklist

Before delivering, verify:

- [ ] Slide count matches the meeting-length budget
- [ ] Every slide has both a main-heading and sub-heading
- [ ] Every sub-heading is an insight (not a topic label)
- [ ] No slide has more than 4 bullet points
- [ ] No two consecutive slides have identical layouts
- [ ] No anti-pattern design elements (accent lines, header bars, beige backgrounds)
- [ ] Cover and closing slides match the requested template style: dark emphasis slides only when intentional, light asymmetrical cover/closing when mirroring the official master
- [ ] The Ask is specific: what, from whom, by when
- [ ] No content overflow — every slide fits within viewport in presentation mode

- [ ] Document mode renders as centered 960px cards on grey background
- [ ] Mode toggle button ("▶ Present") visible and functional
- [ ] `P` key enters presentation mode, `Esc` exits
- [ ] Navigation buttons (Previous / Next) visible in presentation mode, hidden in document mode
- [ ] Keyboard shortcuts work in presentation mode (arrows, Space, N, F, Escape)
- [ ] Gen-e2 logo appears on every slide
- [ ] Gradient accent bar visible on every slide
- [ ] Google Fonts load correctly (Montserrat)
- [ ] File opens in browser with no console errors

---

## Step 9 — Delivery

1. Save the `.html` file to the user's specified location
2. Provide the navigation reference:
   - Click **▶ Present** or press `P` to enter presentation mode
   - `←` / `→` or arrow keys to navigate slides
   - `Space` for next slide
   - `N` for speaker notes (if enabled)
   - `F` for fullscreen
   - `Esc` to exit presentation mode or close panels
3. Ask if any adjustments are needed

---

## Content Density Limits (Non-Negotiable)

| Slide Type | Maximum Content |
|------------|-----------------|
| Title slide | 1 main-heading + 1 sub-heading + optional subtitle/tagline + optional PALO IT signature block |
| Content slide | 1 main-heading + 1 sub-heading + 4–6 bullet points OR 2 short paragraphs |
| Feature grid | 1 main-heading + 1 sub-heading + 6 cards max (2×3 or 3×2) |
| Quote slide | 1 main-heading + 1 quote (max 3 lines) + attribution |
| Big number slide | 1 main-heading + 1 large number + 1 supporting sentence |
| Chart slide | 1 main-heading + 1 sub-heading + 1 chart (full width) |
| Closing slide | 1 main-heading + 1 sub-heading + up to 3 contact / closing lines |

**Content exceeds limits? Split into multiple slides. Never scroll.**

---

## Appendix Slides (for 60+ min / board decks)

Offer to build backup slides covering:
- Detailed financials / model assumptions
- Methodology or data sources
- Competitive landscape deep-dive
- Risk register
- Org / resource requirements

Label these as "Appendix" and place after the main deck.
