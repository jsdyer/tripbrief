# Trip Brief

[Open Trip Brief](https://coolcode.ca/tripbrief/) · A private itinerary beside the current Canadian travel advisory index.

<!-- coolcode:guide -->
Explore the world map or search the destination list. Pick a colour to filter by Canada’s headline advice level. Stripes flag separate regional advice, so follow the official link for affected areas. Choose Caribbean or Europe to see small destinations more clearly. Add stops to see a numbered map in My trip.

Add destinations to your trip, set arrival/departure dates and write notes. The tab keeps these in memory until you explicitly save on this device or export a file. Loading a previously saved trip highlights changes from its saved advisory evidence. Export JSON for later editing, or a self-contained HTML brief to open offline and print to PDF. Delete the device copy separately from clearing the current tab.

Advice is checked hourly and every destination links to its official page. The checked time, source edition and individual official update dates mean different things. The summary does not include all regional boundaries, entry rules or health advice. Dates organize your itinerary; they do not predict future conditions or determine visa eligibility. Review full official advice before departure and while travelling. Exported briefs can become outdated.
All destination details and offline briefs link to the official entry and exit section and IRCC’s Canadian entry document route. France, Japan and Mexico also have independently dated short-stay summaries for regular Canadian passports.
Open Travel money to see the same budget in two currencies, compare it with earlier reference rates and split it into daily amounts. Opening it from a dated stop uses both travel dates, including arrival and departure. The amount stays in this tab.

Planning a Canadian stop? Compare federal hotel guides by city and date. The calendar opens separately and receives no itinerary details.
In Passports abroad, choose rank 2 for 2025–26 and try Italy. Its table lists 958 passports issued, down from 1,322 the previous year. The 2023–24 edition uses a different measure.
<!-- /coolcode:guide -->

[Compare federal hotel guides by city and date](https://coolcode.ca/expensereceipt/#hotels)

[Open Travel money →](https://coolcode.ca/tripbrief/#money)

## Development

No API key, database or paid service is required. Python 3.12+ and Node 24 are used in CI.

    python3 scripts/refresh.py
    node --test tests/*.test.mjs
    python3 -m unittest discover -s tests -v
    python3 scripts/build.py
    python3 -m http.server 8000 --directory dist

For the browser checks, install tests/browser-requirements.txt and provide a working Chrome through CHROMIUM_PATH. CI uses the installed google-chrome on Ubuntu 24.04.

## Data and updates

The [official version 2 advisory index](https://www.international.gc.ca/opendata/data/v2/countries) includes French names for search. It is available under the [Open Government Licence–Canada](https://open.canada.ca/en/open-government-licence-canada); see the [dataset listing](https://open.canada.ca/data/en/dataset/bef2ebb3-ca9a-485f-aaff-5dc36eb89426). Trip Brief is independent and is not endorsed by the Government of Canada.

config/source.json declares the reviewed source, minimum record count and observed-change limit. The API’s date-created field records when it generated the response. Each destination has a separate publication time. Collection rejects an API error, a response more than six hours old, timestamps in the future or moving backwards, conflicting risk labels, malformed records, unexpectedly missing destinations and HTTP failures. Temporary connection failures and selected transient HTTP errors get at most two retries after 5 and 15 seconds. A refusal, rate limit, Retry-After instruction or invalid data stops that run. The successful check time is taken after receipt. A failed refresh does not overwrite the last good source capture. web/data/index.json contains only public advice; web/data/status.json is a small status probe with the actual successful check time, source edition, destination count and capture hash. Unchanged advice advances the check time, never its official publication time. The log retains up to 500 observed differences. It gives changes to the headline level or regional flag priority within each batch. The first version 2 check compares the full listing with the previous capture and preserves earlier observations. Detection times can be later than official publication dates.

.github/workflows/pages.yml refreshes at minute 29 every hour, tests, builds, runs real browser interactions, commits validated source captures and deploys Pages. The separate weekly .github/workflows/schedule-guard.yml renews only explicitly allowlisted workflows. The independent CoolCode server scheduler should dispatch pages.yml hourly as a second scheduler; GitHub schedules can be delayed or disabled. A probe older than six hours is shown as stale in the app.

## Travel money

The [Frankfurter v2 API](https://frankfurter.dev/) supplies a single provider’s [ECB reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) via `https://api.frankfurter.dev/v2/rates?providers=ECB&base=EUR&from=YYYY-MM-DD`. The API is public and keyless. We preserve original EUR quotes and dates. The calculator multiplies the amount by the destination quote divided by the starting quote on the same date. It compares against the last date on or before the chosen lookback, or the first available date for a shorter series. It labels the exact dates. Charges and local price differences are outside this estimate.

The existing hourly workflow checks for weekday updates at 16, 19 and 22 UTC until the reference date is current. It writes `web/data/money.json` only after validating the 90-day series, keeps the previous copy and warns on failures. The latest public reference date is visible separately from advisory checks. The browser reads only the saved series. Budget, choices, dates and trip notes never go to the rate provider. Calculator settings are excluded from saved and exported plans.

## Expand or customize

Add verified currency shortcuts by editing the destination code lists in `web/money-model.mjs`. The selectors always include every currency in the latest saved release. To force a rate update outside the collection window, run `python3 scripts/travel_money.py --refresh`, run the test and build commands above and commit the reviewed changes to main.


Edit config/source.json to change the checked record floor or retained-change limit, then run the refresh, test and build commands above and commit the validated changes to main. Ordinary users can add any available destination using search without editing a preset list.

To extend the app, preserve official country/territory codes (including PT-20), regional flags, timezone-aware timestamps, input validation and the separation between checked and published dates. The collector does not scrape full destination advice.

## Updating the local map

[Explore the map](https://coolcode.ca/tripbrief/#map) or [locate the Azores](https://coolcode.ca/tripbrief/?destination=PT-20#map). Both maps use the same checked-in drawing. The hourly advisory capture supplies every level and regional flag at display time. A marker locates a destination approximately. It has no street or routing meaning. The list and the official links still work when map loading fails or a new code has no reviewed geometry. Short names can overlap at very small scales, so the text controls provide every choice. The offline HTML brief keeps the dated advice as text.

The generalized outlines come from [Natural Earth 1:50m map units](https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2/geojson) and its breakaway/disputed areas layer, [public domain](https://www.naturalearthdata.com/about/terms-of-use/). The rectangular projection stretches high latitudes. Outlines are orientation aids and cannot determine territorial claims or the extent of a warning. Grey includes Canada, areas without a matching destination and places excluded by filters. The colour for a striped destination is its overall headline, even when specific regions carry a different warning.

For an editorial geography update, download `ne_50m_admin_0_map_units.geojson` and `ne_50m_admin_0_breakaway_disputed_areas.geojson` from the versioned source above. In a separate Python environment with Shapely 2.1.2, run `python scripts/map_shapes.py ne_50m_admin_0_map_units.geojson ne_50m_admin_0_breakaway_disputed_areas.geojson`. The normal build needs neither Shapely nor a map service. The script checks both input hashes and verifies coverage against the current advisory codes. Review new codes and source changes before replacing the hashes. Commit the regenerated `web/data/map.json` and repeat the tests and publication steps above.

Most joins use ISO_A2_EH. The script separates the Canary Islands and Azores, picks Bonaire from the Caribbean Netherlands and supplies an approximate Gibraltar point missing at this scale. It groups the West Bank and Gaza with the combined Israel and Palestine advice, places northern Cyprus with Cyprus and Somaliland with Somalia, and follows [Canada’s Ukraine advice](https://travel.gc.ca/destinations/ukraine) for Crimea. Always check the destination page for the specific places in your itinerary.

## Privacy and exports

The map makes no requests for tiles, geocoding or device location. Selecting places leaves the URL unchanged. No itinerary is uploaded. Save/load uses the browser's local storage only when requested. JSON and HTML exports contain your notes and dated advisory evidence; store or share those files deliberately. Source links and the usual CoolCode visit counter make ordinary web requests. Clearing the tab and deleting its saved copy are separate actions. Imports are size limited, schema validated and rendered as text.

## Integration

tool.json declares the homepage card, guide, source and freshness probe. The hub owns its registry, sitemap, audit and Worker routing. Cloudflare needs only the existing /tripbrief/ route; no secret or additional backend is needed.

## Destination entry and import routing

[Entry directory](https://coolcode.ca/tripbrief/entry/) links every current destination to its Global Affairs Canada entry section. The France, Japan and Mexico pages cover regular Canadian passports and tourism. The official page’s update and the successful entry-section check are separate dates. The directory links to IRCC for Canadian entry documents, CFIA for personal food and AIRS, and Transport Canada for vehicle admissibility.

The separate weekly entry collector verifies the entire normalized text of each reviewed destination section against its SHA-256 before advancing the date. A changed section needs editorial review against the current official page. Check the source text, update the summary and hash in `web/data/entry-requirements.json`, run `python scripts/entry_checks.py` and repeat the build and browser tests. The main advisory index retains its independent hourly cadence.

## Passports abroad

[Play the passport quiz](https://coolcode.ca/tripbrief/#passports). This historical game uses the passport graphics’ accessible text tables in [Global Affairs Canada’s annual consular reports](https://international.canada.ca/en/global-affairs/corporate/reports/consular). It does not use itinerary details or current risk levels. The two top-ten lists count passports issued. The 2023–24 top five lists services. Reports of loss and theft are separate and include residents abroad. An unlisted place has no displayed count. The selected edition can appear in the URL. A guess stays in the tab.

Review new editions annually, independently of the travel-advice checks. Download the official HTML and preserve it as `gzip -n -c report.html > data/passports/YYYY-YYYY-YYYY-MM-DD.html.gz`. Append its year, URL, section anchor, exact English measure, row count, retrieval date, uncompressed SHA-256 and archive path to `config/passports.json`. Run `python3 scripts/passports.py > /tmp/passports.json`, check the text caption, limits, totals and scope, and copy to `web/data/passports.json` only after comparison. Keep earlier captures. Run the regular tests, build and Pages publication steps. The year, destination and rank controls derive from the reviewed lists.
