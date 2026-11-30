from collections import Counter
import base64
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from hashlib import sha256

from flask import Flask, abort, jsonify, render_template, request, send_file
from backend.country_lookup import add_countries, country_lookup_warning
from backend.data_pipeline import run_pipeline, get_cleaned_data
from backend.data_storage import DATA_DIR, DEMO_MODE, load_filtered_data
from backend.filters import filter_by_date, filter_by_tag, filter_by_threat
from data_visualization.analysis import prepare_records, summarize_status
from data_visualization.charts import create_timeseries_chart, create_country_map, country_display_names
from data_visualization.exports import SUMMARY_DIR, build_summaries, save_summary_csvs

app = Flask(
    __name__,
    template_folder= 'frontend/templates',
    static_folder='frontend/static'
)

MAX_DATE_DAYS = 30
PREVIEW_PAGE_SIZE = 20


@app.template_filter("threat_label")
def threat_label(value):
    return {
        "c2": "Command and Control",
        "malware_download": "Malware Download",
        "all": "All threats",
    }.get(value, value)
app.config["SUMMARY_OUTPUT_DIR"] = SUMMARY_DIR


@app.context_processor
def data_mode_context():
    return {"demo_mode": DEMO_MODE}


def validate_date_range(start_date, end_date):
    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        if start.isoformat() != start_date or end.isoformat() != end_date:
            raise ValueError
    except ValueError:
        raise ValueError("Enter a valid start date and end date.") from None
    if end < start:
        raise ValueError("End date must be on or after the start date.")
    today = datetime.now(timezone.utc).date()
    if end > today:
        raise ValueError("Choose dates through today (UTC).")
    if start < today - timedelta(days=MAX_DATE_DAYS - 1):
        raise ValueError(f"Choose dates within the latest {MAX_DATE_DAYS} calendar days (UTC).")


def ranked_tags(df):
    counts = Counter()
    for value in df["tags"].dropna():
        record_tags = {tag.strip().lower() for tag in str(value).split(",")}
        counts.update(record_tags - {"", "all"})
    return sorted(counts, key=lambda tag: (-counts[tag], tag))


def snapshot_time(df):
    downloaded_at = df.attrs.get("downloaded_at")
    if downloaded_at is None:
        return None
    return datetime.fromtimestamp(downloaded_at, tz=timezone.utc)


@app.get("/fetch/tags")
def fetch_tags():
    start = request.args.get("start_date", "")
    end = request.args.get("end_date", "")
    try:
        validate_date_range(start, end)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400

    try:
        df = get_cleaned_data()
        downloaded_at = snapshot_time(df)
        return jsonify(
            tags=ranked_tags(filter_by_date(df, start, end)),
            downloaded_at=downloaded_at.isoformat() if downloaded_at else None,
        )
    except Exception:
        app.logger.exception("Failed to load URLhaus tags")
        return jsonify(error="Could not load URLhaus tags. Try again."), 503


@app.route('/', methods=['GET', 'POST'])
@app.route('/fetch', methods=['GET', 'POST'])
def fetch_page():
    records = []
    total_records = None
    error = None
    downloaded_at = None
    page = 1
    page_count = 1
    first_record = 0
    last_record = 0
    country_count = 0
    unknown_count = 0
    snapshot_id = None
    preview_requested = request.method == "GET" and request.args.get("saved") == "1"

    today = datetime.now(timezone.utc).date()
    earliest_date = (today - timedelta(days=MAX_DATE_DAYS - 1)).isoformat()
    start_date = earliest_date
    end_date = today.isoformat()
    filters = request.form if request.method == "POST" else request.args
    start_date = filters.get("start_date", start_date)
    end_date = filters.get("end_date", end_date)
    selected_threat = filters.get("threat", "all")
    selected_tag = filters.get("tag", "all").strip().lower() or "all"
    query = filters.get("q", "").strip()

    threats = []
    tags = []

    try:
        validate_date_range(start_date, end_date)
        end_date_min = start_date
    except ValueError as exc:
        error = str(exc)
        end_date_min = earliest_date

    try:
        filtered_df = None
        if preview_requested:
            filtered_df = load_filtered_data()
            metadata = filtered_df.attrs.get("fetch_metadata")
            if metadata:
                selection = metadata["selection"]
                start_date = selection.get("start_date", start_date)
                end_date = selection.get("end_date", end_date)
                selected_threat = selection.get("threat", "all")
                selected_tag = selection.get("tag", "all")
                query = selection.get("query", "")
        elif error is None:
            df = get_cleaned_data()
            downloaded_at = snapshot_time(df)
            threats = sorted(df["threat"].dropna().unique().tolist())

            if error is None:
                date_records = filter_by_date(df, start_date, end_date)
                tags = ranked_tags(date_records)
                if query:
                    matches = date_records["url"].str.contains(query, case=False, regex=False, na=False)
                    matches |= date_records["defanged_url"].str.contains(query, case=False, regex=False, na=False)
                    date_records = date_records[matches]
                date_records = date_records.sort_values("dateadded", ascending=False, kind="stable")
                if request.method == "POST":
                    filtered_df = run_pipeline(
                        threat=selected_threat,
                        tag=selected_tag,
                        cleaned_data=date_records,
                        fetch_selection={
                            "query": query, "start_date": start_date, "end_date": end_date,
                            "threat": selected_threat, "tag": selected_tag,
                        },
                    )
                else:
                    filtered_df = filter_by_tag(
                        filter_by_threat(date_records, selected_threat), selected_tag
                    )

        if filtered_df is not None:
            if preview_requested or request.method == "POST":
                snapshot_id = filtered_df.attrs.get("snapshot_id") or sha256(
                    filtered_df.to_csv(index=False).encode("utf-8")
                ).hexdigest()
                countries = filtered_df["country"].fillna("Unknown").astype(str).str.strip()
                country_count = int(countries.str.fullmatch(r"[A-Z]{2}").sum())
                unknown_count = len(countries) - country_count
            total_records = len(filtered_df)
            page_count = max(1, (total_records + PREVIEW_PAGE_SIZE - 1) // PREVIEW_PAGE_SIZE)
            page = min(page_count, max(1, request.args.get("page", 1, type=int)))
            offset = (page - 1) * PREVIEW_PAGE_SIZE
            last_record = min(offset + PREVIEW_PAGE_SIZE, total_records)
            first_record = offset + 1 if total_records else 0
            preview_df = filtered_df.iloc[offset:last_record].copy()
            if request.method == "GET" and not preview_requested:
                preview_df = add_countries(preview_df, DATA_DIR / "cache")
            if "country" not in preview_df:
                preview_df["country"] = "Unknown"
            preview_df["country"] = preview_df["country"].fillna("Unknown").replace("", "Unknown")
            if snapshot_id is None:
                country_count = int(preview_df["country"].astype(str).str.fullmatch(r"[A-Z]{2}").sum())
                unknown_count = len(preview_df) - country_count
            for column in ("dateadded", "last_online"):
                preview_df[column] = (
                    preview_df[column].dt.strftime("%Y-%m-%d %H:%M:%S").fillna("—")
                )
            for column in ("hostname", "tags"):
                preview_df[column] = preview_df[column].fillna("")
            records = preview_df.to_dict(orient="records")

    except FileNotFoundError:
        error = "Fetch data before opening the preview."
    except Exception as exc:
        app.logger.exception("Failed to fetch URLhaus records")
        error = error or str(exc)

    return render_template(
        "fetch.html",
        records=records,
        country_names=country_display_names(),
        page=page,
        page_count=page_count,
        first_record=first_record,
        last_record=last_record,
        preview_only=preview_requested,
        saved=preview_requested or request.method == "POST",
        query=query,
        total_records=total_records,
        country_count=country_count,
        unknown_count=unknown_count,
        snapshot_id=snapshot_id,
        error=error,
        country_warning=None if DEMO_MODE else country_lookup_warning(DATA_DIR / "cache"),
        downloaded_at=downloaded_at,
        threats=threats,
        tags=tags,
        start_date=start_date,
        end_date=end_date,
        selected_threat=selected_threat,
        max_date_days=MAX_DATE_DAYS,
        today=today.isoformat(),
        earliest_date=earliest_date,
        end_date_min=end_date_min,
        selected_tag=selected_tag
    )


@app.get("/fetch/download")
def download_fetch_csv():
    try:
        records = load_filtered_data()
    except FileNotFoundError:
        abort(404, description="Search and save records before downloading.")
    if request.args.get("snapshot") != records.attrs["snapshot_id"]:
        abort(409, description="The saved dataset changed. Run Search again before downloading.")
    return send_file(
        BytesIO(records.to_csv(index=False).encode("utf-8")),
        mimetype="text/csv", as_attachment=True,
        download_name="filtered_urls.csv", max_age=0,
    )


def filter_results_records(records, country, status):
    """Apply identical Results filters to the page and summary downloads."""
    if country != "all":
        records = records[records["country"] == country].copy()
    if status != "all":
        records = records[records["url_status"] == status].copy()
    return records


def results_filter_values():
    """Results narrows the saved Fetch selection by country and status only."""
    return {
        "country": request.args.get("country", "all").strip() or "all",
        "status": request.args.get("status", "all").strip() or "all",
    }


@app.get("/results/download/<summary_name>")
def download_summary(summary_name):
    names = ["by_country", "by_threat", "by_tag", "daily_additions", "status_summary"]
    if summary_name not in names:
        abort(404)
    try:
        records = load_filtered_data()
    except FileNotFoundError:
        abort(404, description="Fetch and save records before downloading summaries.")
    except (ValueError, OSError):
        abort(400, description="The saved CSV could not be read. Fetch and save a new selection.")
    if request.args.get("snapshot") and request.args["snapshot"] != records.attrs.get("snapshot_id"):
        abort(409, description="The Fetch dataset changed. Refresh Results before downloading summaries.")
    if records.empty:
        abort(400, description="The saved selection is empty.")
    try:
        records = filter_results_records(prepare_records(records), **results_filter_values())
    except ValueError:
        abort(400, description="The saved CSV is missing required analysis columns.")
    if records.empty:
        abort(400, description="No records match the selected filters.")
    summary = build_summaries(records)[summary_name]
    content = BytesIO(summary.to_csv(index=False).encode("utf-8"))
    return send_file(
        content, mimetype="text/csv", as_attachment=True,
        download_name=f"urlhaus-{summary_name}.csv", max_age=0,
    )


@app.route("/results", methods=["GET", "POST"])
def results_page():
    summary = None
    chart_image = None
    saved_files = []
    save_error = None
    data_error = None
    fetch_metadata = None
    snapshot_id = None
    selected_view = request.args.get("view", "timeseries")
    if selected_view not in ["timeseries", "map"]:
        selected_view = "timeseries"
    selected_group = request.args.get("group_by", "total")
    if selected_group not in ["total", "threat", "tag"]:
        selected_group = "total"
    countries = []
    country_labels = {}
    country_counts = {}
    dataset_period = None
    map_record_count = 0
    saved_count = 0
    filters = results_filter_values()
    selected_country = filters["country"]
    selected_status = filters["status"]
    try:
        records = load_filtered_data()
        fetch_metadata = records.attrs.get("fetch_metadata")
        snapshot_id = records.attrs.get("snapshot_id")
        if not records.empty:
            records = prepare_records(records)
            saved_count = len(records)
            countries = sorted(records["country"].unique().tolist())
            names = country_display_names()
            country_counts = records["country"].value_counts().to_dict()
            country_labels = {
                code: ("Unknown hosting country" if code == "Unknown"
                       else f"{names[code]} ({code})" if code in names else f"Unknown country code ({code})")
                for code in countries
            }
            countries.sort(key=lambda code: (
                code == "Unknown", -country_counts[code], country_labels[code].casefold()
            ))
            valid_dates = records["dateadded"].dropna()
            if not valid_dates.empty:
                dataset_period = f"{valid_dates.min():%b %d, %Y} – {valid_dates.max():%b %d, %Y}"
            reference_records = records
            map_records = filter_results_records(records, country="all", status=selected_status)
            map_record_count = len(map_records)
            records = filter_results_records(records, **filters)
            summary = summarize_status(records)
            if not records.empty or selected_view == "map":
                if selected_view == "map":
                    figure = create_country_map(
                        map_records, selected_country=selected_country,
                        reference_records=reference_records,
                        status_label=selected_status,
                    )
                elif selected_group == "total":
                    figure = create_timeseries_chart(records)
                else:
                    figure = create_timeseries_chart(records, selected_group)
                image = BytesIO()
                figure.savefig(image, format="png", dpi=120, bbox_inches="tight")
                chart_image = base64.b64encode(image.getvalue()).decode("ascii")
                figure.clear()
                if request.method == "POST" and not records.empty:
                    if request.args.get("snapshot") and request.args["snapshot"] != snapshot_id:
                        save_error = "The Fetch dataset changed. Review these refreshed results before saving summaries."
                    else:
                        try:
                            paths = save_summary_csvs(records, app.config["SUMMARY_OUTPUT_DIR"])
                            saved_files = [path.name for path in paths.values()]
                        except OSError:
                            app.logger.exception("Failed to save Results summaries")
                            save_error = "Could not save all summary files. Check that data/summaries/ is writable and try again."
    except FileNotFoundError:
        records = None
    except (ValueError, OSError):
        app.logger.exception("Could not read saved Results data")
        records = None
        data_error = "The saved dataset could not be analyzed. Return to Fetch and save a new selection."
    return render_template(
        "results.html", records=records, summary=summary,
        countries=countries, selected_country=selected_country, saved_count=saved_count,
        selected_status=selected_status,
        selected_view=selected_view, chart_image=chart_image,
        selected_group=selected_group,
        saved_files=saved_files, save_error=save_error,
        fetch_metadata=fetch_metadata, data_error=data_error,
        snapshot_id=snapshot_id,
        country_labels=country_labels, dataset_period=dataset_period,
        map_record_count=map_record_count,
        country_counts=country_counts,
    )


if __name__ == "__main__":
    app.run(debug=True)

