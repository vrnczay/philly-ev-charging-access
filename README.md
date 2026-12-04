# Public EV Charging Access in Philadelphia

CPLN 6720 / MUSA 5500 final project. Zhuosi Yang and Veronica Zheng.

Website: https://vrnczay.github.io/philly-ev-charging-access

Full workflow, decisions, and results: [PROJECT_WORKFLOW.md](PROJECT_WORKFLOW.md). Rules for AI assistants: [AGENTS.md](AGENTS.md)

## Question
How much of Philadelphia's estimated potential need for public Level 2 charging is within walking distance of the existing network? Under the same modeled budget, how would different curbside siting rules change coverage, and who would gain access?

The potential-need proxy combines vehicle households and the parcel-level no-garage share without using charger locations. We compare current coverage with alternative layouts of the same size, then model how six curbside siting rules would change coverage and who would benefit. The simulations use stated cost and location assumptions. We also measure driving time to DC fast chargers and compare opening dates of operating stations by tract income.

## Data
| Source | Access | Use |
|---|---|---|
| Alternative Fuel Stations API (NLR) | API | Public, operating stations: location, L2 and DCFC ports, opening date |
| ACS 2023 5-year | Census API | Tract median income; block group attached housing share, zero-vehicle share |
| OPA property assessments | Carto SQL API | Garage spaces per residential parcel, aggregated to garage share |
| TIGER/Line block groups | pygris | 1,338 block group boundaries |
| OpenStreetMap | OSMnx | Walking and driving networks (city + 3.5 km buffer) |
| Commercial corridors (City of Philadelphia) | Carto SQL API | 274 corridor boundaries, candidate locations for curbside sites |

## Repository
```
proposal/                 project proposal (docx) and earlier draft
run_pipeline.bat          runs scripts 01-03 in the `geospatial` conda env
scripts/                  01 collect data, 02 build networks, 03 access metrics, 04 hero map,
                          05 station access scenarios, 07 need, 2SFCA, benchmark, siting rules
src/                      config.py (paths, parameters), utils.py (shared helpers)
analysis/                 notebooks 01-06 and an appendix, rendered as website pages
_quarto.yml, index.qmd    Quarto website config and home page (builds to docs/)
data/raw/                 downloaded inputs: OPA records, OSM graphs (git-ignored)
data/processed/           pipeline outputs used by the notebooks
data/cache/               OSMnx download cache (git-ignored)
outputs/logs/             pipeline_log.txt
outputs/figures/          exported figures for the report and slides
archive/                  2026-11-17 data feasibility check, reference only
```

## Reproduce
1. Put a Census API key in `census_key.txt` (git-ignored).
2. Run `run_pipeline.bat` (or the three scripts in order) in the course `geospatial` environment.
3. Run `scripts/graph_to_npz.py data/raw/walk_buffered.graphml data/raw/walk_buffered.npz`, then `scripts/05_access_sensitivity.py`, `scripts/07_need_supply_siting.py` (about one minute), `scripts/08_feasibility_covariates.py` (zoning, City facilities, LODES jobs, OpenStreetMap parking and substations, ACS renter share), `scripts/09_step_maps.py` (the step-by-step maps in `images/steps/`), and `scripts/10_hero_map.py` (the home hero map).
4. Run the notebooks in `analysis/`, then `quarto render`. The site builds to `docs/` for GitHub Pages.

`scripts/06_geography_covariates.py` and `data/processed/bg_covariates.csv` belong to an earlier location adjustment that the site no longer uses (see `PROJECT_WORKFLOW.md`, section 4.12); `dist_cityhall_m` is reused only in sensitivity check S1 on page 4. The page 4 model specification, written before fitting, is `analysis/station_model_rules.md`.
