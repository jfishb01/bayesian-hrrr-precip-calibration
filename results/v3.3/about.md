### The model

v3.3 is v3.2 applied to the whole Winooski River basin instead of the 5 x 5 block of cells around Ranch Brook. It is the same hurdle model with the same inputs, fitted separately for each hour ahead from 1 to 18 hours. A logistic regression gives the chance of measurable rain in the hour, a gamma distribution gives the amount if it rains, and a Gaussian copula links the draws across cells and hours.

### What changed

- The model was refitted at 79 of the 314 cells inside the basin. The coefficients are shared by every cell, so the other 235 can be forecast without being fitted.
- Each fitted cell has its own offset, as in v3.2. An unfitted cell gets a random offset in each draw, taken from the spread the fitted cells' offsets follow.
- The copula was retuned at the fitted cells, since the basin has much longer distances than the block.
- Predictors are standardized over the fitted cells, and storms are found on a larger HRRR grid, so storm size and intensity can differ slightly from v3.2's when a storm reaches the edge of the block's grid.

### Did it work

Yes. Cells that weren't fitted are forecast almost as well as those that were, and scores at Ranch Brook's cells are about the same as v3.2's. Basin-average rain is forecast much better than by raw HRRR or climatology at every hour ahead.

### Still underperforming

Too little rain is forecast on high ground, mostly at cells that weren't fitted, and less than v3.2 gave at Ranch Brook's cells. Elevation isn't a predictor yet and is planned for v4. Heavy basin-wide rain is still forecast too rarely, and ranges for later six-hour totals are too narrow.
