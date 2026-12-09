# Malicious URL Explorer

## Authors

- **Author #1: Thel Nu Zaw** — [@ThelNuZaw](https://github.com/ThelNuZaw) — data collection, storage, and Fetch page.
- **Author #2: Kiana Bakrani** — [@kiana-bakrani](https://github.com/kiana-bakrani) — data analysis, visualization, and Results page.

## Project Description

Malicious URL Explorer is a Python application that uses URLhaus reports to explore malware distribution URLs by threat category, tag, hosting country, and reporting date.
Users choose records on a Flask Fetch page, then analyze the saved dataset on a separate Results page.
The application saves URL metadata in local CSV files, displays defanged URLs, and caches hosting-country lookups.
It calculates daily reporting counts, category summaries, offline percentages, and a fitted linear trend using pandas and NumPy.
Matplotlib time-series charts and a country comparison map help users interpret the selected records and export plots or summary tables without opening the reported URLs.

## Run the app on your laptop

Use **Python 3.11 or newer**. Fresh setup was verified on macOS with Python 3.14.0; the project has also been tested with Python 3.13.9. Windows and Linux commands are provided but have not been tested on those operating systems. Install Python and Git first. The project dependencies are pinned in `requirements.txt`.
Flask serves the app locally in your browser. Run all commands from the project directory
and keep the terminal open while using the app.

**First time?** Complete step 1, then try **Sample data** in step 2. It needs no API key or DB-IP database. For real records, follow **Live URLhaus data** instead. Run only the command block for your operating system; do not run both versions.

### 1. Clone the repository and install dependencies

Open Terminal (macOS/Linux) or PowerShell (Windows) in the folder where you want to store the project. If you already cloned the repository, open its folder in your terminal and skip the first two commands. The project directory is the folder containing `app.py` and `requirements.txt`.

**macOS/Linux:**

```bash
git clone https://github.com/kiana-bakrani/CS122-Malicious_URL_Explorer.git
cd CS122-Malicious_URL_Explorer
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
mkdir -p data/cache
curl --fail --location https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson -o data/cache/countries.geojson
```

The commands above are for macOS and Linux. On Windows, use PowerShell:

```powershell
git clone https://github.com/kiana-bakrani/CS122-Malicious_URL_Explorer.git
cd CS122-Malicious_URL_Explorer
py -3 --version
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force data/cache
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson" -OutFile "data/cache/countries.geojson"
```

These commands create an isolated Python virtual environment at `.venv` and install packages from `requirements.txt`. Later commands use that environment's Python directly, so you do not need to activate it. Internet access is needed to install packages and download the map boundaries.
If the version check shows Python older than 3.11, install a newer Python before proceeding.

### 2. Choose sample data or live data

#### Sample data

This is the quickest way to check that installation worked.

**macOS/Linux:**

```bash
.venv/bin/python demo.py
URL_EXPLORER_DEMO=1 .venv/bin/python -m flask --app app run --port 5124
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe demo.py
$env:URL_EXPLORER_DEMO = "1"
.\.venv\Scripts\python.exe -m flask --app app run --port 5124
```

When Flask prints `Running on http://127.0.0.1:5124`, leave the terminal running and open [http://127.0.0.1:5124/](http://127.0.0.1:5124/) in your browser. You should see a sample-data notice and a table of records. Search the generated
records, then choose **View Results**. You can also open
**http://127.0.0.1:5124/results** directly to try filters, charts, and exports.

Both pages clearly label the records as invented sample data. Demo mode uses
`data/demo/`, never calls the live URLhaus API, and does not replace the real
`data/filtered_urls.csv`. It demonstrates the interface and analysis; it does not
represent a live-data collection run. Stop the server with **Control+C**.

#### Live URLhaus data

1. Stop a running demo server with Control+C.
2. Copy `.env.example` to `.env` (`cp .env.example .env` on macOS/Linux, or
   `Copy-Item .env.example .env` in PowerShell). If `.env` already exists, edit it instead of overwriting it. Set `URLHAUS_AUTH_KEY=your_key_here` in that file. Get a free key through the
   [URLhaus API page](https://urlhaus.abuse.ch/api/). Replace `your_key_here` with the actual key and save the file. Keep `.env` local and do not commit it to Git.
3. Follow [Hosting-country lookup](#hosting-country-lookup-author-1) below to install the DB-IP country database.
   Return here after the database verification succeeds. Without it, newly collected country values can remain `Unknown`.
4. Start Flask without the demo setting.

**macOS/Linux:**

```bash
unset URL_EXPLORER_DEMO
.venv/bin/python -m flask --app app run --port 5124
```

**Windows PowerShell:**

```powershell
Remove-Item Env:URL_EXPLORER_DEMO -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m flask --app app run --port 5124
```

Once Flask prints its local address, open [http://127.0.0.1:5124/](http://127.0.0.1:5124/). The first load downloads URLhaus records and may take longer than later visits. You should see the latest records and a snapshot download time, without the sample-data notice.

Choose your search/date/threat/tag settings, click **Search**, then **View Results**. Search saves the complete matching dataset to `data/filtered_urls.csv`. Downloads reuse a five-minute cache; country lookup may still leave some records `Unknown` even with a working database.

Live data requires the user's own URLhaus Auth-Key; the project does not include a shared key or staged live cache. For a no-key walkthrough, use the invented sample dataset in the Sample data option. If an evaluator is given a saved dataset, place `filtered_urls.csv` in the project's `data/` folder and open `/results` without making a new API request. Copy its matching `filtered_urls.metadata.json` too to preserve the original Fetch settings. Without that file, the CSV can still be analyzed, but the original Fetch selections are unavailable.

### 3. Stop and restart

Stop Flask with **Control+C**. To restart, return to the project directory and repeat the sample or live start command for your operating system. No virtual-environment activation is needed because these commands use its Python executable directly.

### Troubleshooting

- **Port already in use:** stop the previous server, or use `--port 5125` and open
  `http://127.0.0.1:5125/` instead.
- **Missing Python module:** repeat the dependency-install command for your operating system, then start Flask with the same virtual-environment Python.
- **Country lookup unavailable:** check that `dnspython` and `maxminddb` are installed and the decompressed DB-IP file is at `data/cache/dbip-country-lite.mmdb`.
- **Template code or missing styles:** open the Flask address above instead of opening `fetch.html` directly.
- **No records:** broaden the search on Fetch. Results can only narrow the saved dataset.
- **Map boundaries missing:** repeat the map-download commands in step 1 for your operating system. These boundaries are separate from the DB-IP lookup database.
- **Missing URLhaus key:** use the sample-data route or configure `.env` for live Fetch.
- **No matching metadata:** imported CSVs remain usable; the original Fetch
  selections cannot be reconstructed reliably from their records.

### Optional automated checks

These checks are for contributors and are not required to run the app. On macOS/Linux:

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

On Windows, replace `.venv/bin/python` in both commands with `.\.venv\Scripts\python.exe`.

The tests use temporary files and mocked download requests; they do not require
an API key and do not visit reported malware URLs.

## Project responsibilities

- **Interface:** Flask Fetch and Results pages provide more than ten interactive controls across the two pages.
- **Data collection and storage (Author #1 — Thel Nu Zaw):** Retrieve URLhaus metadata, organize defanged URL records in local CSV files, and cache hosting-country lookups.
- **Data analysis (Author #2 — Kiana Bakrani):** Summarize country, threat, and tag counts; calculate daily additions and offline percentages; and fit a linear trend. Online-duration analysis remains a future improvement requiring repeated observations.
- **Visualization and summary storage (Author #2 — Kiana Bakrani):** Create a world map and daily time-series chart, support filtering and plot export, and save summary CSV files locally.

### Page responsibilities

The Flask application has two pages, with responsibilities split between the authors.

| Page | Owner | Interactive controls |
| --- | --- | --- |
| Fetch | Thel Nu Zaw (Author #1) | URL search, Show Filters button, start/end dates, threat/tag selection, Search button, Reset filters button, Download CSV button, preview pagination, clickable rows opening the Record details side panel, Results navigation |
| Results | Kiana Bakrani (Author #2) | Country dropdown, status dropdown, map/time-series toggle, line-grouping dropdown, Apply filters button, Save Plot button, Fetch navigation button |

The two pages provide more than ten interactive controls. Fetch shows status and a paginated preview. Results shows statistics, charts, expandable explanations, and export actions; empty selections display a clear message. URL search, date, threat, and tag selection belong on Fetch. Results uses country/status filters and chart controls.

The sections below describe each author’s implementation.

### Data Collection, Storage, and Fetch Page (Author #1)

**Author: Thel Nu Zaw**

#### Data collection and country lookup

- Download URLhaus CSV metadata using `requests` and a locally configured Auth-Key. pandas normalizes timestamps to UTC, removes missing/duplicate IDs, fills missing descriptive fields, extracts hostnames, and creates defanged URLs without visiting reported websites.
- Reuse snapshots younger than five minutes; the next request after expiry downloads a fresh export. The snapshot timestamp remains unchanged during reuse. Loading feedback, validation errors, and country-lookup warnings explain the current state.
- Resolve hostnames through DNS and look up public IPs in the local DB-IP database. One distinct country yields an ISO two-letter code; missing, conflicting, or unfinished lookups yield `Unknown`. Successful lookups are cached for 24 hours. The homepage enriches visible rows; Search enriches the full selection.

#### Search and preview

1. Open `/` to preview the latest 20 records. Enter an optional URL/domain fragment and open **Show Filters**. Dates are limited to the latest 30 UTC calendar days, including today, with future dates disabled.
2. Choose a dataset-derived threat category, displayed as **Malware Download** or **Command and Control** where applicable. The tag field suggests the ten most common tags within the selected dates; typing searches the full available list. Select one complete tag, or **All tags** to include untagged records.
3. Click **Search** to submit to `/fetch`. URL matching ignores capitalization. Review the applied filters, matching count, and country totals, then browse the paginated table: **Date Added (UTC), Defanged URL, Status, and Country**.
4. Use **Download CSV** for the full saved selection, **View Results** for analysis, or **Reset filters** to return to homepage defaults.

Online badges are green and Offline badges are gray. Table dates use `YYYY-MM-DD HH:MM:SS`; CSV timestamps retain their UTC offset.

#### Record details side panel

Click a row or its blue URL text to open **Record details** on the right. URLs use inactive `hxxp`/`hxxps` text; clicking them does not visit the reported website. The panel shows the record ID, status, full defanged URL, host, hosting country name, both UTC timestamps, threat, tags, and reporter. Missing host, tags, or reporter appear as a dash. `Last online` means the last recorded online observation, not the full online lifetime.

Close with **×**, **Escape**, or a click outside. Keyboard users can open the focused URL button with Enter or Space; focus returns there on close. The panel fits narrow screens and preserves filters, pagination, and saved data.

#### Saved files and teammate integration

| File | Purpose |
| --- | --- |
| `data/cleaned_urls.csv` | Reusable cleaned URLhaus snapshot |
| `data/filtered_urls.csv` | Full filtered, country-enriched selection read by Results |
| `data/filtered_urls.metadata.json` | Applied filters, record count, save time, and CSV checksum |
| `data/cache/country_cache.sqlite3` | Successful hostname-to-country lookups |

Each Search replaces the active saved selection. Results and CSV downloads use all matching rows, including those beyond the visible preview; downloads detect if another search has replaced the selection. Share the filtered CSV and matching metadata file to preserve its settings. Downloaded data, caches, and credentials are excluded from Git.

CSV columns: `id`, `dateadded`, `url`, `url_status`, `last_online`, `threat`, `tags`, `urlhaus_link`, `reporter`, `hostname`, `defanged_url`, and `country`. The original URL is retained alongside a defanged version containing `[.]`; missing timestamps are blank.

### Data Analysis, Visualization, and Results Page (Author #2)

**Author: Kiana Bakrani**

#### Data preparation and analysis

- Read the saved Fetch selection and use pandas to prepare a copy without changing the source CSV. Reporting dates are normalized to UTC, duplicate known record IDs are removed, and missing country/status information is handled explicitly.
- Group URL records by hosting country, threat category, malware tag, and reporting day. Daily additions describe when records were reported to URLhaus, not when attacks began. Zero-count days between the first and last valid reporting dates are included.
- Calculate online, offline, and unknown-status counts. Offline percentage is `offline / (online + offline) * 100`; unknown statuses are excluded from the denominator. Results displays N/A if no known status is available.
- Use NumPy's `polyfit(days, counts, 1)` to calculate an overall linear trend for daily totals. The trend describes the current country/status selection and is not a forecast. Large reporting spikes can dominate the fit, and fitted values can fall below zero even though actual counts cannot.

#### Time series and country map

- Generate labeled Matplotlib time-series charts with UTC reporting dates, daily counts, and a dashed overall trend. Users can display totals or separate lines by threat category or up to ten frequent malware tags. Tag groups can overlap because a record may contain several tags.
- Generate a Matplotlib country comparison map using Natural Earth boundaries and the country codes supplied by Author #1's DB-IP lookup. The map retains all countries under the chosen status filter and outlines the selected country in orange.
- Use a fixed logarithmic color scale so smaller counts remain distinguishable beside a dominant country. Positive counts are blue; countries with zero records in the status selection are gray. The scale is based on the full saved dataset and does not rescale when country/status controls change.
- Use pycountry to display readable country names independently of map coverage. The country dropdown lists only locations present in the saved dataset, includes their counts before status filtering, and puts the most common countries first. Unknown and unmapped locations are reported separately from mapped counts.

Hosting countries identify infrastructure locations, not attacker locations. Map values are URL-record counts, not unique server counts or population-adjusted rates.

#### Results controls and workflow

1. Open **View Results** after a Fetch search, or open `/results` to analyze an existing saved CSV. Review the record count and reporting dates; expand **Dataset details & Fetch selections** for the original search settings when matching metadata is available.
2. Choose **Hosting country** and **URL status**, a chart type, and time-series grouping where applicable. Click **Apply filters** to update the view. **Reset** restores the complete saved Fetch selection without changing its CSV.
3. Review the summary statistics and chart. Country selection filters statistics and time series; on the map it adds an outline while retaining other countries for comparison. The status filter applies to both views.
4. Expand the explanations for help interpreting statistics, reporting dates, trends, or logarithmic map colors. Empty selections show a clear message; the comparison map can remain visible even when the chosen country has no matching records.
5. Return to Fetch to change the underlying URL search, dates, threat, or source tag selection. Results cannot restore records excluded by Fetch.

Status values describe the saved snapshot, not live availability. Filtering to offline records necessarily produces 100% offline within that selection. Online-duration estimates are **not implemented**: repeated timestamped status observations would be required, and `last_online` alone does not establish a complete lifetime.

#### Exports and local summary storage

- **Save Plot (PNG)** downloads the exact displayed chart, including the selected grouping or comparison-map outline.
- Expand **Export summaries** to download individual CSV tables for country, threat, tag, daily additions, or status. These summaries use the selected country/status even when the map shows all countries.
- **Save summaries locally** writes all five CSV tables on the Flask computer, replacing previous files with the same names. Viewing Results does not write files, and empty selections do not overwrite existing summaries.

| Output | Location or delivery |
| --- | --- |
| Displayed plot | Browser PNG download |
| Individual summary table | Browser CSV download |
| Five locally saved summary tables | `data/summaries/` in live mode |
| Sample-mode summary tables | `data/demo/summaries/` |

Generated data and summaries remain excluded from Git. Unknown offline percentages are blank in CSV exports rather than being represented as zero.

#### Fetch integration and reproducibility

Results reads the complete saved selection, including records beyond Fetch's visible preview. Matching Fetch metadata provides its original filters and save time; older or imported CSVs remain usable without invented selection details. Snapshot checks prevent summary downloads or local saves from silently using a replacement dataset while an older Results page is open.

I contributed automated analysis, chart, interface, export, and integration tests, along with the Mac setup instructions and isolated sample-data mode. Sample mode generates clearly labeled invented records under `data/demo/`, supports both pages without a live API key, and leaves real project data unchanged.

## Data Source and Access

The live data source is the [URLhaus Community API](https://urlhaus.abuse.ch/api/). Its recent export covers URLs added within the past 30 days, so available date filters will reflect the downloaded coverage. Live access requires the free abuse.ch Auth-Key configured in `.env` as described above; `.env` is local and must not be committed. The application uses a five-minute snapshot cache.

URLhaus focuses on malware distribution URLs; the threat field may offer limited variety, so malware tags provide additional comparison categories. The application processes metadata and displays URLs as defanged text without fetching their contents.

## License

Project code uses the [BSD 3-Clause License](LICENSE). URLhaus data remains subject to its provider's terms and attribution requirements.

## Country database and map setup

### Map boundary setup (Author #2)

The Matplotlib country map reads Natural Earth's public-domain 1:110m country
boundaries from `data/cache/countries.geojson`. From the project directory, run:

```bash
mkdir -p data/cache
curl --fail --location https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson -o data/cache/countries.geojson
```

This boundary dataset is excluded from Git along with the other downloaded data.
It is a simplified world map; small territories may not appear, so records with
unmapped codes are reported separately. Chart counts come from the filtered
URLhaus records, not from the boundary file. The map is a static Matplotlib figure
displayed on Results; the page controls determine its comparison and highlight.

### Hosting-country lookup (Author #1)

After completing setup step 1, follow these steps. Run the commands from the project directory:

1. Open the [DB-IP IP to Country Lite download page](https://db-ip.com/db/download/ip-to-country-lite) and choose the free **MMDB** download.
2. Decompress the downloaded `.mmdb.gz` file.
3. Rename the resulting file to `dbip-country-lite.mmdb` and place it in `data/cache/` under the project root.

For example, for the December 2026 release saved in Downloads (macOS/Linux):

```bash
mkdir -p data/cache
gzip -dc ~/Downloads/dbip-country-lite-2026-12.mmdb.gz > data/cache/dbip-country-lite.mmdb
```

Use the actual downloaded filename for other releases. Download the **MMDB** file, not the CSV. The final path must be `data/cache/dbip-country-lite.mmdb`, without the `.gz` extension.

On Windows, extract the `.gz` archive with an archive utility, then rename and move the extracted `.mmdb` file as described above.

Verify the decompressed database:

```bash
.venv/bin/python -c "import maxminddb; db = maxminddb.open_database('data/cache/dbip-country-lite.mmdb'); print(db.metadata().database_type); db.close()"
```

On Windows, use `.\.venv\Scripts\python.exe` in place of `.venv/bin/python` for this verification command.

The output should identify `DBIP-Country-Lite`. Fresh download, decompression, database verification, and live Fetch with an empty country cache were tested on macOS on December 5, 2026 using the December release. Windows extraction remains untested. If Flask is already running, stop and restart it. Otherwise, return to **Live URLhaus data**, step 4, to start it. Map boundaries and country lookup data are separate downloads, and both are excluded from Git.

Each Search submission adds `country` to `data/filtered_urls.csv`. It contains a two-letter country code such as `US`, or `Unknown` when a country cannot be determined within the lookup time limit. Country estimates describe the resolved infrastructure. Successful lookups are cached for 24 hours in `data/cache/country_cache.sqlite3`. Replace the MMDB with a newer release to refresh the geolocation data.

[IP Geolocation by DB-IP](https://db-ip.com). Include this attribution on Results pages that use the country data.

## Fetch selection and Results filters

Fetch defines the dataset using URL search, dates, threat, and tag. Results narrows
that saved dataset by country and status, and controls its chart type and grouping.
To change the underlying search, return to Fetch and save a new selection.

New Fetch searches save `data/filtered_urls.metadata.json` alongside the CSV,
recording the requested filters, save time, and record count. Results displays
these settings only when the metadata matches the CSV checksum. Imported or older
CSVs still work, but their original Fetch settings are shown as unavailable.
Copy both files when sharing a dataset if you want to preserve the selection details.
The metadata and downloaded data remain excluded from Git.

Results supports PNG downloads, individual summary CSV downloads, and an explicit
**Save summaries locally** action. Local saving writes all five summaries under
`data/summaries/` on the Flask computer, replacing earlier files. Viewing Results
does not write summaries. Downloads and saves use the current country/status filters.
Online-duration estimates are unavailable in the current single-snapshot pipeline;
repeated timestamped observations would be required.

## Using Results

1. Check the saved dataset and original Fetch selections, when available.
2. Choose country/status filters, chart type, and time-series grouping, then click
   **Apply filters**. **Reset** restores the entire saved dataset.
3. Read the statistics and expand the on-page explanations if needed. Use
   **Save Plot (PNG)** beside the chart title to download the displayed figure.
4. Expand **Export summaries** for individual CSV downloads. Expand its optional local-save section to write all five summary CSVs on the
   Flask computer. Demo mode uses `data/demo/summaries/`; live mode uses `data/summaries/`.

## Future improvements

- Retain repeated status observations to estimate observed online durations.
- Add more geographic detail for small territories absent from the simplified map.
- Offer rate-normalized comparisons when appropriate reference data is available.
- Support multiple named saved datasets instead of replacing one active selection.

## Comparing countries on the map

Country selection filters the statistics, time series, and summary CSVs. The map
keeps all countries visible and outlines the chosen country in orange, so a small
country count does not become the darkest color just because it was selected.
The map applies the status filter across all countries, while its color scale
uses logarithmic normalization and stays fixed to the full saved dataset.
Equal color steps represent multiplicative count changes (1, 10, 100, and so on).
Positive counts are blue; zero-count countries are neutral gray. The scale starts
at 1 and ends at the largest mapped-country count, with a minimum upper bound of
10 for very small or empty datasets. Counts and percentages themselves are unchanged.
Selecting Unknown does not create a location; unmapped records remain separate.
If a chosen country has no matching records, the comparison map remains visible
while summary-file actions are unavailable. Save Plot downloads that displayed
comparison map; summary CSVs still describe the selected country and status.

Hosting-country names use pycountry's ISO lookup, independent of map boundaries.
The dropdown lists only locations with records in the saved dataset and shows
their counts before Results status filtering, with the most common first. Unknown
locations appear last; unrecognized two-letter codes remain labeled as unknown
codes. Names do not imply that the simplified map contains a drawable boundary.
