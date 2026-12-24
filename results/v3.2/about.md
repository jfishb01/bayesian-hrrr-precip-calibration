### The model

v3.2 is a hurdle model that corrects HRRR's hourly rain forecasts for a 5 x 5 block of 3 km cells around Ranch Brook, fitted separately for each hour ahead from 1 to 18 hours. A logistic regression gives the chance that a cell gets measurable rain in the hour, and a gamma distribution whose spread grows with the mean gives the amount if it does. Each cell gets its own offset in both parts, partially pooled toward the block average. Forecasts are drawn together with a Gaussian copula, so nearby cells and neighbouring hours tend to be wet or dry, and heavy or light, at the same time. The strength of that link is the same at every hour ahead.

### Inputs

The inputs are the same as v3.1's. Both parts describe the nearest storm in the HRRR forecast, found the way MODE (the object-based verification method from NCAR) finds them, by smoothing the forecast and outlining connected areas of rain. The 30 km total follows the neighbourhood approach used to post-process convection-allowing forecasts such as HREF.

The chance of rain uses
- distance to the nearest HRRR rain
- storm size
- 30 km precipitation total
- moisture

The amount uses
- the cell's HRRR amount
- storm intensity
- storm size
- 30 km precipitation total
- moisture

### What changed

The change being tested against v3.1 is the copula, which combines v2.8's link between cells with v1.8's link between hours. It was tuned on the training summers after the fit, so the draws match how observed rain is correlated by distance and from one hour to the next. The regressions weren't refitted. v3.1's fits are reused, so the forecast for any one cell and hour is unchanged apart from sampling noise.

### Why

v3.1 drew each cell and hour on its own, which made its storms too small, too patchy and too short-lived. That left its forecasts of block-average rain and of totals over several hours far too sure of themselves, and those matter more for flash floods than a single cell in a single hour.

### Did it work

Yes. Correlation between cells and from one hour to the next is now close to observed, and the number of hours with rain somewhere in the block is about right. Forecasts of the block average and of totals over several hours are clearly better than v3.1's at every hour ahead, and match v2.8's where the two can be compared. Single-cell scores are the same as v3.1's, as expected.

### Still underperforming

There are too few heavy hours at long leads, which linking the draws can't fix. The wettest hour in the block, too large in v3.1, is now about right at short leads but too small at long leads. v3.1's looked closer there only because its unlinked cells gave it many separate chances at a large value. Storms still cover the whole block, or last three hours or more, a little less often than observed. The ranges for the block average are slightly too wide. The eastern edge of the block still gets too few heavy hours.

### Comparison to baselines

v3.2 beats both raw HRRR and the summer climatology at every hour ahead, for single cells and for the block average. Its gain over climatology is largest at the shortest leads and shrinks out to 18 hours. For single cells, its gain over HRRR is smallest at 1 hour and grows to a steady level by about 7 hours.
