# Station access rules (written before computing results)

Purpose: test whether the income gap among few-garage block groups changes when the station set is limited to Level 2 stations a resident could plausibly use for long, overnight parking.

These rules were fixed and committed before any distance or coverage was recomputed with them.

## Data
AFDC / Alternative Fuel Stations API fields for the same station IDs used in the main analysis (public, operating, Level 2, within one mile of the city): `access_days_time`, `restricted_access`, `access_detail_code`, `ev_connector_types`. Stations are matched by ID; unmatched stations are reported.

## Station categories
1. **24/7 and unrestricted**: `access_days_time` states 24-hour access every day (for example "24 hours daily"), `restricted_access` is not true, and the access text does not limit use to a group (customers, guests, residents, tenants, employees, patrons, members, or a single vehicle brand).
2. **Limited**: access hours are stated and are not 24 hours every day, or `restricted_access` is true, or the access text limits use to a group.
3. **Unknown**: no access hours recorded and no restriction recorded.

## Scenarios
- **S0 (baseline)**: all public Level 2 stations, as in the main analysis.
- **S1 (main test)**: category 1 only. Unknown stations are excluded.
- **S1u (bound)**: category 1 plus unknown stations, to show how much missing hours could matter.
- **S2 (connector)**: S1 restricted to stations with a J1772 connector, run separately so the effect of the connector rule is visible on its own.

## What stays fixed
Same 1,246 block groups, same centroids, same walking network, same one-mile station buffer, same income and garage median splits from the baseline.

## Outcomes reported for every scenario
Within few-garage block groups, lower minus higher income:
- difference in median walk to the nearest station (m)
- difference in share with any station port within 800 m (percentage points)

Plus the number of stations in each category, and where excluded and unknown stations are located. Results are reported whether the gap grows, shrinks, or stays the same.

## Known limits of the rules
24-hour access describes opening hours only. It does not confirm parking time limits, parking fees, or whether overnight parking is allowed; lots whose removal changes the nearest station for many block groups should be spot-checked.
