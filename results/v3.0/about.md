### The model

v3.0 is a hurdle model that corrects HRRR's hourly rain forecasts for a 5 x 5 block of 3 km cells around Ranch Brook, fitted separately for each hour ahead from 1 to 7 hours. A logistic regression gives the chance that a cell gets measurable rain in the hour, and a gamma distribution whose spread grows with the mean gives the amount if it does. Each cell gets its own offset in both parts, partially pooled toward the block average. Forecasts are drawn for each cell and hour on their own.

### Inputs

Both parts use the same inputs. The rings describe HRRR's rain around each cell, out to about 15, 45 and 115 km, so a storm that HRRR puts slightly in the wrong place still counts.

The chance of rain and the amount both use
- a blend of the cell's HRRR amount and the latest radar rainfall, with a fitted weight in each part
- the heaviest HRRR rain in each of the three rings
- the share of each ring that is wet
- distance to the nearest HRRR rain
- the same ring and distance inputs from the forecast hours before and after
- moisture

### What changed

v3.0 is the first v3 version, so it is compared with v2.6, which it is built from. v2.6 was fitted at 12 hours ahead only. v3.0 keeps the same model and inputs but fits each hour ahead on its own, with nothing shared between them.

### Why

A forecast an hour ahead and one half a day ahead shouldn't trust HRRR and radar by the same amount. Fitting each hour ahead on its own shows how the effects change, which is needed before they can be made smooth across hours.

### Did it work

Partly. The forecasts are good at every hour ahead that was fitted, but the fits at 4 and 5 hours didn't converge, because the amount part couldn't settle on how much to rely on radar or HRRR. The ring inputs overlap heavily, so their effects trade off against each other and jump between hours. The full run was stopped after 7 hours for these reasons.

### Still underperforming

Because each cell and hour is drawn on its own, forecast storms are too small, too patchy and too short-lived. The model also forecasts too few heavy hours at the shortest leads, and the eastern edge of the block gets the fewest. Its wettest hour is close to the observed one.

### Comparison to baselines

For single cells, v3.0 beats both raw HRRR and the summer climatology at every hour ahead that was fitted. Its gain over climatology is largest at 1 hour and shrinks with hours ahead, while its gain over HRRR is smallest at 1 hour and grows. Averaged over the whole block, it still beats climatology, but only slightly by 5 to 7 hours.
