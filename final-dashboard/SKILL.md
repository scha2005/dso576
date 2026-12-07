---
name: dashboard-review-codex-prompts
description: Evaluate a data dashboard from screenshots or code and write staged, scoped Codex prompts to fix bugs, charts, score transparency, tables, and narrative.
---

# Dashboard review and Codex prompt writer

Use when the user shares a dashboard (screenshots, repo, or description) and wants an evaluation plus prompts to give a coding agent such as Codex to improve it.

## Workflow

1. **Look before judging.** Go through every screenshot or tab. Note exact visible text, numbers, and error banners. Never invent code details; you usually cannot see the repo.
2. **Evaluate** in this order, keeping each section short:
   - **Bugs:** error banners, format strings, encoding/mojibake (UTF-8 read as cp1252, e.g. `Â·`, `â€"`), duplicated captions, wrong axis units (a 0-100 score shown as %), inconsistent units across views, stray index columns.
   - **Visualization issues:** overplotting, missing vs zero data conflated, confusing or low-contrast colors, raw column names in legends, no tooltips, clipped labels, nested scroll boxes, truncated table columns, jargon.
   - **Methodology and trust:** double-counted correlated components, scores recalculated within filters (not comparable across views), fixed weights with no sensitivity check, unanswered "priority for what?", missing takeaways, incomplete provenance (data vintage, source links).
   - Credit what works (e.g., a transparent score breakdown, an honest limitations section). Verify any arithmetic you praise.
3. **Write staged Codex prompts**, one scoped task each, in this order. Each prompt must:
   - Start by telling Codex to inspect the repo first.
   - List concrete changes as numbered or bulleted items.
   - End with acceptance criteria that can be checked (app runs with no error banners, tests pass, etc.).
4. **Prioritize.** Say which prompts to run if time is short (usually bugs first, then whatever turns the dashboard from a chart gallery into an analytical tool).
5. **Offer next steps:** reviewing the repo structure, or drafting a short "what this dashboard is for" intro.

## Prompt templates

Adapt names, columns, and numbers to the dashboard being reviewed.

### Prompt 1: Bug fixes

```
Inspect this Streamlit dashboard repo, then fix these issues:
1. A Streamlit error says "Failed to format the number ... (%.1%) sprintf unexpected placeholder". Find every column_config/format string using "%.1%" and fix it (use "%.1f%%" with values on a 0-100 scale, or convert consistently).
2. Mojibake: "Â·" and "â€“" appear in labels and axis titles. Read all CSVs with encoding="utf-8-sig", make any scripts that write data/processed/*.csv write explicit UTF-8, and replace the " · " occupation/SOC separator with " | ". Add a test that fails if any string column or UI string contains "Â" or "â€".
3. Remove duplicated captions (e.g., the repeated point-size caption under the scatter plot).
4. Fix bar chart axes that format a 0-100 score as a percentage; relabel as a 0-100 score.
5. Show each metric (e.g., observed exposure) in one unit everywhere: charts, tables, metric cards.
Acceptance: app runs with no error banners, no garbled characters anywhere, tests pass.
```

### Prompt 2: Charts

```
Improve the charts without changing the data logic:
- Scatter plot: distinguish true zero from missing data (gray for "Unavailable"), use clearly distinct colors per category, add opacity, a sqrt or log size scale, rich hover tooltips (name, ID, key metrics, score), reference lines (e.g., 0% growth, median of x), and labels for the top 10 by score. Rename legend titles to human-readable text.
- Stacked share chart: remove nested scroll containers (use a Top N selector), add a visible plain-English legend, and show a key context metric (e.g., exposure) next to each row's shares.
- Replace jargon (e.g., "Filtered is the residual...") with one plain sentence.
```

### Prompt 3: Score transparency

```
Make the composite score adjustable and testable:
- Add sidebar sliders for each component weight that auto-normalize to 100%, with a reset-to-default button.
- Add a note under the ranking that scores are percentiles within the current filters and not comparable across filter settings.
- Add a rank-stability panel: re-score under alternative weightings (equal weights, single-component, component pairs) and show how much each item's rank moves; flag items whose top-20 status is robust vs. weight-dependent.
- State up front what the score is for (a prioritization aid, not a risk score) and note when two components both measure scale.
```

### Prompt 4: Tables and compare tab

```
- All tables: hide the index, set sensible column widths, wrap long text, pin the name column, add a CSV download button.
- Compare tab: add small-multiple bar charts or a radar chart for the selected items, highlight best/worst per metric, and default the selection to the top 3 by score or the item selected in the detail tab.
- Add an "active filters" summary and an "N items match" counter at the top of the page.
```

### Prompt 5: Narrative, provenance, quality

```
- Add a "Key takeaways" block at the top of Overview that auto-generates 3-4 insights from the filtered data (e.g., highest-exposure group, share of employment above a threshold, dominant mode).
- Complete the Data and provenance section: source names and versions, retrieval dates, projection period, exact files loaded, and links to the original data pages.
- Add a README with setup and run instructions plus screenshots, and unit tests for score calculation, filtering, and missing-data handling.
```

## Guidelines

- Codex does better with scoped tasks and acceptance criteria than one giant prompt; keep the five prompts separate.
- Preserve the dashboard's own honesty rules (e.g., missing is never treated as zero) in every prompt that touches data.
- Keep the evaluation scannable: short headed sections and bullets, no long prose.
