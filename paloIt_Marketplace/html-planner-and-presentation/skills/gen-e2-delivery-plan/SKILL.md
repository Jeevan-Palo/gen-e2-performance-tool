---
name: gen-e2-delivery-plan
description: Create or update Gen-e2 branded project delivery plan HTML documents. Use when the user asks for a delivery plan, project timeline, or engagement overview in HTML. Do not use for slide decks or presentations.
---

# Gen-e2 Branded Delivery Plan Creator

Create polished, branded project delivery plans as standalone HTML documents.
Use this skill for pilot overviews, project timelines, delivery dashboards, and engagement plans.

## When to Use

- User asks for a delivery plan or project timeline in HTML
- User requests a Gen-e2 branded planning document
- Existing delivery plan needs updates (scope, timeline, RAID, team, or metrics)

## When Not to Use

- Newsletters or email templates
- Slide decks

## Inputs to Confirm

Collect these before writing:

1. Engagement type (Pilot, Full Delivery, Assessment, Scaling)
2. Duration and start date
3. Scope and objectives
4. Team composition
5. Milestones and deliverables
6. Risks, assumptions, issues, dependencies
7. Whether deliverables must expand into task lists

## Brand and Styling Sources

Read the canonical brand and template references:

- `${CLAUDE_PLUGIN_ROOT}/skills/gen-e2-brand/brand-reference.md` (Claude-compatible runtimes)
- `${CLAUDE_PLUGIN_ROOT}/skills/gen-e2-html-deck/reference/GEN_E2_TEMPLATE.md` (Claude-compatible runtimes)

For other runtimes (for example GitHub Copilot), resolve the same relative paths from the runtime's plugin installation root:

- `skills/gen-e2-brand/brand-reference.md`
- `skills/gen-e2-html-deck/reference/GEN_E2_TEMPLATE.md`

Use Gen-e2 colors and typography consistently across headers, sections, cards, and timeline visuals.

## Expandable Deliverables + Task Lists (Optional)

Use this when the user asks for deliverables that expand into task lists.

Load reference:

- `${CLAUDE_PLUGIN_ROOT}/skills/gen-e2-delivery-plan/reference/expandable-deliverables-task-table.md` (Claude-compatible runtimes)

For other runtimes (for example GitHub Copilot), resolve the same relative path from the runtime's plugin installation root:

- `skills/gen-e2-delivery-plan/reference/expandable-deliverables-task-table.md`

This reference defines:

- Behavior rules
- CSS core pattern
- Parent + nested task HTML structure
- JS toggle + red-arrow state logic based on task status

If the user requests task-level breakdowns, implement this pattern for the Deliverables section.

## Output Requirements

- Single-file HTML document
- Clear section hierarchy and executive readability
- Print-friendly layout for PDF export
- Consistent branded styling

## Recommended Section Structure

1. Header and project metadata
2. Scope and vision
3. Objectives
4. Delivery approach
5. Timeline and milestones
6. Team and responsibilities
7. Deliverables
8. RAID log
9. Collaboration and governance
10. Change log and next steps

Include or omit sections based on engagement type.

## Quality Checklist

- Content reflects user-provided facts
- Timeline is realistic and internally consistent
- RAID items are specific and actionable
- Branding is consistent and legible
- HTML has no broken structure

## Delivery

Save to the user-requested output path and summarize:

- Engagement type
- Timeline duration
- Key milestones
- Key risks and decisions
- Key task groups (when expandable task lists are included)
