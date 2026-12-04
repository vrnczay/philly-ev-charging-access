# Site-screened random benchmark: rules (written before computing)

Purpose: the page 3 benchmark draws random sites from every street node in the city. Real chargers need a site, so that pool may be too generous. This benchmark draws random layouts only from locations with plausible site conditions and keeps the comparison scope identical to the existing network. If its coverage is close to the existing network's 22.2%, the original comparison is sensitive to the candidate pool. If it stays clearly higher, the finding is more robust.

These rules were written before any result of this benchmark was computed. All results are reported whether or not they support the original comparison.

## Scope
- Stations outside the city (within the one-mile buffer) stay where they are in every layout.
- Only sites inside the city are redrawn. The number of redrawn sites equals the number of distinct in-city station sites (network nodes) in the existing network.
- Coverage uses the same walking network, block group centroids, need definition, and 800 m (2,625 ft) catchment as page 3.

## Candidate pools (screening only; electrical capacity is not checked)
- **Curbside pool:** street network nodes inside the city within 20 m of a City commercial corridor polygon (the corridor candidates used on the siting page). Curb parking rules are not available, so every corridor node counts.
- **Lot and facility pool:** OpenStreetMap features tagged `amenity=parking` that fall in City zoning base districts grouped as Commercial/Commercial Mixed-Use, Industrial/Industrial Mixed-Use, or Special Purpose, plus all City facility sites (City Facilities layer, de-duplicated by site name and location). Each is snapped to the nearest walking network node within 100 m; duplicates are dropped.

## Matching the existing site mix
- Each existing in-city site is classified as **corridor** if its node is in the curbside pool and **off-corridor** otherwise (station facility types are missing for most records, so location type is used instead).
- Each random layout draws the same number of corridor sites from the curbside pool and off-corridor sites from the lot and facility pool, without replacement and without repeating a node across pools.

## Draws and reporting
- 300 layouts, random seed 6722 (a separate stream, so existing results do not change).
- A bridge comparison draws the same number of in-city sites from all city street nodes, with outside stations fixed, to separate the effect of the scope change from the effect of the candidate pool.
- Report the existing network's need coverage, the mean and 5th to 95th percentile of each random benchmark, the number of draws below the existing network, and coverage of lower- and higher-income need.
