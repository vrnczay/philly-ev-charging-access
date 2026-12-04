# AGENTS.md

Rules for AI assistants editing this repository. Read this file, `README.md`, and `PROJECT_WORKFLOW.md` before making changes.

## Project
CPLN 6720 / MUSA 5500 final project: whether public Level 2 charging in Philadelphia is located where home charging may be constrained, and which rule for siting new curbside chargers covers the most need under a budget. The website is a Quarto site published from `docs/` on GitHub Pages.

## Where things live
- `index.qmd`: home page, written as full-width scenes in raw HTML (hero, question, how the analysis runs, scroll-driven step maps, three key findings, background and policy, limitations, repository); it uses `page-layout: custom` with no sidebar
- `analysis/01-06*.ipynb` and `analysis/appendix-opening-dates.ipynb`: analysis pages in the order of the argument (data, access, need and supply, station location model, robustness, siting; station opening dates are an appendix page); the narrative text is in markdown cells
- `_quarto.yml`: site config, including the sidebar table of contents
- `scripts/`, `src/`: data pipeline and shared helpers; `scripts/07_need_supply_siting.py` computes need, 2SFCA, the benchmark, and siting rules; `scripts/08_feasibility_covariates.py` builds the page 4 model covariates; `scripts/09_step_maps.py` draws the step maps; `scripts/10_hero_map.py` draws the dark home hero map; `src/style.py` holds the site color palette
- `team.qmd`, `custom.scss`, `images/`: team page, site theme, figures
- `_includes/site.html`: script on every page (reading progress bar, the page rail in each analysis page banner, top-navigation highlight, reveal on scroll); its page list must match the analysis pages
- `data/processed/`: pipeline outputs the notebooks read
- `docs/`: rendered website (generated, do not edit by hand)

## Rules for content
1. **Numbers come from notebook outputs.** Never type, round differently, or estimate a figure that is not printed by a notebook cell. If text and output disagree, the output wins.
2. **Do not change analysis settings** (station buffers, walking cutoffs, OPA residential codes, analysis universe, median splits, the need definition, the 800 m catchment, siting rules, ports per site, cost and price inputs, random seed) unless the authors ask. These choices and their reasons are documented in `PROJECT_WORKFLOW.md`, sections 4.3 and 4.11.
3. **Block groups, not residents.** All measures are computed once per block group from its centroid. Write "61% of analyzed block groups", not "most residents".
4. **Garage share is a proxy.** Write "home charging may be more constrained", not "these residents depend on public charging".
5. **Do not claim attached housing widens the income gap.** The data show the gap is similar in both housing groups.
6. **Avoid circular arguments.** Need is defined without charger locations. Compare the network with stated random-placement benchmarks and a separate need-targeted scenario. Report the sampling and eligibility assumptions. Need-targeted rules maximize need coverage by design, so compare rules on outcomes they do not target (who benefits, the income gap). Ranked sites and corridors are "candidates for review", not a siting list.
7. **Gap size before p-values.** Observations are not independent, so p-values overstate certainty.
8. **No vehicle means no charging need.** Use households with a vehicle, not the share without one, to describe potential demand.
9. **ChargePHL:** describe it as introduced in City Council in April 2026; do not say it has passed unless a source confirms it.
10. **Cite outside facts** with a link to the source.
11. **Writing style:** plain, concise English; no em dashes. **Units:** the website reports walking distances in feet and longer distances in miles (`src/utils.py` adds `walk_l2_ft`, `drive_dcfc_mi`). Analysis thresholds stay in meters internally (400/800/1,200 m = 1,312/2,625/3,937 ft).
12. **Do not control for distance to City Hall to explain gaps.** The earlier location adjustment is retained as descriptive context (recorded in `PROJECT_WORKFLOW.md`, section 4.12; it is no longer on the website). The contrast after adjustment does not establish the causes of station placement. The raw few-garage income gap (2,528 ft, 20.6 pp) is still a valid description of today's network.
13. **Post hoc results stay labeled.** The page 3 site-screened benchmark follows `analysis/site_benchmark_rules.md`, written before computing. Scenario S3 (spot-check removals) is exploratory; the pre-registered rules are in `analysis/station_access_rules.md`. The page 4 model specification in `analysis/station_model_rules.md` was written before fitting: do not add or drop variables without labeling the change as post hoc.
14. **Navigation stays in sync.** Page titles and `##` headings must match the sidebar labels in `_quarto.yml` exactly. Quarto's own page navigation is off because it steps through sidebar anchors; the previous/next links at the bottom of each page come from `src/page_nav.json`.
15. **Colors:** use the palette in `src/style.py`. Orange is reserved for need-targeted siting (the recommended rule and its candidate sites); blue marks revenue-targeted siting.
16. **Revenue is an index, not a forecast.** Revenue potential ranks candidates relative to each other under stated assumptions (income weight, competition). Payback uses cited cost, price, and usage benchmarks. Do not call any site profitable.
17. **Coverage is proximity, not capacity.** A covered block group has a port within 2,625 ft; it does not mean everyone in reach can charge there.
18. **Current EV registrations are a robustness check only.** Plug-in adoption may respond to where chargers are, so it is never the main need definition.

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
