---
name: watershed-forecast
description: Gives the user the command that forecasts rain over the Winooski River basin or a gauged watershed inside it (Mad River, Dog River, Ranch Brook and others) at a chosen percentile. Use when the user asks for a rain or storm forecast for a named watershed, analysis time, lead hours or percentile.
---

Work out four values, then give the user one command to run. Don't run the forecast yourself unless they ask.

```bash
uv run python -m app.forecast -w "<watershed>" -t <analysis time> -l <leads> -p <percentile>
```

1. **Watershed.** Run `uv run python -m app.forecast --list` for the allowed names and IDs, and put the ID in the command. If the name fits several, ask which one, giving their areas. If it isn't listed, say so and show the list. Never swap in a nearby watershed.
2. **Analysis time.** The hour the HRRR run starts, not the time being forecast. Write it as `2024-07-10T18` in UTC. If the user gives local time, add Vermont's summer offset instead, as in `2024-07-10T14:00-04:00`.
3. **Lead hours.** Hours after the analysis time, within 1-18, as `1-12` or `6`. If the user gives clock times for the rain, convert them to leads and tell them the range you used.
4. **Percentile.** Above 0 and below 100. A higher one is a wetter forecast. For wording like "worst case", ask for a number.

If the user wants a GIF, animation or map of the storm, or wants to compare it with raw HRRR or observed rain, add `--gif`. It saves one GIF next to the NetCDF file with the storm, raw HRRR and observed rain side by side. The maps cover the basin, 30 km around it and all 18 lead hours, with the requested watershed in red. All 18 hours must then fall in June to August. 2025 and 2026 are held out for testing, so observed rain is left out for them.

Ask for any of the four values that is missing instead of guessing.

Every forecast hour must fall in June to August of 2021 to 2026. Live forecasts aren't supported yet, so say so if the user asks for the current weather.

With the command, say in a sentence or two what it does. It simulates 1,000 storms, ranks them by watershed-average rain over the lead hours, and saves the storm at that percentile as a NetCDF file in `outputs/`. Add `-o <path>` if they want it elsewhere.
