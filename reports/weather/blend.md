# National Blend of Models station highs

[blend.tsv](blend.tsv) contains **644 unique station-days** from May 1 through July 31, 2026. Each station has 61 development days and 31 July holdout days. The source code is `nbm`. Coverage here is for forecasts alone. The separate market join must enforce the NWS Climatological Report rule and all other [protocol](protocol.md) exclusions.

## What the forecast measures

The [NOAA archive](https://noaa-nbm-grib2-pds.s3.amazonaws.com/blend.20260501/06/text/blend_nbetx.t06z) stores operational NBM Extended (NBE) text guidance at `https://noaa-nbm-grib2-pds.s3.amazonaws.com/blend.YYYYMMDD/06/text/blend_nbetx.t06z` using the **UTC cycle date**. The 06Z cycle can fall on the preceding local evening in Los Angeles. The target day comes from the forecast's validity window.

The NBE station cards for [v4.3](https://vlab.noaa.gov/web/mdl/nbm-textcard-v4.3#nbe) and [v5.0](https://vlab.noaa.gov/web/mdl/nbm-textcard-v5.0#nbe) define the CONUS `TXN` maximum as the 18-hour high in degrees Fahrenheit from 12Z on the target day through 06Z the next day. NOAA labels the maximum at **00Z the following day**. The 12Z column holds the low. This native high covers a different window from a full NWS climatological day. For example, in New York the window is 08:00 to 02:00 EDT the next day. Highs outside the overlap can produce forecast errors even if the daytime forecast is accurate.

The extractor checks the exact station ID, model version, cycle, valid weekday and day of month, UTC column, forecast hour and fixed-width high. It rejects blanks, missing values (`-99`), malformed fields, highs outside 0–150°F and conflicting duplicates. Repeated Denver cards agreed for all selected forecasts. No observed temperatures, hourly reconstruction, climatology columns or later forecasts enter the panel.

## Timing and exceptions

`issued` is the 06Z model cycle. `available` is a conservative decision input set to cycle time plus four hours, in UTC epoch seconds. A card qualifies only if its S3 `Last-Modified` is between the cycle and 09:45Z that date, leaving at least 15 minutes before the assumed 10Z availability. S3 metadata dates the archived object and does not establish the exact first public release. The 90 accepted objects were last modified from 06:37:38 to 07:00:51 UTC on their cycle dates. The earliest local decision is 13Z.

The first choice is the target date's 06Z run at forecast hour 18 (630 rows). If unavailable, the previous date's 06Z run must independently qualify and explicitly forecast the target at hour 42. It keeps the earlier issue and availability timestamps. Two target-date objects failed the timing check for all seven stations.

| Target | Rejected 06Z object last modified (UTC) | Selected cycle (UTC) | Selected object last modified (UTC) |
| --- | --- | --- | --- |
| May 5 | [May 5 14:07:19](https://noaa-nbm-grib2-pds.s3.amazonaws.com/?list-type=2&prefix=blend.20260505/06/text/blend_nbetx.t06z) | May 4 06:00 | May 4 06:38:58 |
| May 7 | [May 7 13:04:22](https://noaa-nbm-grib2-pds.s3.amazonaws.com/?list-type=2&prefix=blend.20260507/06/text/blend_nbetx.t06z) | May 6 06:00 | May 6 06:44:18 |

Those 14 forecasts have one additional day of lead time. No station-days remain missing. For a uniform lead comparison, exclude May 5 and May 7. The selected runs use v4.3 through the May 5 target and v5.0 thereafter. NOAA's [version history](https://vlab.noaa.gov/web/mdl/nbm-versions) records the May upgrade and a July 28 temperature update.

## Station identity

The NBM [v4.3](https://vlab.noaa.gov/web/mdl/nbm-stations-v4.3) and [v5.0](https://vlab.noaa.gov/web/mdl/nbm-stations-v5.0) lists include all seven IDs. The links below give NWS station metadata. Matching uses the printed ID without nearest-station substitution.

| Series | NWS station | 09:00 local in UTC |
| --- | --- | --- |
| KXHIGHNY | [KNYC · Central Park](https://api.weather.gov/stations/KNYC) | 13:00 |
| KXHIGHCHI | [KMDW · Chicago Midway](https://api.weather.gov/stations/KMDW) | 14:00 |
| KXHIGHPHIL | [KPHL · Philadelphia International](https://api.weather.gov/stations/KPHL) | 13:00 |
| KXHIGHMIA | [KMIA · Miami International](https://api.weather.gov/stations/KMIA) | 13:00 |
| KXHIGHAUS | [KAUS · Austin-Bergstrom](https://api.weather.gov/stations/KAUS) | 14:00 |
| KXHIGHDEN | [KDEN · Denver International](https://api.weather.gov/stations/KDEN) | 15:00 |
| KXHIGHLAX | [KLAX · Los Angeles International](https://api.weather.gov/stations/KLAX) | 16:00 |

The NBM lists use the older name “Bergstrom AFB” for KAUS at the Austin-Bergstrom coordinates. KPHL has a coordinate discrepancy of about 4 km between NBM (39.8605, −75.2708) and NWS station metadata (39.87327, −75.22678). Both identify KPHL. The station ID match alone does not establish sensor-level collocation.

## Reproduction

From the repository root, run `research/.venv/bin/python research/weather/blend.py > blend-check.tsv` and compare the result to [blend.tsv](blend.tsv). The script requests 24 KiB per station-day and logs the target, station, target-date object's last modification time and selected cycle epoch (or `skip`) to standard error. Changes to archived objects or station ordering can change coverage. Run `research/.venv/bin/python -m pytest -q research/weather/test_blend.py` for parsing, timing and export checks.
