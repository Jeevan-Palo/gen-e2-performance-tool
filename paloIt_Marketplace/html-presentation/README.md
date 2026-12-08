# html-presentation

Generic HTML presentation plugin for browser-ready slide decks with built-in PALO IT, Gen-e2 Dark, and Gen-e2 Light themes.

It is optimized for meeting-driven deck generation: the user provides meeting length and key messages, and the skill proposes a right-sized slide count and narrative arc.

## Skills

| Skill | Invocation | Purpose |
|---|---|---|
| `html-presentation` | `/html-presentation:html-presentation` | Create a single-file `.html` deck with full-viewport slides, keyboard/touch/button navigation, and theme-aware branding (PALO IT, Gen-e2 Dark, Gen-e2 Light, or custom palette). |

See detailed authoring and theme guidance in [skills/html-presentation/README.md](skills/html-presentation/README.md).

## Agents

This plugin has no standalone subagents.

## Install

Through this repo's marketplace:

```text
/plugin marketplace add Gen-e2/gen-e2-marketplace
/plugin install html-presentation@Gen-e2/gen-e2-marketplace
```

From a local clone:

```text
/plugin marketplace add ./
/plugin install html-presentation@gen-e2-marketplace
```

Or run directly without marketplace registration:

```bash
claude --plugin-dir ./plugins/html-presentation
```

## Test

Run structural validation from repository root:

```bash
npm run validate
```

Tier-1 trigger tests for this plugin are in `tests/triggers.json`.

## License

MIT.