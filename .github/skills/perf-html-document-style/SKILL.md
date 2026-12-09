---
name: perf-html-document-style
description: Apply the PALO IT document theme (tools/brand.py) consistently and accessibly to this harness's generated HTML reports, test plans, BRDs, client packs and the client dashboard. Use when creating or restyling HTML documents or their generators.
---

# HTML Document Style

Use this guidance for long-form, browser-readable documents produced by the performance harness, including execution reports, test plans, BRDs, and client packs. These are documents, not slide decks.

## Scope and source of truth

- Inspect the relevant generator and existing output before changing styles. The generators live in `tools/report.py`, `tools/testplan.py`, and `tools/clientpack.py`; the client dashboard canvas lives in `.github/extensions/perf-client-dashboard/assets/`.
- The PALO IT theme is defined once in `tools/brand.py` (tokens, CSS, fonts, inline P-icon and wordmark, chart palette `PAL`, and `page` / `doc_start` / `doc_end`). Every generated page must be built through it; change the theme there, not per generator. The dashboard's `app.css`, `index.html` and `app.js` `PAL` mirror the same tokens and must be kept in step.
- Change the source generator or its template, not generated HTML. Reports, run files, and client packs must be produced by their designated tools; never hand-edit generated output.
- Preserve all source facts, values, wording, verdicts, caveats, and links. A visual change must not alter test results, add interpretation, or hide limitations.
- Do not change data, report logic, or unrelated HTML generators as part of a styling-only request.

## Visual language (PALO IT document theme)

Adapted from the PALO IT template of the `perf-html-presentation` skill, for scrolling documents rather than slides.

- Palette: PALO green `#008F68` (fills, bars, borders, markers), dark `#191919` (header band and text), mint `#EFFEF9` (cards, table headers), and the accents bright green `#46C864`, blue `#37B2EF`, purple `#5157DD`, yellow `#FFD23C`, orange `#FF9132` and teal `#15C4CD` (chart series). For text and links on white, use the darker green `#00755A`, because `#008F68` is below 4.5:1 contrast.
- Status colours stay semantic and separate from the brand: pass `#1e7a46`, warning `#8a5a00`, fail `#a3262a`. Keep status labels explicit in text; never communicate a result through colour alone.
- Fonts: Montserrat for headings, labels, KPIs and table headers; Open Sans for body text. Both load from Google Fonts, with a system sans-serif fallback so offline documents stay readable. The dashboard CSP allows only `fonts.googleapis.com` and `fonts.gstatic.com` as extra sources.
- Header: a dark band containing the colour wordmark (inline SVG), an uppercase green label (the main heading), the page title as the only `h1`, and a muted subtitle (application and client). A four-colour brand stripe sits under the band. The footer carries the green P-icon (inline SVG).
- Section headings (`h2`) use Montserrat with a small green square marker and a light rule. Key facts sit in mint cards with a green left border.
- Logos are inline SVG only, so each HTML file and the client-pack zip stay self-contained. Never link to external image files. Show one PALO IT brand per page and never mix it with Gen-e2 branding.
- Keep data tables readable: clear column headers, aligned numeric values, adequate cell padding, and responsive handling on narrow screens. Do not truncate or omit evidence to make a table fit.

## Layout, accessibility, and printing

- Use a document layout with a readable maximum line width and fluid side padding. Let long content flow vertically; do not constrain pages to a viewport or hide overflow.
- Support narrow screens without clipping text or controls. Wide tables may use a clearly discoverable horizontal scroll container when stacking would harm comparison.
- Use semantic HTML landmarks, ordered heading levels, real table headers, descriptive link text, and text alternatives for meaningful images or charts.
- Preserve keyboard access and visible focus for interactive elements. Avoid motion and interactions that are not needed to understand the document.
- Include print styles when the output is intended for review or PDF printing: remove unnecessary screen-only decoration, retain all content and status distinctions, and avoid splitting headings from their following content or breaking important table rows where practical.
- Keep generated pages self-contained: inline styles and logos, no build-time dependencies, and no network requirement for core content. Web fonts are the only optional network resource.

## When implementing a style change

1. Identify which generator owns the requested page and review its current markup and CSS.
2. Make the smallest consistent change in that generator. Reuse its existing data and HTML escaping paths.
3. Check desktop, narrow-screen, and print behavior; verify that text, tables, links, charts, and status meaning remain available.
4. Regenerate output only through the owning tool. Never edit files under `runs/` or `client-pack/` by hand.
5. After changing files under `.github/`, run `tools/lint.py` and `unittest discover -s tests` through the project virtual-environment interpreter (`.venv/bin/python` on macOS/Linux, `.venv\Scripts\python.exe` on Windows).

## Not applicable from presentation references

Do not apply slide-specific constraints to these documents: full-viewport slides, fixed slide budgets, slide navigation, speaker notes, narrative arcs, a mandatory final ask, or a logo on every slide. Only the header label and title pair is borrowed from the dual-heading system. Use a presentation skill only when the requested output is actually a slide deck.
