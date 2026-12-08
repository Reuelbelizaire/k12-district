"""FastAPI backend for the K-12 3D Spatial Education Observatory.

The API reads from the live Supabase Postgres database (``k12_education``
schema) through :func:`db.run_query` and serves the Three.js front end in
``static/index.html``.

Two design points matter for this file:

1. **Strict JSON.**  Postgres ``NUMERIC`` columns can arrive as ``Decimal``
   objects, and left-joins / missing proficiency rates produce ``NaN``.  Both
   are rejected by strict JSON serialisers (``allow_nan=False``), which is what
   caused ``ValueError: Out of range float values are not JSON compliant``.
   Every value is sanitised here: ``NaN`` / ``+/-Inf`` -> ``None`` and
   ``Decimal`` -> ``float``.

2. **Fast filter changes.**  One wide, district-level dataset is loaded from
   Postgres and cached in memory with a TTL.  All filter combinations (state,
   minimum enrollment, suppressed toggle) are then resolved in-process.  Fully
   built responses are cached as pre-serialised JSON bytes, so repeated filter
   changes return in roughly a millisecond.
"""

from __future__ import annotations

import json
import logging
import math
import os
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from db import run_query

logger = logging.getLogger("observatory")
if not logger.handlers:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

# ---------------------------------------------------------------------------
# Paths & configuration
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
SUBJECTS_SQL_PATH = BASE_DIR / "queries_subjects.sql"

#: How long a district-level snapshot from Postgres stays warm.
BASE_TTL_SECONDS = float(os.getenv("OBSERVATORY_CACHE_TTL_SECONDS", "300"))
#: How long a fully built JSON response stays warm.
RESPONSE_TTL_SECONDS = float(os.getenv("OBSERVATORY_RESPONSE_TTL_SECONDS", "120"))
RESPONSE_CACHE_ENTRIES = int(os.getenv("OBSERVATORY_CACHE_ENTRIES", "64"))
RESPONSE_CACHE_BYTES = int(os.getenv("OBSERVATORY_CACHE_BYTES", str(96 * 1024 * 1024)))

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------

FIPS_TO_STATE = {
    "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA",
    "08": "CO", "09": "CT", "10": "DE", "11": "DC", "12": "FL",
    "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN",
    "19": "IA", "20": "KS", "21": "KY", "22": "LA", "23": "ME",
    "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS",
    "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH",
    "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND",
    "39": "OH", "40": "OK", "41": "OR", "42": "PA", "44": "RI",
    "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT",
    "50": "VT", "51": "VA", "53": "WA", "54": "WV", "55": "WI",
    "56": "WY",
}
STATE_TO_FIPS = {v: k for k, v in FIPS_TO_STATE.items()}

NUMERIC_COLUMNS = (
    "fall_membership",
    "instructional_expenditure",
    "total_expenditure",
    "proficiency_rate",
)

DISTRICT_OUTPUT_COLUMNS = (
    "leaid",
    "district_name",
    "state",
    "state_fips",
    "fall_membership",
    "instructional_expenditure",
    "total_expenditure",
    "per_pupil_instructional",
    "classroom_share_pct",
    "avg_proficiency",
    "math_proficiency",
    "ela_proficiency",
    "spending_quartile",
    "roi_score",
    "roi_rank",
)

# ---------------------------------------------------------------------------
# SQL
# ---------------------------------------------------------------------------

# One row per (district, assessment).  Aggregating 15k rows in pandas lets the
# API serve every filter combination from a single cached snapshot.  Rows with
# NULL proficiency are intentionally kept: they are required to distinguish
# "district has no usable scores" from "district does not exist".
BASE_DISTRICT_SQL = """
SELECT
    d.leaid,
    d.district_name,
    LPAD(TRIM(d.state_fips), 2, '0') AS state_fips,
    f.fall_membership,
    f.instructional_expenditure,
    f.total_expenditure,
    a.assessment_id,
    a.subject,
    a.proficiency_rate,
    a.is_suppressed
FROM k12_education.districts d
JOIN k12_education.district_finances f
    ON d.leaid = f.leaid
JOIN k12_education.district_assessments a
    ON d.leaid = a.leaid
WHERE f.fall_membership > 0
  AND f.total_expenditure > 0
  AND f.instructional_expenditure IS NOT NULL
"""

# ---------------------------------------------------------------------------
# JSON / value sanitisation
# ---------------------------------------------------------------------------


def _json_default(value: Any) -> Any:
    """Last-resort encoder for values that slip past :func:`sanitize_value`."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (datetime, pd.Timestamp)):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def sanitize_value(value: Any) -> Any:
    """Convert a scalar into a strict-JSON-safe Python value.

    ``NaN``, ``+/-Inf``, ``pd.NA`` and ``pd.NaT`` become ``None``;
    ``Decimal`` becomes ``float``; numpy scalars become native Python scalars.
    """
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, Decimal):
        value = float(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        number = float(value)
        return number if math.isfinite(number) else None
    if isinstance(value, (datetime, pd.Timestamp)):
        return value.isoformat()
    if isinstance(value, Mapping):
        return {str(key): sanitize_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, np.ndarray)):
        return [sanitize_value(item) for item in value]
    return value


def sanitize_records(records: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Sanitise an iterable of record mappings."""
    return [
        {str(key): sanitize_value(value) for key, value in record.items()}
        for record in records
    ]


def df_to_clean_records(df: pd.DataFrame | None) -> list[dict[str, Any]]:
    """Return strict-JSON-safe records for a DataFrame.

    .. note::
       ``df.where(pd.notnull(df), None)`` is *not* sufficient: on a float64
       column pandas coerces ``None`` straight back to ``NaN``.  We therefore
       round-trip through :func:`sanitize_value`, which converts to a real
       Python ``None``.
    """
    if df is None or df.empty:
        return []
    return sanitize_records(df.to_dict(orient="records"))


def dataframe_records(df: pd.DataFrame | None) -> list[dict[str, Any]]:
    """Fast, strict-JSON-safe record export for large frames.

    Float columns are cleaned with a vectorised ``np.isfinite`` mask (much
    faster than a Python loop over ~70k values), then converted to ``object``
    dtype so ``None`` survives.  Object / string columns are mapped through
    :func:`sanitize_value` to catch stray ``Decimal`` or ``pd.NA`` values.
    """
    if df is None or df.empty:
        return []

    frame = df.copy(deep=False)
    for column in frame.columns:
        series = frame[column]
        if pd.api.types.is_float_dtype(series.dtype):
            values = series.to_numpy(dtype="float64", na_value=np.nan)
            frame[column] = np.where(np.isfinite(values), values, None).astype(object)
        elif series.dtype == object:
            frame[column] = [sanitize_value(value) for value in series.tolist()]
        elif isinstance(series.dtype, pd.StringDtype):
            frame[column] = series.astype(object).where(series.notna(), None)
        elif pd.api.types.is_extension_array_dtype(series.dtype):
            frame[column] = series.astype(object).where(series.notna(), None)

    # ``DataFrame.to_dict('records')`` is surprisingly slow in pandas 3
    # (~60-90 ms for 4k rows).  Zipping pre-cleaned object columns builds the
    # same record dicts ~5x faster.
    columns = list(frame.columns)
    arrays = [frame[column].to_numpy(dtype=object) for column in columns]
    return [dict(zip(columns, values)) for values in zip(*arrays)]


def _encode_payload(payload: Mapping[str, Any]) -> bytes:
    """Serialise with strict JSON so no NaN/Inf can ever reach the client."""
    return json.dumps(
        payload,
        ensure_ascii=False,
        allow_nan=False,
        default=_json_default,
        separators=(",", ":"),
    ).encode("utf-8")


def _finite_round(value: Any, digits: int = 2) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return round(number, digits)


def _mean_rounded(series: pd.Series, digits: int = 2) -> float | None:
    if series.empty:
        return None
    return _finite_round(series.mean(skipna=True), digits)


# ---------------------------------------------------------------------------
# TTL caches
# ---------------------------------------------------------------------------


class _TTLCache:
    """Small thread-safe TTL + LRU cache used for API responses."""

    def __init__(self, ttl_seconds: float, max_entries: int, max_bytes: int | None = None):
        self._ttl = ttl_seconds
        self._max_entries = max_entries
        self._max_bytes = max_bytes
        self._entries: OrderedDict[Any, tuple[float, Any]] = OrderedDict()
        self._bytes = 0
        self._lock = threading.Lock()

    def get(self, key: Any) -> tuple[float, Any] | None:
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            created, value = entry
            if time.monotonic() - created > self._ttl:
                del self._entries[key]
                self._bytes -= len(value) if isinstance(value, bytes) else 0
                return None
            self._entries.move_to_end(key)
            return created, value

    def set(self, key: Any, value: Any) -> None:
        with self._lock:
            existing = self._entries.pop(key, None)
            if existing is not None and isinstance(existing[1], bytes):
                self._bytes -= len(existing[1])
            self._entries[key] = (time.monotonic(), value)
            if isinstance(value, bytes):
                self._bytes += len(value)
            while self._entries and (
                len(self._entries) > self._max_entries
                or (self._max_bytes is not None and self._bytes > self._max_bytes)
            ):
                _, (_, evicted) = self._entries.popitem(last=False)
                if isinstance(evicted, bytes):
                    self._bytes -= len(evicted)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._bytes = 0


@dataclass(frozen=True)
class BaseDataset:
    """Cached district-level views of ``k12_education``."""

    strict: pd.DataFrame
    inclusive: pd.DataFrame
    loaded_at: float
    source_rows: int
    districts: int


_base_dataset: BaseDataset | None = None
_base_lock = threading.Lock()
_response_cache = _TTLCache(
    RESPONSE_TTL_SECONDS, RESPONSE_CACHE_ENTRIES, RESPONSE_CACHE_BYTES
)
_subject_cache = _TTLCache(RESPONSE_TTL_SECONDS, 16, 32 * 1024 * 1024)


# ---------------------------------------------------------------------------
# Data loading & aggregation
# ---------------------------------------------------------------------------


def _empty_view() -> pd.DataFrame:
    """An empty DataFrame with the same schema as a real view."""
    empty = pd.DataFrame(
        {
            "leaid": pd.Series(dtype="string"),
            "district_name": pd.Series(dtype="string"),
            "state_fips": pd.Series(dtype="string"),
            "fall_membership": pd.Series(dtype="float64"),
            "instructional_expenditure": pd.Series(dtype="float64"),
            "total_expenditure": pd.Series(dtype="float64"),
            "avg_proficiency": pd.Series(dtype="float64"),
            "math_proficiency": pd.Series(dtype="float64"),
            "ela_proficiency": pd.Series(dtype="float64"),
        }
    )
    empty["state"] = pd.Series(dtype="string")
    empty["per_pupil_instructional"] = pd.Series(dtype="float64")
    empty["classroom_share_pct"] = pd.Series(dtype="float64")
    return empty


def _make_view(aggregated: pd.DataFrame, *, exclude_suppressed: bool) -> pd.DataFrame:
    """Build a district view from the grouped assessment data.

    ``exclude_suppressed=True`` uses only non-suppressed assessments and drops
    districts that have no usable proficiency score at all.  ``False`` keeps
    every district; districts whose scores are all withheld keep a ``NULL``
    (``None`` in JSON) proficiency.
    """
    suffix = "unsup" if exclude_suppressed else "all"
    view = pd.DataFrame(
        {
            "leaid": aggregated["leaid"],
            "district_name": aggregated["district_name"],
            "state_fips": aggregated["state_fips"],
            "fall_membership": aggregated["fall_membership"],
            "instructional_expenditure": aggregated["instructional_expenditure"],
            "total_expenditure": aggregated["total_expenditure"],
            "avg_proficiency": aggregated[f"avg_proficiency_{suffix}"],
            "math_proficiency": aggregated[f"math_proficiency_{suffix}"],
            "ela_proficiency": aggregated[f"ela_proficiency_{suffix}"],
        }
    )

    if exclude_suppressed:
        usable = aggregated["usable_count"].to_numpy(dtype="int64", copy=False)
        view = view.loc[usable > 0]

    view = view.reset_index(drop=True)

    view["state"] = view["state_fips"].map(FIPS_TO_STATE)
    view["state"] = view["state"].fillna(view["state_fips"]).astype("string")
    view["state_fips"] = view["state_fips"].astype("string")
    view["leaid"] = view["leaid"].astype("string")
    view["district_name"] = view["district_name"].astype("string")

    membership = view["fall_membership"].to_numpy(dtype="float64")
    instructional = view["instructional_expenditure"].to_numpy(dtype="float64")
    total = view["total_expenditure"].to_numpy(dtype="float64")

    with np.errstate(divide="ignore", invalid="ignore"):
        per_pupil = np.where(membership > 0, instructional / membership, np.nan)
        share = np.where(total > 0, (instructional / total) * 100.0, np.nan)

    view["per_pupil_instructional"] = np.round(per_pupil, 2)
    view["classroom_share_pct"] = np.round(share, 2)
    return view


def _load_base_views() -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Query Postgres once and build the strict/inclusive district views."""
    raw = run_query(BASE_DISTRICT_SQL)
    if raw is None or raw.empty:
        return _empty_view(), _empty_view(), 0

    source_rows = int(len(raw))
    raw = raw.copy()
    raw["leaid"] = raw["leaid"].astype("string").str.strip()
    raw["district_name"] = raw["district_name"].astype("string").str.strip()
    raw["state_fips"] = (
        raw["state_fips"].astype("string").str.strip().str.zfill(2)
    )
    for column in NUMERIC_COLUMNS:
        raw[column] = pd.to_numeric(raw[column], errors="coerce")
    raw["is_suppressed"] = raw["is_suppressed"].fillna(False).astype(bool)

    # Accept both the documented short codes ('MATH' / 'ELA') and the labels
    # actually stored in the live database ('Mathematics' / 'English Language
    # Arts'), plus common variants.
    subject = (
        raw["subject"].astype("string").str.strip().str.upper().fillna("")
    )
    is_math = subject.str.startswith("MATH").fillna(False).astype(bool)
    is_ela = (
        subject.str.startswith(("ELA", "ENGLISH", "READING"))
        .fillna(False)
        .astype(bool)
    )

    rate = raw["proficiency_rate"]
    suppressed = raw["is_suppressed"]

    raw["_rate_all"] = rate
    raw["_rate_unsup"] = rate.mask(suppressed)
    raw["_math_all"] = rate.where(is_math)
    raw["_math_unsup"] = rate.where(is_math & ~suppressed)
    raw["_ela_all"] = rate.where(is_ela)
    raw["_ela_unsup"] = rate.where(is_ela & ~suppressed)
    raw["_usable_count"] = (rate.notna() & ~suppressed).astype("int64")
    raw["_assessment_count"] = 1

    aggregated = raw.groupby("leaid", as_index=False, sort=False).agg(
        district_name=("district_name", "first"),
        state_fips=("state_fips", "first"),
        fall_membership=("fall_membership", "first"),
        instructional_expenditure=("instructional_expenditure", "first"),
        total_expenditure=("total_expenditure", "first"),
        assessment_count=("_assessment_count", "sum"),
        usable_count=("_usable_count", "sum"),
        avg_proficiency_all=("_rate_all", "mean"),
        avg_proficiency_unsup=("_rate_unsup", "mean"),
        math_proficiency_all=("_math_all", "mean"),
        math_proficiency_unsup=("_math_unsup", "mean"),
        ela_proficiency_all=("_ela_all", "mean"),
        ela_proficiency_unsup=("_ela_unsup", "mean"),
    )

    strict = _make_view(aggregated, exclude_suppressed=True)
    inclusive = _make_view(aggregated, exclude_suppressed=False)
    return strict, inclusive, source_rows


def get_base_dataset() -> BaseDataset:
    """Return the cached base dataset, refreshing it after the TTL.

    A lock guarantees only one thread refreshes the data.  If a refresh fails
    while an older snapshot exists, the stale snapshot is served (and the
    failure is logged) rather than returning a 500 to every client.
    """
    global _base_dataset

    cached = _base_dataset
    if cached is not None and (time.monotonic() - cached.loaded_at) < BASE_TTL_SECONDS:
        return cached

    with _base_lock:
        cached = _base_dataset
        if cached is not None and (time.monotonic() - cached.loaded_at) < BASE_TTL_SECONDS:
            return cached

        started = time.perf_counter()
        try:
            strict, inclusive, source_rows = _load_base_views()
        except Exception:
            if cached is not None:
                logger.exception(
                    "Base dataset refresh failed; serving snapshot from %.1fs ago",
                    time.monotonic() - cached.loaded_at,
                )
                return cached
            raise

        dataset = BaseDataset(
            strict=strict,
            inclusive=inclusive,
            loaded_at=time.monotonic(),
            source_rows=source_rows,
            districts=int(len(strict)),
        )
        _base_dataset = dataset
        # A new snapshot invalidates every previously built payload.
        _response_cache.clear()
        logger.info(
            "Base dataset refreshed in %.1f ms (%d assessment rows -> %d districts)",
            (time.perf_counter() - started) * 1000.0,
            source_rows,
            len(strict),
        )
        return dataset


# ---------------------------------------------------------------------------
# Payload construction
# ---------------------------------------------------------------------------


def _filter_view(
    view: pd.DataFrame, state: str, min_enrollment: int
) -> pd.DataFrame:
    if view.empty:
        return view.copy()

    mask = np.ones(len(view), dtype=bool)
    if state != "ALL":
        mask &= (view["state"] == state).fillna(False).to_numpy(dtype=bool)
    if min_enrollment > 0:
        mask &= (
            view["fall_membership"].to_numpy(dtype="float64") >= min_enrollment
        )
    return view.loc[mask].copy()


def _decorate_view(view: pd.DataFrame) -> pd.DataFrame:
    """Add spending quartile (NTILE 4) and ROI rank to a filtered view."""
    count = len(view)
    if count == 0:
        view["spending_quartile"] = pd.Series(dtype="int64")
        view["roi_score"] = pd.Series(dtype="float64")
        view["roi_rank"] = pd.Series(dtype="Int64")
        return view

    spending = view["per_pupil_instructional"].to_numpy(
        dtype="float64", na_value=np.nan
    )

    # NTILE(4) semantics: bucket = floor((row_number - 1) * 4 / n) + 1.
    # Ties are broken by current row order, matching SQL's arbitrary tie order.
    row_numbers = pd.Series(spending).rank(method="first").to_numpy()
    with np.errstate(invalid="ignore"):
        quartiles = np.floor((row_numbers - 1) * 4.0 / count) + 1.0
    # Nullable Int64 keeps a rare missing spend value from raising on cast.
    view["spending_quartile"] = pd.array(quartiles, dtype="Int64")

    # ROI = combined proficiency points per $1,000 of per-pupil instruction.
    # DENSE_RANK() = 1 marks the highest-ROI district in the active view.
    proficiency = view["avg_proficiency"].to_numpy(
        dtype="float64", na_value=np.nan
    )
    with np.errstate(divide="ignore", invalid="ignore"):
        roi = np.where(spending > 0, (proficiency / spending) * 1000.0, np.nan)
    view["roi_score"] = np.round(roi, 3)
    view["roi_rank"] = (
        pd.Series(view["roi_score"])
        .rank(method="dense", ascending=False)
        .astype("Int64")
    )
    return view


def _build_state_aggregates(active: pd.DataFrame) -> list[dict[str, Any]]:
    if active.empty:
        return []
    state_agg = (
        active.groupby("state", as_index=False)
        .agg(
            district_count=("leaid", "count"),
            total_students=("fall_membership", "sum"),
            avg_spending=("per_pupil_instructional", "mean"),
            avg_classroom_share=("classroom_share_pct", "mean"),
            avg_proficiency=("avg_proficiency", "mean"),
        )
        .round(2)
    )
    return df_to_clean_records(state_agg)


def _build_top_roi(active: pd.DataFrame) -> dict[str, Any] | None:
    if active.empty or not active["roi_rank"].notna().any():
        return None
    leaders = active[active["roi_rank"].eq(1).fillna(False)]
    if leaders.empty:
        return None
    best = leaders.sort_values("roi_score", ascending=False).iloc[0]
    return {
        "leaid": str(best["leaid"]),
        "district_name": str(best["district_name"]),
        "state": str(best["state"]),
        "roi_score": _finite_round(best["roi_score"], 3),
        "avg_proficiency": _finite_round(best["avg_proficiency"], 2),
        "per_pupil_instructional": _finite_round(
            best["per_pupil_instructional"], 2
        ),
        "ties": int(len(leaders)),
    }


def build_observatory_payload(
    state: str,
    min_enrollment: int,
    exclude_suppressed: bool,
) -> dict[str, Any]:
    """Build the complete ``/api/observatory`` response dictionary."""
    dataset = get_base_dataset()
    view = dataset.strict if exclude_suppressed else dataset.inclusive
    active = _decorate_view(_filter_view(view, state, min_enrollment))

    kpis = {
        "active_districts": int(len(active)),
        "total_students": (
            int(round(float(active["fall_membership"].sum())))
            if not active.empty
            else 0
        ),
        "avg_spending_per_pupil": _mean_rounded(
            active["per_pupil_instructional"], 2
        ),
        "avg_classroom_share": _mean_rounded(active["classroom_share_pct"], 2),
        "avg_proficiency": _mean_rounded(active["avg_proficiency"], 2),
        "avg_roi_score": _mean_rounded(active["roi_score"], 3),
    }

    districts = dataframe_records(
        active.loc[:, list(DISTRICT_OUTPUT_COLUMNS)]
        if not active.empty
        else active
    )
    states = _build_state_aggregates(active)
    top_roi = _build_top_roi(active)

    return {
        "kpis": kpis,
        "states": states,
        "districts": districts,
        "top_roi": top_roi,
        "filters": {
            "state": state,
            "min_enrollment": int(min_enrollment),
            "exclude_suppressed": bool(exclude_suppressed),
        },
        "meta": {
            "source": "k12_education",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "district_count": int(len(active)),
            "state_count": len(states),
            "cache_ttl_seconds": BASE_TTL_SECONDS,
            "roi_formula": "avg_proficiency / per_pupil_instructional * 1000",
        },
    }


def _observatory_response(
    body: bytes, *, cache_status: str, elapsed_ms: float, cache_age: float = 0.0
) -> Response:
    return Response(
        content=body,
        media_type="application/json",
        headers={
            "X-Observatory-Cache": cache_status,
            "X-Response-Time-Ms": f"{elapsed_ms:.2f}",
            "X-Cache-Age-Seconds": f"{cache_age:.1f}",
            "Cache-Control": "no-store",
        },
    )


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="K-12 3D Spatial Education Observatory API",
    version="2.0.0",
    description=(
        "District finance, proficiency and ROI metrics for the Three.js "
        "observatory. All values are strict-JSON safe."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def serve_frontend():
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"status": "K-12 Observatory API online", "docs": "/docs"}


@app.get("/api/observatory")
def get_observatory_data(
    state: str = Query("ALL", description="2-letter state abbreviation or ALL"),
    min_enrollment: int = Query(500, ge=0, le=1_000_000),
    exclude_suppressed: bool = Query(
        True, description="Drop districts with no usable proficiency score"
    ),
):
    """Return KPI cards, state aggregates and district nodes for the 3D map."""
    normalized_state = state.strip().upper() if isinstance(state, str) else "ALL"
    if normalized_state != "ALL" and normalized_state not in STATE_TO_FIPS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unknown state '{state}'. Use a 2-letter abbreviation "
                "(e.g. TX) or ALL."
            ),
        )

    key = (normalized_state, int(min_enrollment), bool(exclude_suppressed))
    started = time.perf_counter()
    cached = _response_cache.get(key)
    if cached is not None:
        created, body = cached
        return _observatory_response(
            body,
            cache_status="HIT",
            elapsed_ms=(time.perf_counter() - started) * 1000.0,
            cache_age=time.monotonic() - created,
        )

    try:
        payload = build_observatory_payload(
            state=normalized_state,
            min_enrollment=int(min_enrollment),
            exclude_suppressed=bool(exclude_suppressed),
        )
        body = _encode_payload(payload)
    except Exception as exc:  # pragma: no cover - defensive API boundary
        logger.exception("Failed to build /api/observatory response")
        return JSONResponse(
            status_code=500,
            content={
                "error": f"{type(exc).__name__}: {exc}",
                "filters": {
                    "state": normalized_state,
                    "min_enrollment": int(min_enrollment),
                    "exclude_suppressed": bool(exclude_suppressed),
                },
            },
        )

    elapsed_ms = (time.perf_counter() - started) * 1000.0
    _response_cache.set(key, body)
    logger.info(
        "Observatory payload built in %.1f ms (%d districts, %d states, %.0f KB)",
        elapsed_ms,
        payload["meta"]["district_count"],
        payload["meta"]["state_count"],
        len(body) / 1024.0,
    )
    return _observatory_response(
        body, cache_status="MISS", elapsed_ms=elapsed_ms
    )


@app.get("/api/subjects")
def get_subject_splits(
    limit: int = Query(100, ge=10, le=500),
    state: str | None = Query(
        None,
        max_length=2,
        description="Optional 2-digit state FIPS that scopes the table to the focused state.",
    ),
):
    """Run the last statement in ``queries_subjects.sql`` for the drawer.

    When ``state`` is supplied the rows are narrowed to that state so the drawer
    matches the map's focus state instead of listing every state at once.
    """
    cache_key = (limit, (state or "").strip())
    cached = _subject_cache.get(cache_key)
    if cached is not None:
        _, body = cached
        return Response(
            content=body,
            media_type="application/json",
            headers={
                "X-Observatory-Cache": "HIT",
                "Cache-Control": "no-store",
            },
        )

    if not SUBJECTS_SQL_PATH.exists():
        body = _encode_payload({"rows": [], "meta": {"error": "SQL file missing"}})
        _subject_cache.set(cache_key, body)
        return Response(content=body, media_type="application/json")

    try:
        raw_sql = SUBJECTS_SQL_PATH.read_text(encoding="utf-8")
        statements = [statement.strip() for statement in raw_sql.split(";") if statement.strip()]
        if not statements:
            return {"rows": []}

        df = run_query(statements[-1])
        if df is not None and not df.empty and cache_key[1]:
            fips = cache_key[1].zfill(2)
            df = df[df["state_fips"].astype(str).str.zfill(2) == fips]
        rows = df_to_clean_records(df.head(limit)) if df is not None and not df.empty else []
        body = _encode_payload(
            {
                "rows": rows,
                "meta": {
                    "limit": int(limit),
                    "state": cache_key[1] or None,
                    "returned": len(rows),
                    "source": "queries_subjects.sql",
                },
            }
        )
    except Exception as exc:  # pragma: no cover - defensive API boundary
        logger.exception("Failed to build /api/subjects response")
        return JSONResponse(
            status_code=500,
            content={"error": f"{type(exc).__name__}: {exc}"},
        )

    _subject_cache.set(cache_key, body)
    return Response(
        content=body,
        media_type="application/json",
        headers={
            "X-Observatory-Cache": "MISS",
            "Cache-Control": "no-store",
        },
    )


@app.get("/api/health")
def health():
    """Lightweight liveness/readiness probe for the API and database."""
    try:
        dataset = get_base_dataset()
    except Exception as exc:  # pragma: no cover - defensive API boundary
        logger.exception("Health check failed")
        return JSONResponse(
            status_code=503,
            content={"status": "error", "detail": f"{type(exc).__name__}: {exc}"},
        )

    age = max(0.0, time.monotonic() - dataset.loaded_at)
    return {
        "status": "ok",
        "database": "connected",
        "source_rows": dataset.source_rows,
        "districts": dataset.districts,
        "cache_age_seconds": round(age, 2),
        "cache_ttl_seconds": BASE_TTL_SECONDS,
    }


if __name__ == "__main__":
    # Convenience entry point: ``python server.py`` (uvicorn is also fine).
    import uvicorn

    uvicorn.run(
        "server:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
        reload=True,
    )
