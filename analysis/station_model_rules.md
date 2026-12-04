# Station location model: specification (written before fitting)

Purpose: estimate whether public Level 2 stations in Philadelphia are less common in block groups with more potential need or lower income, after accounting for where stations can plausibly be built. Results are associations, not causal effects.

This file was written before any model in this section was fitted. Variables, model form, and sensitivity checks are fixed here; all listed results are reported whether or not they support any expectation.

## Unit and sample
- The 1,246 analysis block groups (housing units and at least 10 residential parcels).
- Models that include income use the 1,229 block groups with a tract income estimate.

## Outcomes
- **Primary:** number of public Level 2 stations (records in the main station inventory with Level 2 ports) located inside the block group. Stations outside the city are not assigned.
- **Secondary:** number of Level 2 ports inside the block group; any station inside the block group (yes/no).

## Exposures (the quantities of interest)
- **Potential-need density:** log2(1 + need households per km² of land), where need = households × (1 − zero-vehicle share) × (1 − garage share). Coefficients are per doubling.
- **Income:** log2(tract median household income). Per doubling.
- **Renter share:** renter-occupied households / all households (ACS B25044), per 10 percentage points.

## Feasibility controls (where a station can plausibly be built)
- Share of land zoned Commercial/Commercial Mixed-Use (City zoning base districts, `zoninggroup`), per 10 percentage points.
- Share of land zoned Industrial/Industrial Mixed-Use, per 10 percentage points.
- Commercial corridor present (block group intersects a City commercial corridor polygon), yes/no.
- City facility sites: log2(1 + number of distinct City facility sites in the block group) (City Facilities layer).
- Job density: log2(1 + jobs per km²), Census LEHD LODES 8 workplace area characteristics, 2022, all jobs, summed from blocks to block groups.
- Parking: log2(1 + number of OpenStreetMap features tagged `amenity=parking` in the block group).

## Model
- Negative binomial (NB2) regression of the station count with offset log(land area in km²), so coefficients describe station density.
- Standard errors clustered by census tract (block groups in a tract share one income estimate).
- Report incidence rate ratios (IRR) with 95% confidence intervals, effect sizes first; p-values are secondary because observations are spatially dependent.
- No variable selection: every variable above stays in the main model. Variance inflation factors are reported.

## Spatial dependence
- Moran's I of the main model's Pearson residuals (six nearest neighbors, row-standardized, 999 permutations).

## Sensitivity checks (all reported)
- S1: add log2(distance from centroid to City Hall).
- S2: add log2(distance from centroid to the nearest OpenStreetMap `power=substation`).
- S3: outcome = Level 2 ports (negative binomial, same offset).
- S4: outcome = any station (logit, with log land area as a covariate).
- S5: Poisson instead of negative binomial.
- S6: exclude block groups whose centroid is within one mile of City Hall.
- S7: add spatially lagged need density and income (average of six nearest neighbors).

## Coverage inequality (descriptive, with uncertainty)
- Difference in the share of need covered (Level 2 port within an 800 m walk) between lower- and higher-income block groups (citywide median split), with a 95% interval from 2,000 bootstrap samples that resample whole tracts.
- Concentration index of ports per 1,000 need households (2SFCA) across block groups ranked by tract income, weighted by need, with the same bootstrap interval. Negative values mean access is concentrated in lower-income block groups; positive values, in higher-income block groups.

## Known limits
- Feasibility is proxied by zoning, corridors, City facilities, jobs, and parking. Electric grid capacity is not included: PECO's load capacity map restricts reproduction and distribution.
- OpenStreetMap parking and substation coverage may be incomplete.
- Data years differ (ACS 2019-2023, LODES 2022, current zoning and facilities, station snapshot from the main analysis).
