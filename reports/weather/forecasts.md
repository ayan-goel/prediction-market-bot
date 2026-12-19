# Forecast provenance

This study uses forecasts for a fixed decision at 09:00 local civil time, never a retrospective best estimate of the weather. Kalshi’s settlement source is contract-specific. The seven series used here cite an NWS Climatological Report in May–July 2026. The [December New York series](https://external-api.kalshi.com/trade-api/v2/markets/KXHIGHNY-26DEC19-B44.5) instead names The Weather Company. Verify current rules again before applying a historical model.

## What was knowable

| Input | Field and time | Retained station-days |
|---|---|---:|
| [GFS global](grid.tsv) | Maximum of 24 forecast hours from 00 UTC | 637 |
| [HRRR](grid.tsv) | Same calculation from the independent HRRR model cycle | 637 |
| [GFS MOS](mos.tsv) | Station daytime maximum on the 00 UTC guidance card | 644 |
| [National Blend of Models](blend.md) | Station daytime high on the 06 UTC NBE card, with 14 dated fallbacks | 644 |
| [NWS point matrix](nws.tsv) | Latest matching morning matrix issued before the one-hour cutoff | 452 |

These inputs are correlated. GFS MOS is postprocessed guidance and the National Blend combines multiple models. The equal-weight forecast is an average of available high temperatures, not a set of independent ensemble draws. Raw forecast errors are calibrated per city and source to account for station offsets and different forecast windows.

### Grids

[Open-Meteo single runs](https://open-meteo.com/en/docs/single-runs-api) preserves model initialization times. We requested GFS global and HRRR by explicit 00 UTC run, climate-station coordinates, Fahrenheit and UTC timestamps. We required all 24 hourly values in the [local standard-time climate day](https://www.weather.gov/byz/climate_explain). This starts at 01:00 daylight time in summer. The hourly maximum can miss a peak between samples. The June 11 HRRR run was unavailable and all seven GFS time series for that date returned nulls. Neither was backfilled.

The [release audit](release.tsv) checks the last modification of every contributing hourly source file in the public [GFS](https://noaa-gfs-bdp-pds.s3.amazonaws.com/?list-type=2&prefix=gfs.20260715/00/atmos/gfs.t00z.pgrb2.0p25.f0) and [HRRR](https://noaa-hrrr-bdp-pds.s3.amazonaws.com/?list-type=2&prefix=hrrr.20260715/conus/hrrr.t00z.wrfsfcf) archives. For all retained station-days the latest required object was present by 04:26:16 UTC for GFS and 02:05:08 UTC for HRRR. Both precede the assumed 08:00 UTC availability and the earliest 13:00 UTC decision. These timestamps bound the public model inputs, not the exact time a third-party server finished processing them.

### Stations and points

The [Iowa Environmental Mesonet archive](https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py?help) supplies GFS MOS. Use the [MAV](https://vlab.noaa.gov/web/mdl/mav-card) maximum in the next 00 UTC column, not the overnight minimum in the following 12 UTC column. The run timestamp plus eight hours is a conservative assumed availability time. We do not have a historical receipt clock for each bulletin.

The [IEM text archive](https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?help) supplies NWS point forecast matrices. We match the archive and WMO timestamps, exact station heading and target date, require a point within 8 km and take the first labeled daytime maximum. The issue plus a full hour must be strictly earlier than 09:00. Denver’s point describes downtown, too far from the airport. We omit that source for Denver. Other missing point days get no replacement forecast.

| Series | Station | NWS office | Point days |
|---|---|---|---:|
| KXHIGHNY | Central Park, KNYC | OKX | 85 |
| KXHIGHCHI | Chicago Midway, KMDW | LOT | 92 |
| KXHIGHMIA | Miami International, KMIA | MFL | 62 |
| KXHIGHPHIL | Philadelphia International, KPHL | PHI | 56 |
| KXHIGHAUS | Austin Bergstrom, KAUS | EWX | 89 |
| KXHIGHDEN | Denver International, KDEN | BOU | 0 |
| KXHIGHLAX | Los Angeles International, KLAX | LOX | 68 |

[Daily bulletins](climate.tsv) provide an additional outcome check. The text parser accepts a labeled prior-day maximum and skips preliminary intraday readings. Multiple bulletins can refer to one station-day. The market collector verifies all seven stations independently against the IEM climate index. Observed highs enter fitting only after the corresponding market settles.

## Reproduce inputs

The archived inputs are committed so the study can run offline. To refresh outside the repository, use separate caches and compare versions before replacing any evidence. From the project root with the research environment installed, set `OUT` to a new directory and `CACHE` to a writable cache directory.

```bash
mkdir -p "$OUT"
export PYTHONPATH=research
for source in grid mos nws climate; do
  research/.venv/bin/python -m weather.forecasts "$source" "$CACHE/$source" "$OUT/$source.tsv"
done
research/.venv/bin/python -m weather.release "$CACHE/release" "$OUT"
research/.venv/bin/python -m weather.blend > "$OUT/blend.tsv"
```

Sources are NOAA, NWS, Iowa State University and [Open-Meteo](https://open-meteo.com/). Open-Meteo data are provided under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Forecast maxima and calibrated probabilities are derived here.
