"""
Data Processing, Validation, Cleaning, Analytics, and Rule-Based AI Insights Engine
"""

from datetime import datetime
import numpy as np
import pandas as pd


REQUIRED_COLUMNS = [
    "Patient_ID",
    "Patient_Name",
    "Age",
    "Gender",
    "Doctor",
    "Department",
    "Admission_Date",
    "Discharge_Date",
    "Diagnosis",
    "Billing_Amount",
    "Bed_Number",
]

AGE_BINS = [0, 18, 30, 45, 60, 200]
AGE_LABELS = ["0-18", "19-30", "31-45", "46-60", "60+"]


def _safe_float(value, default: float = 0.0, decimals: int = 2) -> float:
    """Convert numeric values safely to finite Python floats for JSON serialization."""
    try:
        num = float(value)
        if np.isnan(num) or np.isinf(num):
            return default
        return round(num, decimals)
    except (TypeError, ValueError):
        return default


def _safe_int(value, default: int = 0) -> int:
    """Convert numeric values safely to Python ints."""
    try:
        num = float(value)
        if np.isnan(num) or np.isinf(num):
            return default
        return int(num)
    except (TypeError, ValueError):
        return default


def assign_age_group(age_series: pd.Series) -> pd.Series:
    """Map numeric ages into standard demographic buckets."""
    numeric_age = pd.to_numeric(age_series, errors="coerce").fillna(0).clip(lower=0, upper=150)
    return pd.cut(
        numeric_age,
        bins=[-1, 18, 30, 45, 60, 200],
        labels=AGE_LABELS,
    ).astype(str)


def validate_and_inspect_dataframe(df: pd.DataFrame) -> dict:
    """
    Validate an uploaded dataset for required schema, missing values,
    duplicate records, date formats, and numeric integrity.
    """
    if df is None or df.empty:
        return {
            "valid": False,
            "errors": ["The uploaded dataset is empty (0 rows). Please upload a file containing hospital records."],
            "warnings": [],
            "stats": {
                "rows": 0,
                "columns": 0,
                "missing_values": 0,
                "duplicate_records": 0,
                "missing_by_column": {},
            },
            "preview": [],
            "columns": [],
        }

    # Normalize column names by stripping whitespace
    df_norm = df.copy()
    df_norm.columns = [str(c).strip() for c in df_norm.columns]

    errors = []
    warnings = []

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df_norm.columns]
    if missing_cols:
        errors.append(
            f"Missing required column(s): {', '.join(missing_cols)}. "
            f"Expected columns: {', '.join(REQUIRED_COLUMNS)}."
        )

    missing_by_col = {
        str(col): int(df_norm[col].isna().sum() + (df_norm[col].astype(str).str.strip() == "").sum())
        for col in df_norm.columns
    }
    total_missing = int(df_norm.isna().sum().sum())
    # Also count blank strings in object columns
    for col in df_norm.select_dtypes(include=["object"]).columns:
        blank_cnt = int((df_norm[col].dropna().astype(str).str.strip() == "").sum())
        total_missing += blank_cnt

    duplicate_count = int(df_norm.duplicated().sum())

    if total_missing > 0:
        warnings.append(f"Detected {total_missing} missing/blank cell(s) across the dataset.")
    if duplicate_count > 0:
        warnings.append(f"Detected {duplicate_count} duplicate record(s) in the dataset.")

    # Date validation
    for date_col in ["Admission_Date", "Discharge_Date"]:
        if date_col in df_norm.columns:
            parsed = pd.to_datetime(df_norm[date_col], errors="coerce")
            invalid_dates = int(parsed.isna().sum())
            if invalid_dates > 0:
                warnings.append(
                    f"Column '{date_col}' has {invalid_dates} invalid or missing date value(s)."
                )

    if "Admission_Date" in df_norm.columns and "Discharge_Date" in df_norm.columns:
        adm = pd.to_datetime(df_norm["Admission_Date"], errors="coerce")
        disc = pd.to_datetime(df_norm["Discharge_Date"], errors="coerce")
        bad_order = int(((adm.notna()) & (disc.notna()) & (disc < adm)).sum())
        if bad_order > 0:
            warnings.append(
                f"Found {bad_order} record(s) where Discharge_Date is earlier than Admission_Date."
            )

    # Numeric validation
    if "Age" in df_norm.columns:
        ages = pd.to_numeric(df_norm["Age"], errors="coerce")
        bad_ages = int((ages.isna() | (ages < 0) | (ages > 120)).sum())
        if bad_ages > 0:
            warnings.append(f"Column 'Age' has {bad_ages} missing or out-of-range value(s).")

    if "Billing_Amount" in df_norm.columns:
        bills = pd.to_numeric(df_norm["Billing_Amount"], errors="coerce")
        bad_bills = int((bills.isna() | (bills < 0)).sum())
        if bad_bills > 0:
            warnings.append(f"Column 'Billing_Amount' has {bad_bills} missing or negative value(s).")

    preview_df = df_norm.head(50).fillna("").astype(str)

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "rows": int(len(df_norm)),
            "columns": int(len(df_norm.columns)),
            "missing_values": total_missing,
            "duplicate_records": duplicate_count,
            "missing_by_column": missing_by_col,
        },
        "preview": preview_df.to_dict(orient="records"),
        "columns": list(df_norm.columns),
    }


def clean_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """
    Clean a validated hospital DataFrame:
    - Strip whitespace and convert empty strings to NaN
    - Remove duplicate rows
    - Impute missing Age/Billing with medians, missing categoricals with sensible defaults
    - Parse and repair Admission_Date / Discharge_Date ordering
    """
    if df is None or df.empty:
        raise ValueError("Cannot clean an empty dataset.")

    cleaned = df.copy()
    cleaned.columns = [str(c).strip() for c in cleaned.columns]

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in cleaned.columns]
    if missing_cols:
        raise ValueError(f"Missing required column(s): {', '.join(missing_cols)}")

    initial_rows = len(cleaned)

    # Trim strings & normalize blank strings to NaN across object and required text columns
    text_cols = set(cleaned.select_dtypes(include=["object", "string"]).columns) | {
        "Patient_ID", "Patient_Name", "Gender", "Doctor", "Department", "Diagnosis", "Bed_Number"
    }
    for col in text_cols:
        if col in cleaned.columns:
            cleaned[col] = cleaned[col].astype(object)
            cleaned[col] = cleaned[col].where(cleaned[col].notna(), np.nan)
            non_null = cleaned[col].notna()
            if non_null.any():
                cleaned.loc[non_null, col] = cleaned.loc[non_null, col].astype(str).str.strip()
            cleaned.loc[cleaned[col].isin(["", "nan", "None", "null", "NaN"]), col] = np.nan

    # Remove exact duplicates
    before_dedup = len(cleaned)
    cleaned = cleaned.drop_duplicates().reset_index(drop=True)
    duplicates_removed = before_dedup - len(cleaned)

    # Parse dates
    cleaned["Admission_Date"] = pd.to_datetime(cleaned["Admission_Date"], errors="coerce")
    cleaned["Discharge_Date"] = pd.to_datetime(cleaned["Discharge_Date"], errors="coerce")

    # Drop rows without valid Admission_Date or Patient_ID
    before_critical = len(cleaned)
    cleaned = cleaned.dropna(subset=["Admission_Date", "Patient_ID"]).reset_index(drop=True)
    dropped_invalid_critical = before_critical - len(cleaned)

    if cleaned.empty:
        raise ValueError("No valid records remain after removing rows with invalid Admission_Date or Patient_ID.")

    # Compute median length of stay from valid pairs
    valid_los = (cleaned["Discharge_Date"] - cleaned["Admission_Date"]).dt.days
    valid_los = valid_los[(valid_los.notna()) & (valid_los >= 0)]
    median_los = int(round(valid_los.median())) if not valid_los.empty else 3
    median_los = max(1, median_los)

    # Fill missing Discharge_Date and fix Discharge_Date < Admission_Date
    missing_disc_mask = cleaned["Discharge_Date"].isna()
    cleaned.loc[missing_disc_mask, "Discharge_Date"] = (
        cleaned.loc[missing_disc_mask, "Admission_Date"] + pd.to_timedelta(median_los, unit="D")
    )
    bad_order_mask = cleaned["Discharge_Date"] < cleaned["Admission_Date"]
    cleaned.loc[bad_order_mask, "Discharge_Date"] = (
        cleaned.loc[bad_order_mask, "Admission_Date"] + pd.to_timedelta(median_los, unit="D")
    )

    # Numeric columns: Age & Billing_Amount
    cleaned["Age"] = pd.to_numeric(cleaned["Age"], errors="coerce").replace([np.inf, -np.inf], np.nan)
    median_age = int(round(cleaned["Age"].median())) if cleaned["Age"].notna().any() else 35
    cleaned["Age"] = cleaned["Age"].fillna(median_age).clip(lower=0, upper=115).round().astype(int)

    cleaned["Billing_Amount"] = pd.to_numeric(cleaned["Billing_Amount"], errors="coerce").replace([np.inf, -np.inf], np.nan)
    median_bill = float(cleaned["Billing_Amount"].median()) if cleaned["Billing_Amount"].notna().any() else 15000.0
    cleaned["Billing_Amount"] = cleaned["Billing_Amount"].fillna(median_bill).clip(lower=0.0).round(2)

    # Categorical columns
    cleaned["Patient_Name"] = cleaned["Patient_Name"].fillna("Unknown Patient")
    cleaned["Gender"] = cleaned["Gender"].fillna("Other").str.title()
    cleaned["Department"] = cleaned["Department"].fillna("General Medicine")
    cleaned["Doctor"] = cleaned["Doctor"].fillna("Dr. General Duty")
    cleaned["Diagnosis"] = cleaned["Diagnosis"].fillna("General Checkup")
    cleaned["Bed_Number"] = cleaned["Bed_Number"].fillna("B-999")

    cleaned["Length_of_Stay"] = (
        cleaned["Discharge_Date"] - cleaned["Admission_Date"]
    ).dt.days.clip(lower=0)

    report = {
        "initial_rows": int(initial_rows),
        "final_rows": int(len(cleaned)),
        "duplicates_removed": int(duplicates_removed),
        "dropped_invalid_rows": int(dropped_invalid_critical),
        "missing_fixed": True,
    }
    return cleaned, report


def get_filter_options(df: pd.DataFrame) -> dict:
    """Return available filter values derived from the full active dataset."""
    if df is None or df.empty:
        return {
            "genders": [],
            "departments": [],
            "doctors": [],
            "diseases": [],
            "age_groups": AGE_LABELS,
            "min_date": "",
            "max_date": "",
        }

    return {
        "genders": sorted(df["Gender"].dropna().astype(str).unique().tolist()),
        "departments": sorted(df["Department"].dropna().astype(str).unique().tolist()),
        "doctors": sorted(df["Doctor"].dropna().astype(str).unique().tolist()),
        "diseases": sorted(df["Diagnosis"].dropna().astype(str).unique().tolist()),
        "age_groups": AGE_LABELS,
        "months": [
            p.strftime("%b %Y")
            for p in sorted(df["Admission_Date"].dt.to_period("M").unique())
        ],
        "min_date": df["Admission_Date"].min().strftime("%Y-%m-%d"),
        "max_date": df["Admission_Date"].max().strftime("%Y-%m-%d"),
    }


def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Apply interactive dashboard filters to the dataset."""
    if df is None or df.empty or not filters:
        return df.copy() if df is not None else pd.DataFrame()

    filtered = df.copy()
    filtered["Age_Group"] = assign_age_group(filtered["Age"])

    start_date = (filters.get("start_date") or "").strip()
    end_date = (filters.get("end_date") or "").strip()
    gender = (filters.get("gender") or "").strip()
    department = (filters.get("department") or "").strip()
    doctor = (filters.get("doctor") or "").strip()
    disease = (filters.get("disease") or "").strip()
    age_group = (filters.get("age_group") or "").strip()
    month = (filters.get("month") or "").strip()

    if start_date:
        try:
            sd = pd.to_datetime(start_date)
            filtered = filtered[filtered["Admission_Date"] >= sd]
        except Exception:
            pass

    if end_date:
        try:
            ed = pd.to_datetime(end_date)
            filtered = filtered[filtered["Admission_Date"] <= ed]
        except Exception:
            pass

    if gender and gender.lower() != "all":
        filtered = filtered[filtered["Gender"] == gender]

    if department and department.lower() != "all":
        filtered = filtered[filtered["Department"] == department]

    if doctor and doctor.lower() != "all":
        filtered = filtered[filtered["Doctor"] == doctor]

    if disease and disease.lower() != "all":
        filtered = filtered[filtered["Diagnosis"] == disease]

    if age_group and age_group.lower() != "all":
        filtered = filtered[filtered["Age_Group"] == age_group]

    if month and month.lower() != "all":
        try:
            target_period = pd.Period(pd.to_datetime(month), freq="M")
            filtered = filtered[filtered["Admission_Date"].dt.to_period("M") == target_period]
        except Exception:
            month_labels = filtered["Admission_Date"].dt.strftime("%b %Y")
            filtered = filtered[month_labels == month]

    return filtered


def _empty_analytics(total_beds: int) -> dict:
    """Return a clean zeroed structure when filtered dataset has 0 matching rows."""
    return {
        "empty": True,
        "kpis": {
            "total_patients": 0,
            "total_doctors": 0,
            "total_departments": 0,
            "total_admissions": 0,
            "total_discharges": 0,
            "active_inpatients": 0,
            "total_revenue": 0.0,
            "avg_billing": 0.0,
            "avg_age": 0.0,
            "avg_los": 0.0,
        },
        "patients": {
            "gender_labels": [],
            "gender_counts": [],
            "age_group_labels": AGE_LABELS,
            "age_group_counts": [0] * len(AGE_LABELS),
            "monthly_labels": [],
            "monthly_unique_patients": [],
            "monthly_admissions": [],
            "age_gender_matrix": [],
            "most_common_age_group": "N/A",
        },
        "departments": {
            "summary": [],
            "labels": [],
            "patient_counts": [],
            "revenues": [],
            "avg_los": [],
            "most_visited": "N/A",
            "least_visited": "N/A",
            "highest_revenue": "N/A",
        },
        "doctors": {
            "summary": [],
            "labels": [],
            "patient_counts": [],
            "revenues": [],
            "avg_los": [],
            "most_visited": "N/A",
            "top_revenue": "N/A",
            "dept_doctor_labels": [],
            "dept_doctor_counts": [],
        },
        "revenue": {
            "monthly_labels": [],
            "monthly_values": [],
            "highest_month": "N/A",
            "highest_month_val": 0.0,
            "lowest_month": "N/A",
            "lowest_month_val": 0.0,
            "dept_labels": [],
            "dept_values": [],
        },
        "admissions": {
            "monthly_labels": [],
            "monthly_admissions": [],
            "monthly_discharges": [],
            "los_labels": ["1-2 Days", "3-5 Days", "6-10 Days", "11+ Days"],
            "los_counts": [0, 0, 0, 0],
            "recent_records": [],
        },
        "diseases": {
            "summary": [],
            "labels": [],
            "patient_counts": [],
            "revenues": [],
            "most_common": "N/A",
            "highest_revenue": "N/A",
            "dept_disease_matrix": [],
        },
        "bed_occupancy": {
            "total_beds": int(total_beds),
            "occupied_beds": 0,
            "available_beds": int(total_beds),
            "occupancy_rate": 0.0,
            "dept_labels": [],
            "dept_occupied": [],
            "active_beds": [],
        },
        "insights": [
            {
                "category": "Filter Notice",
                "icon": "fa-circle-info",
                "color": "warning",
                "title": "No Matching Records",
                "detail": "No hospital records match the currently selected filters. Try widening the date range or resetting filters.",
            }
        ],
    }


def compute_analytics(df: pd.DataFrame, total_beds: int = 120, reference_date=None) -> dict:
    """
    Compute all KPIs, chart datasets, tables, bed occupancy, and AI insights
    from the provided (possibly filtered) DataFrame.
    """
    total_beds = max(1, int(total_beds))
    if df is None or df.empty:
        return _empty_analytics(total_beds)

    work = df.copy()
    work["Admission_Date"] = pd.to_datetime(work["Admission_Date"])
    work["Discharge_Date"] = pd.to_datetime(work["Discharge_Date"])
    if "Length_of_Stay" not in work.columns:
        work["Length_of_Stay"] = (work["Discharge_Date"] - work["Admission_Date"]).dt.days.clip(lower=0)
    work["Age_Group"] = assign_age_group(work["Age"])
    work["Adm_Month"] = work["Admission_Date"].dt.to_period("M")
    work["Disc_Month"] = work["Discharge_Date"].dt.to_period("M")

    # Determine reference snapshot date for Discharged vs Occupied Beds
    # Anchoring to the dataset's latest admission date keeps occupancy metrics consistent
    # with the dataset snapshot and Power BI model regardless of calendar date.
    if reference_date is None:
        ref_ts = work["Admission_Date"].max()
    else:
        ref_ts = pd.Timestamp(reference_date)

    discharged_mask = work["Discharge_Date"] <= ref_ts
    active_mask = (work["Admission_Date"] <= ref_ts) & (work["Discharge_Date"] > ref_ts)

    total_patients = int(work["Patient_ID"].nunique())
    total_doctors = int(work["Doctor"].nunique())
    total_departments = int(work["Department"].nunique())
    total_admissions = int(len(work))
    total_discharges = int(discharged_mask.sum())
    active_inpatients_df = work[active_mask].copy()
    active_inpatients = int(len(active_inpatients_df))
    total_revenue = _safe_float(work["Billing_Amount"].sum(), 0.0, 2)
    avg_billing = _safe_float(work["Billing_Amount"].mean(), 0.0, 2)
    avg_age = _safe_float(work["Age"].mean(), 0.0, 1)
    avg_los = _safe_float(work["Length_of_Stay"].mean(), 0.0, 1)

    # ---------------- PATIENT ANALYTICS ----------------
    gender_counts_series = work.drop_duplicates("Patient_ID")["Gender"].value_counts()
    gender_labels = gender_counts_series.index.tolist()
    gender_counts = [int(v) for v in gender_counts_series.values]

    unique_patients_df = work.drop_duplicates("Patient_ID").copy()
    age_counts_series = (
        unique_patients_df["Age_Group"].value_counts().reindex(AGE_LABELS, fill_value=0)
    )
    age_group_counts = [int(v) for v in age_counts_series.values]
    most_common_age_group = (
        age_counts_series.idxmax() if age_counts_series.sum() > 0 else "N/A"
    )

    # Age x Gender matrix
    age_gender_ct = pd.crosstab(unique_patients_df["Age_Group"], unique_patients_df["Gender"]).reindex(
        AGE_LABELS, fill_value=0
    )
    age_gender_matrix = []
    for ag in AGE_LABELS:
        row_data = {"age_group": ag, "Male": 0, "Female": 0, "Other": 0, "Total": 0}
        if ag in age_gender_ct.index:
            for g_col in age_gender_ct.columns:
                val = int(age_gender_ct.loc[ag, g_col])
                if g_col in row_data:
                    row_data[g_col] = val
                else:
                    row_data["Other"] += val
            row_data["Total"] = row_data["Male"] + row_data["Female"] + row_data["Other"]
        age_gender_matrix.append(row_data)

    monthly_pat_grp = (
        work.groupby("Adm_Month")
        .agg(unique_patients=("Patient_ID", "nunique"), admissions=("Patient_ID", "count"))
        .sort_index()
    )
    monthly_pat_labels = [p.strftime("%b %Y") for p in monthly_pat_grp.index]
    monthly_unique_patients = [int(v) for v in monthly_pat_grp["unique_patients"].values]
    monthly_adm_counts = [int(v) for v in monthly_pat_grp["admissions"].values]

    # ---------------- DEPARTMENT ANALYTICS ----------------
    dept_grp = (
        work.groupby("Department")
        .agg(
            patients=("Patient_ID", "nunique"),
            admissions=("Patient_ID", "count"),
            revenue=("Billing_Amount", "sum"),
            avg_billing=("Billing_Amount", "mean"),
            avg_los=("Length_of_Stay", "mean"),
            doctors=("Doctor", "nunique"),
        )
        .sort_values(by="admissions", ascending=False)
    )
    dept_summary = []
    for dept_name, row in dept_grp.iterrows():
        dept_summary.append({
            "department": dept_name,
            "patients": int(row["patients"]),
            "admissions": int(row["admissions"]),
            "revenue": round(float(row["revenue"]), 2),
            "avg_billing": round(float(row["avg_billing"]), 2),
            "avg_los": round(float(row["avg_los"]), 1),
            "doctors": int(row["doctors"]),
        })

    most_visited_dept = dept_summary[0]["department"] if dept_summary else "N/A"
    least_visited_dept = dept_summary[-1]["department"] if dept_summary else "N/A"
    highest_rev_dept = (
        max(dept_summary, key=lambda x: x["revenue"])["department"] if dept_summary else "N/A"
    )

    # ---------------- DOCTOR ANALYTICS ----------------
    doc_grp = (
        work.groupby("Doctor")
        .agg(
            department=("Department", "first"),
            patients=("Patient_ID", "nunique"),
            admissions=("Patient_ID", "count"),
            revenue=("Billing_Amount", "sum"),
            avg_billing=("Billing_Amount", "mean"),
            avg_los=("Length_of_Stay", "mean"),
        )
        .sort_values(by="admissions", ascending=False)
    )
    spec_lookup = (
        work.dropna(subset=["Specialization"]).groupby("Doctor")["Specialization"].first().to_dict()
        if "Specialization" in work.columns
        else {}
    )
    doc_summary = []
    for doc_name, row in doc_grp.iterrows():
        doc_summary.append({
            "doctor": doc_name,
            "department": row["department"],
            "specialization": spec_lookup.get(doc_name, f"{row['department']} Specialist"),
            "patients": int(row["patients"]),
            "admissions": int(row["admissions"]),
            "revenue": round(float(row["revenue"]), 2),
            "avg_billing": round(float(row["avg_billing"]), 2),
            "avg_los": round(float(row["avg_los"]), 1),
        })

    most_visited_doc = doc_summary[0]["doctor"] if doc_summary else "N/A"
    top_rev_doc = (
        max(doc_summary, key=lambda x: x["revenue"])["doctor"] if doc_summary else "N/A"
    )
    dept_doc_counts_series = (
        work.groupby("Department")["Doctor"].nunique().sort_values(ascending=False)
    )

    # ---------------- REVENUE ANALYTICS ----------------
    monthly_rev_grp = (
        work.groupby("Adm_Month")["Billing_Amount"].sum().sort_index()
    )
    rev_month_labels = [p.strftime("%b %Y") for p in monthly_rev_grp.index]
    rev_month_values = [round(float(v), 2) for v in monthly_rev_grp.values]

    if not monthly_rev_grp.empty:
        hi_period = monthly_rev_grp.idxmax()
        lo_period = monthly_rev_grp.idxmin()
        highest_month = hi_period.strftime("%b %Y")
        highest_month_val = round(float(monthly_rev_grp.loc[hi_period]), 2)
        lowest_month = lo_period.strftime("%b %Y")
        lowest_month_val = round(float(monthly_rev_grp.loc[lo_period]), 2)
    else:
        highest_month = lowest_month = "N/A"
        highest_month_val = lowest_month_val = 0.0

    # ---------------- ADMISSION & DISCHARGE ANALYTICS ----------------
    adm_by_m = work.groupby("Adm_Month").size()
    disc_by_m = work[discharged_mask].groupby("Disc_Month").size()
    all_months = sorted(set(adm_by_m.index).union(set(disc_by_m.index)))
    # Restrict monthly discharge chart up to ref_ts month so future scheduled discharges don't clutter
    ref_period = ref_ts.to_period("M")
    all_months = [m for m in all_months if m <= ref_period]

    adm_disc_labels = [m.strftime("%b %Y") for m in all_months]
    adm_series_vals = [int(adm_by_m.get(m, 0)) for m in all_months]
    disc_series_vals = [int(disc_by_m.get(m, 0)) for m in all_months]

    los_buckets = pd.cut(
        work["Length_of_Stay"],
        bins=[-1, 2, 5, 10, 1000],
        labels=["1-2 Days", "3-5 Days", "6-10 Days", "11+ Days"],
    ).value_counts().reindex(["1-2 Days", "3-5 Days", "6-10 Days", "11+ Days"], fill_value=0)

    recent_df = work.sort_values(by="Admission_Date", ascending=False).head(15)
    recent_records = []
    for _, r in recent_df.iterrows():
        recent_records.append({
            "patient_id": r["Patient_ID"],
            "patient_name": r["Patient_Name"],
            "department": r["Department"],
            "doctor": r["Doctor"],
            "diagnosis": r["Diagnosis"],
            "admission_date": r["Admission_Date"].strftime("%Y-%m-%d"),
            "discharge_date": r["Discharge_Date"].strftime("%Y-%m-%d"),
            "los": int(r["Length_of_Stay"]),
            "billing_amount": round(float(r["Billing_Amount"]), 2),
            "bed_number": r["Bed_Number"],
            "status": "Admitted" if r["Discharge_Date"] > ref_ts else "Discharged",
        })

    # ---------------- DISEASE ANALYTICS ----------------
    dis_grp = (
        work.groupby("Diagnosis")
        .agg(
            patients=("Patient_ID", "nunique"),
            admissions=("Patient_ID", "count"),
            revenue=("Billing_Amount", "sum"),
            avg_billing=("Billing_Amount", "mean"),
            avg_los=("Length_of_Stay", "mean"),
            top_department=("Department", lambda s: s.mode().iloc[0] if not s.empty else "N/A"),
        )
        .sort_values(by="admissions", ascending=False)
    )
    disease_summary = []
    for diag, row in dis_grp.iterrows():
        disease_summary.append({
            "diagnosis": diag,
            "patients": int(row["patients"]),
            "admissions": int(row["admissions"]),
            "revenue": round(float(row["revenue"]), 2),
            "avg_billing": round(float(row["avg_billing"]), 2),
            "avg_los": round(float(row["avg_los"]), 1),
            "top_department": row["top_department"],
        })

    most_common_disease = disease_summary[0]["diagnosis"] if disease_summary else "N/A"
    highest_rev_disease = (
        max(disease_summary, key=lambda x: x["revenue"])["diagnosis"] if disease_summary else "N/A"
    )

    dept_dis_ct = (
        work.groupby(["Department", "Diagnosis"]).size().reset_index(name="count")
        .sort_values(by=["Department", "count"], ascending=[True, False])
    )
    dept_disease_matrix = dept_dis_ct.to_dict(orient="records")

    # ---------------- BED OCCUPANCY ANALYTICS ----------------
    # Unique beds currently occupied on reference date
    occupied_beds_unique = int(active_inpatients_df["Bed_Number"].nunique())
    # If dataset has active beds > total_beds setting, keep realistic cap or scale display
    occupied_beds = min(occupied_beds_unique, total_beds)
    available_beds = max(0, total_beds - occupied_beds)
    occupancy_rate = round((occupied_beds / total_beds) * 100, 1) if total_beds > 0 else 0.0

    bed_dept_grp = (
        active_inpatients_df.groupby("Department")["Bed_Number"]
        .nunique()
        .sort_values(ascending=False)
    )
    active_bed_list = []
    for _, r in active_inpatients_df.sort_values(by="Bed_Number").head(50).iterrows():
        active_bed_list.append({
            "bed_number": r["Bed_Number"],
            "patient_id": r["Patient_ID"],
            "patient_name": r["Patient_Name"],
            "department": r["Department"],
            "doctor": r["Doctor"],
            "diagnosis": r["Diagnosis"],
            "admission_date": r["Admission_Date"].strftime("%Y-%m-%d"),
            "expected_discharge": r["Discharge_Date"].strftime("%Y-%m-%d"),
        })

    result = {
        "empty": False,
        "reference_date": ref_ts.strftime("%Y-%m-%d"),
        "kpis": {
            "total_patients": total_patients,
            "total_doctors": total_doctors,
            "total_departments": total_departments,
            "total_admissions": total_admissions,
            "total_discharges": total_discharges,
            "active_inpatients": active_inpatients,
            "total_revenue": total_revenue,
            "avg_billing": avg_billing,
            "avg_age": avg_age,
            "avg_los": avg_los,
        },
        "patients": {
            "gender_labels": gender_labels,
            "gender_counts": gender_counts,
            "age_group_labels": AGE_LABELS,
            "age_group_counts": age_group_counts,
            "monthly_labels": monthly_pat_labels,
            "monthly_unique_patients": monthly_unique_patients,
            "monthly_admissions": monthly_adm_counts,
            "age_gender_matrix": age_gender_matrix,
            "most_common_age_group": most_common_age_group,
        },
        "departments": {
            "summary": dept_summary,
            "labels": [d["department"] for d in dept_summary],
            "patient_counts": [d["admissions"] for d in dept_summary],
            "unique_patients": [d["patients"] for d in dept_summary],
            "revenues": [d["revenue"] for d in dept_summary],
            "avg_los": [d["avg_los"] for d in dept_summary],
            "most_visited": most_visited_dept,
            "least_visited": least_visited_dept,
            "highest_revenue": highest_rev_dept,
        },
        "doctors": {
            "summary": doc_summary,
            "labels": [d["doctor"] for d in doc_summary],
            "patient_counts": [d["admissions"] for d in doc_summary],
            "revenues": [d["revenue"] for d in doc_summary],
            "avg_los": [d["avg_los"] for d in doc_summary],
            "most_visited": most_visited_doc,
            "top_revenue": top_rev_doc,
            "dept_doctor_labels": dept_doc_counts_series.index.tolist(),
            "dept_doctor_counts": [int(v) for v in dept_doc_counts_series.values],
        },
        "revenue": {
            "monthly_labels": rev_month_labels,
            "monthly_values": rev_month_values,
            "highest_month": highest_month,
            "highest_month_val": highest_month_val,
            "lowest_month": lowest_month,
            "lowest_month_val": lowest_month_val,
            "dept_labels": [d["department"] for d in sorted(dept_summary, key=lambda x: x["revenue"], reverse=True)],
            "dept_values": [d["revenue"] for d in sorted(dept_summary, key=lambda x: x["revenue"], reverse=True)],
        },
        "admissions": {
            "monthly_labels": adm_disc_labels,
            "monthly_admissions": adm_series_vals,
            "monthly_discharges": disc_series_vals,
            "los_labels": los_buckets.index.tolist(),
            "los_counts": [int(v) for v in los_buckets.values],
            "recent_records": recent_records,
        },
        "diseases": {
            "summary": disease_summary,
            "labels": [d["diagnosis"] for d in disease_summary],
            "patient_counts": [d["admissions"] for d in disease_summary],
            "revenues": [d["revenue"] for d in disease_summary],
            "most_common": most_common_disease,
            "highest_revenue": highest_rev_disease,
            "dept_disease_matrix": dept_disease_matrix,
        },
        "bed_occupancy": {
            "total_beds": total_beds,
            "occupied_beds": occupied_beds,
            "available_beds": available_beds,
            "occupancy_rate": occupancy_rate,
            "dept_labels": bed_dept_grp.index.tolist(),
            "dept_occupied": [int(v) for v in bed_dept_grp.values],
            "active_beds": active_bed_list,
        },
    }

    result["insights"] = generate_ai_insights(work, result)
    return result


def generate_ai_insights(df: pd.DataFrame, analytics: dict) -> list[dict]:
    """
    Generate real, data-backed automated insights from actual dataset metrics.
    """
    insights = []
    kpis = analytics["kpis"]
    depts = analytics["departments"]["summary"]
    docs = analytics["doctors"]["summary"]
    diseases = analytics["diseases"]["summary"]
    rev = analytics["revenue"]
    bed = analytics["bed_occupancy"]

    if depts:
        top_dept = depts[0]
        low_dept = depts[-1]
        share = round((top_dept["admissions"] / max(1, kpis["total_admissions"])) * 100, 1)
        insights.append({
            "category": "Department Traffic",
            "icon": "fa-hospital",
            "color": "primary",
            "title": f"{top_dept['department']} Leads Patient Volume",
            "detail": (
                f"{top_dept['department']} recorded the highest volume with {top_dept['admissions']:,} admissions "
                f"({share}% of total visits) and ₹{top_dept['revenue']:,.2f} in revenue. "
                f"Conversely, {low_dept['department']} had the lowest visits ({low_dept['admissions']:,} admissions)."
            ),
        })

    if rev["highest_month"] != "N/A":
        avg_m_rev = float(np.mean(rev["monthly_values"])) if rev["monthly_values"] else 0.0
        pct_above = (
            round(((rev["highest_month_val"] - avg_m_rev) / avg_m_rev) * 100, 1)
            if avg_m_rev > 0
            else 0.0
        )
        insights.append({
            "category": "Revenue Peak",
            "icon": "fa-indian-rupee-sign",
            "color": "teal",
            "title": f"Highest Revenue in {rev['highest_month']}",
            "detail": (
                f"Monthly revenue peaked in {rev['highest_month']} at ₹{rev['highest_month_val']:,.2f} "
                f"({pct_above:+.1f}% vs. the monthly average of ₹{avg_m_rev:,.2f}). "
                f"The lowest revenue month was {rev['lowest_month']} at ₹{rev['lowest_month_val']:,.2f}."
            ),
        })

    if diseases:
        top_dis = diseases[0]
        top_rev_dis = max(diseases, key=lambda x: x["revenue"])
        insights.append({
            "category": "Disease Burden",
            "icon": "fa-virus",
            "color": "info",
            "title": f"{top_dis['diagnosis']} is the Most Prevalent Diagnosis",
            "detail": (
                f"{top_dis['diagnosis']} accounted for {top_dis['admissions']:,} cases across {top_dis['patients']:,} patients "
                f"(primarily in {top_dis['top_department']}). "
                f"Financially, {top_rev_dis['diagnosis']} generated the highest treatment revenue (₹{top_rev_dis['revenue']:,.2f})."
            ),
        })

    if docs:
        top_doc = docs[0]
        top_rev_doc = max(docs, key=lambda x: x["revenue"])
        insights.append({
            "category": "Physician Performance",
            "icon": "fa-user-doctor",
            "color": "success",
            "title": f"{top_doc['doctor']} Treated the Most Patients",
            "detail": (
                f"{top_doc['doctor']} ({top_doc['department']}) handled {top_doc['admissions']:,} admissions "
                f"with an average stay of {top_doc['avg_los']} days. "
                f"Highest revenue physician: {top_rev_doc['doctor']} (₹{top_rev_doc['revenue']:,.2f})."
            ),
        })

    if depts:
        longest_dept = max(depts, key=lambda x: x["avg_los"])
        insights.append({
            "category": "Length of Stay",
            "icon": "fa-clock",
            "color": "secondary",
            "title": f"Average Stay is {kpis['avg_los']} Days",
            "detail": (
                f"Across {kpis['total_admissions']:,} admissions, average Length of Stay is {kpis['avg_los']} days "
                f"with an average patient age of {kpis['avg_age']} years. "
                f"{longest_dept['department']} shows the longest average stay ({longest_dept['avg_los']} days)."
            ),
        })

    occ = bed["occupancy_rate"]
    status_word = "Critical" if occ >= 85 else ("High" if occ >= 70 else "Optimal")
    color_word = "danger" if occ >= 85 else ("warning" if occ >= 70 else "teal")
    insights.append({
        "category": "Bed Capacity",
        "icon": "fa-bed",
        "color": color_word,
        "title": f"{status_word} Bed Utilization at {occ}%",
        "detail": (
            f"Currently {bed['occupied_beds']} of {bed['total_beds']} beds are occupied "
            f"({bed['available_beds']} beds available) based on active admissions as of {analytics.get('reference_date', 'today')}."
        ),
    })

    return insights


def compute_detailed_breakdown(
    full_df: pd.DataFrame,
    filtered_df: pd.DataFrame,
    search: str = "",
    sort_by: str = "admission_date",
    sort_dir: str = "desc",
    page: int = 1,
    per_page: int = 15,
    view_mode: str = "patients",
) -> dict:
    """
    Compute detailed breakdown metrics (counts, percentages, gender/age/dept/disease/doctor
    distributions) and paginated/sortable patient records for interactive drill-down panels.
    """
    total_base_patients = int(full_df["Patient_ID"].nunique()) if full_df is not None and not full_df.empty else 0
    total_base_admissions = int(len(full_df)) if full_df is not None and not full_df.empty else 0

    if filtered_df is None or filtered_df.empty:
        return {
            "summary": {
                "total_base_patients": total_base_patients,
                "total_base_admissions": total_base_admissions,
                "unique_patients": 0,
                "total_admissions": 0,
                "patient_percentage": 0.0,
                "admission_percentage": 0.0,
                "male_patients": 0,
                "female_patients": 0,
                "other_patients": 0,
                "avg_age": 0.0,
                "avg_los": 0.0,
                "total_revenue": 0.0,
                "avg_billing": 0.0,
                "age_distribution": [{"age_group": ag, "patients": 0, "admissions": 0} for ag in AGE_LABELS],
                "department_distribution": [],
                "disease_distribution": [],
                "doctor_distribution": [],
            },
            "records": [],
            "pagination": {
                "page": 1,
                "per_page": per_page,
                "total_records": 0,
                "total_pages": 1,
            },
        }

    work = filtered_df.copy()
    work["Admission_Date"] = pd.to_datetime(work["Admission_Date"])
    work["Discharge_Date"] = pd.to_datetime(work["Discharge_Date"])
    if "Length_of_Stay" not in work.columns:
        work["Length_of_Stay"] = (work["Discharge_Date"] - work["Admission_Date"]).dt.days.clip(lower=0)
    work["Age_Group"] = assign_age_group(work["Age"])

    unique_pat_df = work.drop_duplicates(subset=["Patient_ID"])
    unique_patients = int(len(unique_pat_df))
    total_admissions = int(len(work))

    male_patients = int((unique_pat_df["Gender"] == "Male").sum())
    female_patients = int((unique_pat_df["Gender"] == "Female").sum())
    other_patients = int((~unique_pat_df["Gender"].isin(["Male", "Female"])).sum())

    # Age distribution
    age_pat_counts = unique_pat_df["Age_Group"].value_counts().reindex(AGE_LABELS, fill_value=0)
    age_adm_counts = work["Age_Group"].value_counts().reindex(AGE_LABELS, fill_value=0)
    age_distribution = [
        {
            "age_group": ag,
            "patients": int(age_pat_counts[ag]),
            "admissions": int(age_adm_counts[ag]),
        }
        for ag in AGE_LABELS
    ]

    # Department distribution
    dept_grp = (
        work.groupby("Department")
        .agg(patients=("Patient_ID", "nunique"), admissions=("Patient_ID", "count"), revenue=("Billing_Amount", "sum"))
        .sort_values(by="patients", ascending=False)
    )
    department_distribution = [
        {
            "department": name,
            "patients": int(row["patients"]),
            "admissions": int(row["admissions"]),
            "revenue": round(float(row["revenue"]), 2),
        }
        for name, row in dept_grp.iterrows()
    ]

    # Disease distribution
    dis_grp = (
        work.groupby("Diagnosis")
        .agg(patients=("Patient_ID", "nunique"), admissions=("Patient_ID", "count"), revenue=("Billing_Amount", "sum"))
        .sort_values(by="patients", ascending=False)
    )
    disease_distribution = [
        {
            "diagnosis": name,
            "patients": int(row["patients"]),
            "admissions": int(row["admissions"]),
            "revenue": round(float(row["revenue"]), 2),
        }
        for name, row in dis_grp.iterrows()
    ]

    # Doctor distribution
    doc_grp = (
        work.groupby("Doctor")
        .agg(
            department=("Department", "first"),
            patients=("Patient_ID", "nunique"),
            admissions=("Patient_ID", "count"),
            revenue=("Billing_Amount", "sum"),
        )
        .sort_values(by="patients", ascending=False)
    )
    doctor_distribution = [
        {
            "doctor": name,
            "department": row["department"],
            "patients": int(row["patients"]),
            "admissions": int(row["admissions"]),
            "revenue": round(float(row["revenue"]), 2),
        }
        for name, row in doc_grp.iterrows()
    ]

    summary = {
        "total_base_patients": total_base_patients,
        "total_base_admissions": total_base_admissions,
        "unique_patients": unique_patients,
        "total_admissions": total_admissions,
        "patient_percentage": round((unique_patients / max(1, total_base_patients)) * 100, 1),
        "admission_percentage": round((total_admissions / max(1, total_base_admissions)) * 100, 1),
        "male_patients": male_patients,
        "female_patients": female_patients,
        "other_patients": other_patients,
        "avg_age": _safe_float(unique_pat_df["Age"].mean(), 0.0, 1),
        "avg_los": _safe_float(work["Length_of_Stay"].mean(), 0.0, 1),
        "total_revenue": _safe_float(work["Billing_Amount"].sum(), 0.0, 2),
        "avg_billing": _safe_float(work["Billing_Amount"].mean(), 0.0, 2),
        "age_distribution": age_distribution,
        "department_distribution": department_distribution,
        "disease_distribution": disease_distribution,
        "doctor_distribution": doctor_distribution,
    }

    # Apply table search
    table_df = work.copy()
    search_clean = (search or "").strip().lower()
    if search_clean:
        mask = (
            table_df["Patient_ID"].astype(str).str.lower().str.contains(search_clean, na=False)
            | table_df["Patient_Name"].astype(str).str.lower().str.contains(search_clean, na=False)
            | table_df["Doctor"].astype(str).str.lower().str.contains(search_clean, na=False)
            | table_df["Department"].astype(str).str.lower().str.contains(search_clean, na=False)
            | table_df["Diagnosis"].astype(str).str.lower().str.contains(search_clean, na=False)
        )
        table_df = table_df[mask]

    # Deduplicate per Patient_ID when in unique-patients view mode
    visit_counts = table_df.groupby("Patient_ID")["Patient_ID"].transform("count")
    table_df["Visit_Count"] = visit_counts
    if view_mode == "patients":
        table_df = (
            table_df.sort_values(by=["Admission_Date", "Admission_ID"], ascending=[False, False])
            .drop_duplicates(subset=["Patient_ID"], keep="first")
        )

    # Sort
    sort_col_map = {
        "patient_id": "Patient_ID",
        "patient_name": "Patient_Name",
        "age": "Age",
        "gender": "Gender",
        "department": "Department",
        "doctor": "Doctor",
        "diagnosis": "Diagnosis",
        "admission_date": "Admission_Date",
        "discharge_date": "Discharge_Date",
        "billing_amount": "Billing_Amount",
        "los": "Length_of_Stay",
    }
    sort_col = sort_col_map.get(sort_by, "Admission_Date")
    ascending = str(sort_dir).lower() == "asc"
    table_df = table_df.sort_values(by=[sort_col, "Patient_ID"], ascending=[ascending, True])

    total_records = int(len(table_df))
    per_page = max(5, min(100, int(per_page)))
    total_pages = max(1, (total_records + per_page - 1) // per_page)
    page = max(1, min(int(page), total_pages))
    start_idx = (page - 1) * per_page
    page_df = table_df.iloc[start_idx : start_idx + per_page]

    records = []
    for _, r in page_df.iterrows():
        records.append({
            "admission_id": int(r["Admission_ID"]),
            "patient_id": str(r["Patient_ID"]),
            "patient_name": str(r["Patient_Name"]),
            "age": int(r["Age"]),
            "gender": str(r["Gender"]),
            "department": str(r["Department"]),
            "doctor": str(r["Doctor"]),
            "diagnosis": str(r["Diagnosis"]),
            "admission_date": r["Admission_Date"].strftime("%Y-%m-%d"),
            "discharge_date": r["Discharge_Date"].strftime("%Y-%m-%d"),
            "los": int(r["Length_of_Stay"]),
            "billing_amount": round(float(r["Billing_Amount"]), 2),
            "bed_number": str(r["Bed_Number"]),
            "visit_count": int(r["Visit_Count"]),
        })

    return {
        "summary": summary,
        "records": records,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total_records": total_records,
            "total_pages": total_pages,
        },
    }
