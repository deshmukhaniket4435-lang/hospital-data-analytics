"""
MedCare BI Enterprise - Power BI Star Schema Preparation Script
Reads ../hospital_dataset.csv and builds:
  1. PowerBI_Dashboard/hospital_dataset.csv (cleaned flat dataset)
  2. PowerBI_Dashboard/star_schema/*.csv (normalized Star Schema tables for Power BI):
     - Fact_Admissions.csv
     - Dim_Date.csv
     - Dim_Department.csv
     - Dim_Doctor.csv
     - Dim_Disease.csv
     - Dim_Patient.csv
     - Hospital_Capacity.csv
"""

import os
import sys
import pandas as pd

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
sys.path.insert(0, PROJECT_ROOT)

from analytics import clean_dataframe
from generate_dataset import get_doctor_metadata
from models import DatabaseManager


DEPT_BED_CAPACITY = {
    "General Medicine": 24,
    "Cardiology": 18,
    "Orthopedics": 14,
    "Oncology": 14,
    "Gynecology": 14,
    "Pediatrics": 14,
    "Neurology": 14,
    "Dermatology": 8,
}

DISEASE_CLINICAL_CATEGORY = {
    "Heart Disease": "Cardiovascular",
    "Hypertension": "Cardiovascular",
    "Diabetes": "Metabolic & Endocrine",
    "Pneumonia": "Respiratory",
    "Asthma": "Respiratory",
    "Cancer": "Oncology",
    "Arthritis": "Musculoskeletal",
    "Fracture Care": "Musculoskeletal",
    "Migraine": "Neurological",
    "Eczema": "Dermatological",
    "Anemia Care": "Hematological",
}


def map_enterprise_age_group(age: int) -> tuple[str, int]:
    if age <= 18:
        return "0-18 Pediatric", 1
    if age <= 35:
        return "19-35 Young Adult", 2
    if age <= 55:
        return "36-55 Middle-Aged", 3
    return "56+ Senior", 4


def map_los_bucket(los: int) -> tuple[str, int]:
    if los <= 2:
        return "1-2 days", 1
    if los <= 5:
        return "3-5 days", 2
    if los <= 10:
        return "6-10 days", 3
    return "10+ days", 4


def build_powerbi_datasets():
    source_csv = os.path.join(PROJECT_ROOT, "hospital_dataset.csv")
    if not os.path.exists(source_csv):
        raise FileNotFoundError(f"Source dataset not found at {source_csv}")

    raw_df = pd.read_csv(source_csv)
    cleaned_df, clean_report = clean_dataframe(raw_df)

    flat_df = cleaned_df.copy()
    flat_df["Admission_Date_dt"] = pd.to_datetime(flat_df["Admission_Date"])
    flat_df["Discharge_Date_dt"] = pd.to_datetime(flat_df["Discharge_Date"])

    ref_ts = flat_df["Admission_Date_dt"].max()

    age_mapped = flat_df["Age"].astype(int).apply(map_enterprise_age_group)
    flat_df["Age_Group"] = [x[0] for x in age_mapped]
    flat_df["Age_Group_Sort"] = [x[1] for x in age_mapped]

    los_mapped = flat_df["Length_of_Stay"].astype(int).apply(map_los_bucket)
    flat_df["LOS_Bucket"] = [x[0] for x in los_mapped]
    flat_df["LOS_Bucket_Sort"] = [x[1] for x in los_mapped]

    flat_df["Admission_Status"] = flat_df["Discharge_Date_dt"].apply(
        lambda d: "Admitted" if d > ref_ts else "Discharged"
    )

    flat_export = flat_df.drop(columns=["Admission_Date_dt", "Discharge_Date_dt"]).copy()
    flat_export["Admission_Date"] = pd.to_datetime(flat_export["Admission_Date"]).dt.strftime("%Y-%m-%d")
    flat_export["Discharge_Date"] = pd.to_datetime(flat_export["Discharge_Date"]).dt.strftime("%Y-%m-%d")

    flat_out_path = os.path.join(CURRENT_DIR, "hospital_dataset.csv")
    flat_export.to_csv(flat_out_path, index=False)

    star_dir = os.path.join(CURRENT_DIR, "star_schema")
    os.makedirs(star_dir, exist_ok=True)

    # Remove legacy star schema CSV filenames if present
    for legacy_csv in [
        "Dim_Calendar.csv",
        "Dim_Departments.csv",
        "Dim_Doctors.csv",
        "Dim_Patients.csv",
    ]:
        legacy_path = os.path.join(star_dir, legacy_csv)
        if os.path.exists(legacy_path):
            os.remove(legacy_path)

    # 1. Dim_Department
    depts = sorted(flat_df["Department"].unique())
    dim_department = pd.DataFrame({
        "Department_ID": [f"DEPT-{i + 1:02d}" for i in range(len(depts))],
        "Department_Name": depts,
        "Bed_Capacity": [DEPT_BED_CAPACITY.get(d, 15) for d in depts],
        "Target_Occupancy_Pct": [0.80 for _ in depts],
    })
    dept_id_map = dict(zip(dim_department["Department_Name"], dim_department["Department_ID"]))

    # 2. Dim_Doctor
    doctor_meta = get_doctor_metadata()
    doc_pairs = (
        flat_df[["Doctor", "Department"]]
        .drop_duplicates(subset=["Doctor"])
        .sort_values("Doctor")
        .reset_index(drop=True)
    )
    dim_doctor = pd.DataFrame({
        "Doctor_ID": [f"DOC-{i + 1:03d}" for i in range(len(doc_pairs))],
        "Doctor_Name": doc_pairs["Doctor"],
        "Department_ID": doc_pairs["Department"].map(dept_id_map),
        "Department_Name": doc_pairs["Department"],
        "Specialization": [
            doctor_meta.get(d, (dept, f"{dept} Specialist"))[1]
            for d, dept in zip(doc_pairs["Doctor"], doc_pairs["Department"])
        ],
    })
    doc_id_map = dict(zip(dim_doctor["Doctor_Name"], dim_doctor["Doctor_ID"]))

    # 3. Dim_Disease
    disease_primary_dept = (
        flat_df.groupby("Diagnosis")["Department"]
        .agg(lambda s: s.mode().iloc[0] if not s.empty else "General Medicine")
        .to_dict()
    )
    diseases = sorted(flat_df["Diagnosis"].unique())
    dim_disease = pd.DataFrame({
        "Disease_ID": [f"DIS-{i + 1:02d}" for i in range(len(diseases))],
        "Disease_Name": diseases,
        "Primary_Department": [disease_primary_dept.get(d, "General Medicine") for d in diseases],
        "Clinical_Category": [DISEASE_CLINICAL_CATEGORY.get(d, "General Clinical") for d in diseases],
    })
    disease_id_map = dict(zip(dim_disease["Disease_Name"], dim_disease["Disease_ID"]))

    # 4. Dim_Patient
    pat_visit_counts = flat_df.groupby("Patient_ID").size().to_dict()
    pat_df = (
        flat_df.drop_duplicates(subset=["Patient_ID"])
        .sort_values("Patient_ID")
        .reset_index(drop=True)
    )
    dim_patient = pd.DataFrame({
        "Patient_ID": pat_df["Patient_ID"],
        "Patient_Name": pat_df["Patient_Name"],
        "Age": pat_df["Age"].astype(int),
        "Gender": pat_df["Gender"],
        "Age_Group": pat_df["Age_Group"],
        "Age_Group_Sort": pat_df["Age_Group_Sort"].astype(int),
        "Admission_Count": [int(pat_visit_counts.get(pid, 1)) for pid in pat_df["Patient_ID"]],
        "Patient_Loyalty": [
            "Returning" if pat_visit_counts.get(pid, 1) > 1 else "Single-Visit"
            for pid in pat_df["Patient_ID"]
        ],
        "Contact": [DatabaseManager._synthetic_contact(pid) for pid in pat_df["Patient_ID"]],
        "City": [DatabaseManager._synthetic_address(pid) for pid in pat_df["Patient_ID"]],
    })

    # 5. Dim_Date
    min_dt = flat_df["Admission_Date_dt"].min()
    max_dt = flat_df["Discharge_Date_dt"].max()
    date_range = pd.date_range(start=min_dt, end=max_dt, freq="D")
    dim_date = pd.DataFrame({
        "Date": date_range.strftime("%Y-%m-%d"),
        "Year": date_range.year,
        "Quarter": "Q" + date_range.quarter.astype(str) + " " + date_range.year.astype(str),
        "Quarter_Sort": date_range.year * 10 + date_range.quarter,
        "Month_Number": date_range.month,
        "Month_Name": date_range.strftime("%B"),
        "Month_Short": date_range.strftime("%b"),
        "Month_Year": date_range.strftime("%b %Y"),
        "Month_Year_Sort": date_range.strftime("%Y%m").astype(int),
        "Day_of_Month": date_range.day,
        "Weekday": date_range.strftime("%A"),
        "Weekday_Short": date_range.strftime("%a"),
        "Weekday_Num": date_range.weekday + 1,
        "Is_Weekend": ["Weekend" if d >= 5 else "Weekday" for d in date_range.weekday],
    })

    # 6. Fact_Admissions
    fact_admissions = pd.DataFrame({
        "Admission_ID": [f"ADM-{i + 1:05d}" for i in range(len(flat_df))],
        "Patient_ID": flat_df["Patient_ID"],
        "Doctor_ID": flat_df["Doctor"].map(doc_id_map),
        "Department_ID": flat_df["Department"].map(dept_id_map),
        "Disease_ID": flat_df["Diagnosis"].map(disease_id_map),
        "Admission_Date": flat_df["Admission_Date_dt"].dt.strftime("%Y-%m-%d"),
        "Discharge_Date": flat_df["Discharge_Date_dt"].dt.strftime("%Y-%m-%d"),
        "Diagnosis": flat_df["Diagnosis"],
        "Billing_Amount": flat_df["Billing_Amount"].round(2),
        "Bed_Number": flat_df["Bed_Number"],
        "Length_of_Stay": flat_df["Length_of_Stay"].astype(int),
        "LOS_Bucket": flat_df["LOS_Bucket"],
        "LOS_Bucket_Sort": flat_df["LOS_Bucket_Sort"].astype(int),
        "Admission_Status": flat_df["Admission_Status"],
    })

    # 7. Hospital_Capacity
    hospital_capacity = pd.DataFrame([{
        "Hospital_Name": "MedCare Analytics Hospital",
        "Total_Beds": int(sum(DEPT_BED_CAPACITY.values())),
        "Snapshot_Date": ref_ts.strftime("%Y-%m-%d"),
        "Target_Occupancy_Pct": 0.80,
    }])

    dim_department.to_csv(os.path.join(star_dir, "Dim_Department.csv"), index=False)
    dim_doctor.to_csv(os.path.join(star_dir, "Dim_Doctor.csv"), index=False)
    dim_disease.to_csv(os.path.join(star_dir, "Dim_Disease.csv"), index=False)
    dim_patient.to_csv(os.path.join(star_dir, "Dim_Patient.csv"), index=False)
    dim_date.to_csv(os.path.join(star_dir, "Dim_Date.csv"), index=False)
    fact_admissions.to_csv(os.path.join(star_dir, "Fact_Admissions.csv"), index=False)
    hospital_capacity.to_csv(os.path.join(star_dir, "Hospital_Capacity.csv"), index=False)

    print("MedCare BI Enterprise datasets prepared successfully:")
    print(f" - Flat dataset: {flat_out_path} ({len(flat_export)} rows)")
    print(f" - Fact_Admissions: {len(fact_admissions)} rows")
    print(f" - Dim_Patient: {len(dim_patient)} rows")
    print(f" - Dim_Doctor: {len(dim_doctor)} rows")
    print(f" - Dim_Department: {len(dim_department)} rows (Total Beds: {dim_department['Bed_Capacity'].sum()})")
    print(f" - Dim_Disease: {len(dim_disease)} rows")
    print(f" - Dim_Date: {len(dim_date)} rows ({dim_date['Date'].min()} to {dim_date['Date'].max()})")
    print(f" - Clean Report: {clean_report}")


if __name__ == "__main__":
    build_powerbi_datasets()
