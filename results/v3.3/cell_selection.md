Fitting all 314 cells would take far longer, and neighbouring cells see nearly the same rain, so a quarter of them were fitted. A fraction sets the spacing between cells, so the same rule can be used in other watersheds.

The cells were picked with the local pivotal method (Grafström, Lundström and Schelin 2012), a random sample that spreads itself out. Neighbouring cells compete for a place, so two similar cells are rarely both picked. Here similar means close on the map and at a similar height in HRRR's terrain.

- Every cell was equally likely to be picked, and none was forced in or out. Ranch Brook's main cell wasn't picked.
- No rainfall data was used, so the choice can't favour cells that are easy to forecast.
- The pick is one draw with the project's usual seed (6300). `select_cells` in `models/v3.3/storm_gamma_basin.py` reproduces it, and `models/v3.3/cells.csv` lists every cell.
- A cell counts as inside the basin if its centre is. Basin averages also use the cells that only partly overlap the basin.
