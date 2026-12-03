# AGENTS.md

Rules for AI assistants editing this repository. Read this file, `README.md`, and `PROJECT_WORKFLOW.md` before making changes.

## Project
CPLN 6720 / MUSA 5500 final project: access to public EV charging in Philadelphia, by income, garage availability, and housing type. The website is a Quarto site published from `docs/` on GitHub Pages.

## Where things live
- `index.qmd`: home page (background, question, approach, key findings, policy relevance, limitations)
- `analysis/01-06*.ipynb`: analysis pages; the narrative text is in markdown cells
- `_quarto.yml`: site config, including the sidebar table of contents
- `scripts/`, `src/`: data pipeline and shared helpers; `src/style.py` holds the site color palette
- `team.qmd`, `custom.scss`, `images/`: team page, site theme, home hero map
- `data/processed/`: pipeline outputs the notebooks read
- `docs/`: rendered website (generated, do not edit by hand)

## Rules for content
1. **Numbers come from notebook outputs.** Never type, round differently, or estimate a figure that is not printed by a notebook cell. If text and output disagree, the output wins.
2. **Do not change analysis settings** (station buffers, walking cutoffs, OPA residential codes, analysis universe, median splits, K-means features or k = 5) unless the authors ask. These choices and their reasons are documented in `PROJECT_WORKFLOW.md`, section 4.3.
3. **Block groups, not residents.** All measures are computed once per block group from its centroid. Write "61% of analyzed block groups", not "most residents".
4. **Garage share is a proxy.** Write "home charging may be more constrained", not "these residents depend on public charging".
5. **Do not claim attached housing widens the income gap.** The data show the gap is similar in both housing groups.
6. **K-means is an exploratory typology.** It uses the same variables as the group comparisons, so it does not independently confirm the findings. Call its output "candidate areas worth reviewing", not a siting list.
7. **Gap size before p-values.** Observations are not independent, so p-values overstate certainty.
8. **No vehicle means no charging need.** Use households with a vehicle, not the share without one, to describe potential demand.
9. **ChargePHL:** describe it as introduced in City Council in April 2026; do not say it has passed unless a source confirms it.
10. **Cite outside facts** with a link to the source.
11. **Writing style:** plain, concise English; no em dashes. **Units:** the website reports walking distances in feet and longer distances in miles (`src/utils.py` adds `walk_l2_ft`, `drive_dcfc_mi`). Analysis thresholds stay in meters internally (400/800/1,200 m = 1,312/2,625/3,937 ft).
12. **The income gap is about location.** Among few-garage block groups the raw gap (2,528 ft / 770 m, 20.6 pp) disappears among block groups at similar distance from City Hall. Do not describe it as an income effect within similar locations; describe it as lower-income, few-garage neighborhoods being farther from where chargers cluster.
13. **Post hoc results stay labeled.** Scenario S3 (spot-check removals) is exploratory; the pre-registered rules are in `analysis/station_access_rules.md`.
14. **Navigation stays in sync.** Page titles and `##` headings must match the sidebar labels in `_quarto.yml` exactly. Quarto's own page navigation is off because it steps through sidebar anchors; the previous/next links at the bottom of each page come from `src/page_nav.json`.
15. **Colors:** use the palette in `src/style.py`. Orange is reserved for the gap (lower-income, few-garage block groups and candidate areas).

## Workflow
1. `git pull` before starting.
2. Edit `index.qmd`, notebooks, or `_quarto.yml`.
3. If a notebook changed, re-run it top to bottom in the course `geospatial` environment from inside `analysis/` and save the outputs.
4. Run `quarto render` from the repository root to rebuild `docs/`.
5. Commit and push (or open a pull request). The site updates about a minute after the push.

## Never
- Commit `census_key.txt`, `data/raw/`, `data/cache/`, or `archive/`.
- Edit files in `docs/` by hand.
- Rewrite the analysis to make a result look stronger.
