"""Rebuild the K-12 cleaned CSVs from the SY 2021-22 EDFacts + SDF FY22 sources.

Fixes versus the original notebook
----------------------------------
* ``NCESLEAID`` is zero-padded to 7 digits.  Several states (CA, AL, ...) ship
  6-digit IDs in the EDFacts CSVs, so they never joined to the 7-digit SDF LEAID.
* ``state_fips`` is zero-padded to 2 digits (FIPS 1-9 otherwise become ``"1"``).
* Districts are no longer discarded when a state does not publish an
  ``AgeGrade == "All Grades"`` row.  Grade-level rows are aggregated to a
  district-level rate, weighted by the valid-test ``Denominator``.  An official
  ``All Grades`` row is preferred when it exists.
* ``is_suppressed`` is computed *after* proficiency cleaning, so ``PS`` / ``NA``
  / blank values are actually marked as suppressed.
* The output universe is ``finance ∩ (math ∪ ela)``, so Illinois (whose math
  file is missing) can still appear with ELA data.  Utah has no LEA-level rows
  in either 2022 file and remains absent unless sourced separately.

Run:
    python etl.py
    python etl.py --output-dir C:/path/to/output

The four CSVs are written to the output directory (the repo root by default):
    clean_districts.csv
    clean_district_finances.csv
    clean_math_assessments.csv
    clean_ela_assessments.csv
"""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

try:
    import openpyxl  # noqa: F401  (required by pandas.read_excel)
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "openpyxl is required to read sdf22_2a.xlsx. "
        "Install it with: pip install openpyxl"
    ) from exc


FIPS_TO_ABBR = {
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

ASSESSMENT_COLUMNS = [
    "State",
    "SchoolYear",
    "NCESLEAID",
    "AgeGrade",
    "Subgroup",
    "ProficientOrAbove_percent",
    "Denominator",
]


def clean_proficiency(value) -> float:
    """Turn EDFacts proficiency strings into a numeric percent.

    Handles ``PS`` / ``NA`` / blanks, ranges such as ``40-49``, and the
    ``GE`` / ``GT`` / ``LE`` / ``LT`` bound strings used by EDFacts.
    """
    if pd.isna(value):
        return np.nan
    text = str(value).strip().replace("%", "")
    if text in {"PS", ".", "NA", ""}:
        return np.nan
    if "-" in text:
        try:
            low, high = text.split("-", 1)
            return (float(low) + float(high)) / 2.0
        except ValueError:
            return np.nan
    if text.startswith(("GE", ">=")):
        try:
            return float(text.replace("GE", "").replace(">=", ""))
        except ValueError:
            return np.nan
    if text.startswith(("GT", ">")):
        try:
            return float(text.replace("GT", "").replace(">", ""))
        except ValueError:
            return np.nan
    if text.startswith(("LE", "<=")):
        try:
            return float(text.replace("LE", "").replace("<=", ""))
        except ValueError:
            return np.nan
    if text.startswith(("LT", "<")):
        try:
            return float(text.replace("LT", "").replace("<", ""))
        except ValueError:
            return np.nan
    try:
        return float(text)
    except ValueError:
        return np.nan


def _assessment_source(base_dir: Path, subject: str) -> tuple[Path, str | None]:
    csv_path = base_dir / f"EDFacts_2022_District_{subject}.csv"
    zip_path = base_dir / f"EDFacts_2022_District_{subject}.zip"
    if csv_path.exists():
        return csv_path, None
    if zip_path.exists():
        return zip_path, "zip"
    raise FileNotFoundError(
        f"Could not find EDFacts_2022_District_{subject}.csv or .zip in {base_dir}"
    )


def read_assessment(base_dir: Path, subject: str) -> pd.DataFrame:
    """Read one EDFacts subject file and return clean all-student rows."""
    path, compression = _assessment_source(base_dir, subject)
    print(f"Reading {path.name} ...")
    df = pd.read_csv(
        path,
        compression=compression,
        dtype={"NCESLEAID": str},
        usecols=ASSESSMENT_COLUMNS,
        low_memory=False,
    )

    df["State"] = df["State"].astype(str).str.strip()
    df["NCESLEAID"] = df["NCESLEAID"].astype(str).str.strip().str.zfill(7)
    df["AgeGrade"] = df["AgeGrade"].astype(str).str.strip()
    df["Subgroup"] = df["Subgroup"].astype(str).str.strip()

    # We only need the all-students aggregate; dropping other subgroups early
    # makes the string cleaning an order of magnitude faster.
    df = df[df["Subgroup"] == "All Students in LEA"].copy()

    df["proficiency_rate"] = df["ProficientOrAbove_percent"].apply(clean_proficiency)
    df["is_suppressed"] = df["proficiency_rate"].isna()
    df["Denominator"] = pd.to_numeric(
        df["Denominator"].astype(str).str.replace(",", "", regex=False),
        errors="coerce",
    )

    print(f"  {subject}: {len(df):,} all-student rows")
    return df


def district_level(df: pd.DataFrame) -> pd.DataFrame:
    """Collapse grade rows into one row per district.

    Strategy:
    1. Use the state's official ``All Grades`` row when it is present and valid.
    2. Otherwise, use a valid-test-count-weighted average across grade rows.
    """
    df = df.copy()

    all_grades = df[df["AgeGrade"] == "All Grades"].copy()
    ag = (
        all_grades.groupby("NCESLEAID", as_index=False)
        .agg(
            proficiency_rate=("proficiency_rate", "mean"),
            is_suppressed=("proficiency_rate", lambda s: bool(s.isna().all())),
        )
        .set_index("NCESLEAID")
    )

    grades = df[
        df["AgeGrade"].str.startswith("Grade")
        & df["proficiency_rate"].notna()
        & (df["Denominator"] > 0)
    ].copy()

    if len(grades):
        grades["weighted"] = grades["proficiency_rate"] * grades["Denominator"]
        gr = (
            grades.groupby("NCESLEAID", as_index=False)
            .agg(
                weighted=("weighted", "sum"),
                denominator=("Denominator", "sum"),
            )
        )
        gr["proficiency_rate"] = gr["weighted"] / gr["denominator"]
        gr["is_suppressed"] = False
        gr = gr[["NCESLEAID", "proficiency_rate", "is_suppressed"]].set_index("NCESLEAID")
    else:
        gr = pd.DataFrame(columns=["proficiency_rate", "is_suppressed"]).set_index(
            pd.Index([], name="NCESLEAID")
        )

    # All Grades wins when it has a real number; grade aggregation fills gaps.
    out = ag.combine_first(gr)
    out["is_suppressed"] = out["proficiency_rate"].isna()
    out = out.reset_index()
    out["proficiency_rate"] = pd.to_numeric(
        out["proficiency_rate"], errors="coerce"
    ).round(2)
    return out[["NCESLEAID", "proficiency_rate", "is_suppressed"]]


def read_finance(base_dir: Path) -> pd.DataFrame:
    """Read the SDF FY22 Excel workbook, from .xlsx or directly inside the .zip."""
    xlsx_path = base_dir / "sdf22_2a.xlsx"
    zip_path = base_dir / "sdf22_2a.zip"

    columns = ["LEAID", "NAME", "V33", "TCURINST", "TOTALEXP", "YEAR", "FIPST"]
    if xlsx_path.exists():
        print(f"Reading {xlsx_path.name} ...")
        finance = pd.read_excel(xlsx_path, usecols=columns, dtype={"LEAID": str})
    elif zip_path.exists():
        print(f"Reading {zip_path.name} ...")
        with zipfile.ZipFile(zip_path) as archive:
            with archive.open(archive.namelist()[0]) as handle:
                finance = pd.read_excel(handle, usecols=columns, dtype={"LEAID": str})
    else:
        raise FileNotFoundError(f"Could not find sdf22_2a.xlsx or .zip in {base_dir}")

    finance["LEAID"] = finance["LEAID"].astype(str).str.strip().str.zfill(7)
    finance["NAME"] = finance["NAME"].astype(str).str.strip()
    finance["FIPST"] = finance["FIPST"].astype(str).str.zfill(2)
    finance["YEAR"] = finance["YEAR"].astype(str).str.strip().str[-2:]

    for column in ("V33", "TCURINST", "TOTALEXP"):
        finance[column] = pd.to_numeric(finance[column], errors="coerce")
        finance.loc[finance[column] < 0, column] = np.nan

    # The SDF extract is one row per LEA, but guard against duplicates.
    finance = finance.drop_duplicates(subset=["LEAID"], keep="first").reset_index(drop=True)
    print(f"  Finance: {len(finance):,} districts")
    return finance


def run_etl(
    base_dir: Path | str | None = None,
    output_dir: Path | str | None = None,
    verbose: bool = True,
) -> dict[str, pd.DataFrame]:
    """Run the full ETL and write the four cleaned CSVs."""
    if base_dir is None:
        base_dir = Path(__file__).resolve().parent
    else:
        base_dir = Path(base_dir).resolve()

    if output_dir is None:
        output_dir = base_dir
    else:
        output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    if verbose:
        print(f"Base directory:   {base_dir}")
        print(f"Output directory: {output_dir}\n")

    math = read_assessment(base_dir, "math")
    ela = read_assessment(base_dir, "ela")
    finance = read_finance(base_dir)

    math_district = district_level(math)
    ela_district = district_level(ela)

    finance_ids = set(finance["LEAID"])
    math_ids = set(math_district["NCESLEAID"])
    ela_ids = set(ela_district["NCESLEAID"])

    # Finance + at least one subject.  Union (not intersection) lets Illinois
    # appear with ELA-only because its 2022 math file is absent.  Utah has no
    # LEA-level rows in either 2022 file, so it cannot be recovered here.
    overlap = finance_ids & (math_ids | ela_ids)

    districts = (
        finance[finance["LEAID"].isin(overlap)][["LEAID", "NAME", "FIPST"]]
        .drop_duplicates(subset=["LEAID"])
        .rename(columns={"LEAID": "leaid", "NAME": "district_name", "FIPST": "state_fips"})
        .sort_values(["state_fips", "leaid"])
        .reset_index(drop=True)
    )

    finances = (
        finance[finance["LEAID"].isin(overlap)]
        [["LEAID", "YEAR", "V33", "TCURINST", "TOTALEXP"]]
        .rename(
            columns={
                "LEAID": "leaid",
                "YEAR": "fiscal_year",
                "V33": "fall_membership",
                "TCURINST": "instructional_expenditure",
                "TOTALEXP": "total_expenditure",
            }
        )
        .sort_values("leaid")
        .reset_index(drop=True)
    )

    math_export = math_district[math_district["NCESLEAID"].isin(overlap)].copy()
    math_export["school_year"] = "2021-2022"
    math_export["subject"] = "Mathematics"
    math_export = math_export.rename(columns={"NCESLEAID": "leaid"})
    math_export = math_export[
        ["leaid", "school_year", "subject", "proficiency_rate", "is_suppressed"]
    ].sort_values("leaid").reset_index(drop=True)

    ela_export = ela_district[ela_district["NCESLEAID"].isin(overlap)].copy()
    ela_export["school_year"] = "2021-2022"
    ela_export["subject"] = "English Language Arts"
    ela_export = ela_export.rename(columns={"NCESLEAID": "leaid"})
    ela_export = ela_export[
        ["leaid", "school_year", "subject", "proficiency_rate", "is_suppressed"]
    ].sort_values("leaid").reset_index(drop=True)

    # Basic integrity checks before writing anything.
    assert districts["leaid"].str.len().eq(7).all(), "Non-7-digit LEAIDs in districts"
    assert districts["state_fips"].str.len().eq(2).all(), "Non-2-digit FIPS in districts"
    assert not math_export.duplicated(subset=["leaid"]).any(), "Duplicate math LEA rows"
    assert not ela_export.duplicated(subset=["leaid"]).any(), "Duplicate ELA LEA rows"
    assert finances["leaid"].is_unique, "Duplicate finance LEA rows"

    districts.to_csv(output_dir / "clean_districts.csv", index=False)
    finances.to_csv(output_dir / "clean_district_finances.csv", index=False)
    math_export.to_csv(output_dir / "clean_math_assessments.csv", index=False)
    ela_export.to_csv(output_dir / "clean_ela_assessments.csv", index=False)

    state_counts = districts.groupby("state_fips").size().sort_index()
    missing_fips = sorted(set(FIPS_TO_ABBR) - set(state_counts.index))

    if verbose:
        print("\n" + "=" * 62)
        print("ETL COMPLETE")
        print("=" * 62)
        print(f"Finance districts : {len(finance_ids):,}")
        print(f"Math districts    : {len(math_ids):,}")
        print(f"ELA districts     : {len(ela_ids):,}")
        print(f"Output districts  : {len(districts):,}")
        print(f"Output states     : {state_counts.size} of {len(FIPS_TO_ABBR)}")
        print(f"Math assessment rows: {len(math_export):,}")
        print(f"ELA assessment rows : {len(ela_export):,}")
        print(
            f"Suppressed/null math: {int(math_export['is_suppressed'].sum()):,} | "
            f"ELA: {int(ela_export['is_suppressed'].sum()):,}"
        )
        print("\nDistricts per state:")
        for fips, count in state_counts.items():
            print(f"  {FIPS_TO_ABBR.get(fips, fips):>2s}  {count:>5,}")
        if missing_fips:
            print("\nStates with no output rows:")
            print("  " + ", ".join(FIPS_TO_ABBR[f] for f in missing_fips))
        else:
            print("\nAll 50 states + DC have output rows.")
        print(f"\nWrote CSVs to: {output_dir}")

    return {
        "districts": districts,
        "finances": finances,
        "math": math_export,
        "ela": ela_export,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rebuild cleaned K-12 CSVs")
    parser.add_argument(
        "--base-dir",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Directory containing the EDFacts and SDF source files",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory for the four cleaned CSVs (default: base dir)",
    )
    parsed = parser.parse_args()
    run_etl(base_dir=parsed.base_dir, output_dir=parsed.output_dir)
