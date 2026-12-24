### The model

v3.1 is a hurdle model that corrects HRRR's hourly rain forecasts for a 5 x 5 block of 3 km cells around Ranch Brook, fitted separately for each hour ahead from 1 to 18 hours. A logistic regression gives the chance that a cell gets measurable rain in the hour, and a gamma distribution whose spread grows with the mean gives the amount if it does. Each cell gets its own offset in both parts, partially pooled toward the block average. Forecasts are drawn for each cell and hour on their own.

### Inputs

Both parts describe the nearest storm in the HRRR forecast, found the way MODE (the object-based verification method from NCAR) finds them, by smoothing the forecast and outlining connected areas of rain. The 30 km total follows the neighbourhood approach used to post-process convection-allowing forecasts such as HREF.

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

The change being tested against v3.0 is these storm features, which replace v3.0's fourteen rings of nearby HRRR rain and its blend of radar with HRRR. The cell offsets were also rewritten in a form the sampler handles better, centred and summing to zero, which made the fits about three times faster and shouldn't change the predictions.

### Why

v3.0's rings overlapped heavily, so their effects traded off against each other and jumped from one hour ahead to the next. That made them hard to read and blocked any plan to smooth them across hours. The radar blend was poorly pinned down and is what kept v3.0 from converging at two of its hours ahead. A few distinct storm features, each part with its own set, should give steadier effects with no loss in skill.

### Did it work

Mostly. Every hour ahead now converges, though three narrowly miss our strict rule, and the effects in the chance part change smoothly with hours ahead. Overall the scores match v3.0's, but the chance of rain and heavy rain are slightly worse at 1 hour. The storm intensity, storm size and 30 km total effects in the amount part still move up and down between hours ahead, but by no more than chance would explain.

### Still underperforming

Because each cell and hour is drawn on its own, forecast storms are too small, too patchy and too short-lived. The model also forecasts too few heavy hours at long leads and too large a wettest hour at short leads. The wettest hour is further off than in v3.0, while the storm problems are unchanged. v3.0 wasn't fitted at long leads, so the heavy hours there can't be compared. The eastern edge of the block gets too few heavy hours.

### Comparison to baselines

For single cells, v3.1 beats both raw HRRR and the summer climatology at every hour ahead. Averaged over the whole block, its gain over climatology is nearly gone by about 9 hours. Its gain over climatology is largest at the shortest leads and shrinks out to 18 hours. Its gain over HRRR is smallest at 1 hour and grows to a steady level by about 7 hours.
