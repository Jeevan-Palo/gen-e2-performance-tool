# html-planner-and-presentation

Gen-e2 branded HTML planning and presentation workflows for client-facing delivery artifacts. The plugin bundles reusable brand guidance and two production workflows: project delivery plans and executive HTML slide decks.

## Skills

| Skill | Invocation | Purpose |
|---|---|---|
| `gen-e2-brand` | Auto-loaded by related skills | Canonical Gen-e2 brand system reference (palette, typography, dimensions, theme variants). |
| `gen-e2-delivery-plan` | `/html-planner-and-presentation:gen-e2-delivery-plan` | Create or update polished Gen-e2 branded project delivery plan HTML documents. |
| `gen-e2-html-deck` | `/html-planner-and-presentation:gen-e2-html-deck` | Create single-file Gen-e2 branded HTML presentations with full-viewport slides and browser navigation. |

## Included References

- `skills/gen-e2-brand/brand-reference.md`
- `skills/gen-e2-html-deck/reference/GEN_E2_TEMPLATE.md`
- `skills/gen-e2-html-deck/reference/HTML_ARCHITECTURE.md`
- `skills/gen-e2-html-deck/reference/example-deck.html`
- `skills/gen-e2-html-deck/reference/assets/*`

## Install

Install from this marketplace repository:

```bash
/plugin marketplace add Gen-e2/gen-e2-marketplace
/plugin install html-planner-and-presentation@Gen-e2/gen-e2-marketplace
```

Or run locally for testing:

```bash
claude --plugin-dir ./plugins/html-planner-and-presentation
```

## Testing

This plugin includes `tests/triggers.json` with tier-1 routing tests used by CI-gated workflows.

## License

MIT.
