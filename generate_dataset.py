"""
Sample Hospital Dataset Generator
Generates realistic hospital admission, patient, doctor, department,
disease, billing, and bed occupancy records saved as hospital_dataset.csv.
"""

from datetime import datetime, timedelta
import os
import random

import numpy as np
import pandas as pd


FIRST_NAMES_MALE = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Shaurya", "Atharva", "Kabir", "Rohan", "Rahul",
    "Vikram", "Suresh", "Rajesh", "Anil", "Manoj", "Deepak", "Nikhil",
    "Siddharth", "Karan", "Pranav", "Varun", "Gaurav", "Amit", "Rakesh", "Harsh"
]

FIRST_NAMES_FEMALE = [
    "Aadhya", "Ananya", "Diya", "Saanvi", "Pari", "Myra", "Aarohi", "Anika",
    "Navya", "Kavya", "Ira", "Meera", "Priya", "Neha", "Pooja", "Sneha",
    "Riya", "Shruti", "Nisha", "Swati", "Sunita", "Anita", "Rekha", "Geeta",
    "Divya", "Komal", "Tanvi", "Ishita", "Sakshi", "Aditi"
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Gupta", "Mehta",
    "Joshi", "Kulkarni", "Deshmukh", "Singh", "Kumar", "Das", "Chatterjee",
    "Banerjee", "Mishra", "Tiwari", "Pandey", "Rao", "Menon", "Pillai",
    "Agarwal", "Malhotra", "Kapoor", "Bhat", "Jain", "Sinha", "Chauhan", "Yadav"
]

DEPARTMENT_CONFIG = {
    "Cardiology": {
        "weight": 0.16,
        "doctors": [
            ("Dr. Rajesh Kulkarni", "Interventional Cardiology"),
            ("Dr. Meenakshi Iyer", "Clinical Cardiology"),
            ("Dr. Arvind Menon", "Cardiac Electrophysiology"),
        ],
        "diagnoses": [
            ("Heart Disease", 0.55, (35000, 145000), (4, 12)),
            ("Hypertension", 0.45, (12000, 42000), (2, 6)),
        ],
    },
    "Neurology": {
        "weight": 0.11,
        "doctors": [
            ("Dr. Vikram Deshmukh", "Neurology & Stroke Care"),
            ("Dr. Nandini Rao", "Headache & Epilepsy Specialist"),
        ],
        "diagnoses": [
            ("Migraine", 0.60, (8000, 26000), (1, 4)),
            ("Hypertension", 0.20, (14000, 40000), (2, 6)),
            ("Heart Disease", 0.20, (28000, 95000), (3, 9)),
        ],
    },
    "Orthopedics": {
        "weight": 0.13,
        "doctors": [
            ("Dr. Sandeep Malhotra", "Joint Replacement & Trauma"),
            ("Dr. Kavita Joshi", "Spine & Arthritis Surgery"),
        ],
        "diagnoses": [
            ("Arthritis", 0.70, (18000, 75000), (2, 8)),
            ("Fracture Care", 0.30, (22000, 88000), (3, 10)),
        ],
    },
    "General Medicine": {
        "weight": 0.20,
        "doctors": [
            ("Dr. Anil Sharma", "Internal Medicine"),
            ("Dr. Priya Nair", "Critical & General Care"),
            ("Dr. Suresh Gupta", "Diabetology & Internal Medicine"),
        ],
        "diagnoses": [
            ("Diabetes", 0.42, (10000, 38000), (2, 7)),
            ("Hypertension", 0.30, (9000, 32000), (1, 5)),
            ("Pneumonia", 0.28, (18000, 58000), (3, 9)),
        ],
    },
    "Pediatrics": {
        "weight": 0.12,
        "doctors": [
            ("Dr. Sneha Chatterjee", "Pediatric Pulmonology"),
            ("Dr. Rohit Tiwari", "General Pediatrics"),
        ],
        "diagnoses": [
            ("Asthma", 0.55, (9000, 28000), (2, 5)),
            ("Pneumonia", 0.45, (15000, 45000), (3, 7)),
        ],
    },
    "Dermatology": {
        "weight": 0.08,
        "doctors": [
            ("Dr. Aditi Kapoor", "Clinical Dermatology"),
            ("Dr. Karan Bhat", "Allergy & Skin Care"),
        ],
        "diagnoses": [
            ("Eczema", 0.55, (5000, 18000), (1, 3)),
            ("Asthma", 0.45, (8000, 22000), (1, 4)),
        ],
    },
    "Oncology": {
        "weight": 0.10,
        "doctors": [
            ("Dr. Siddharth Banerjee", "Medical Oncology"),
            ("Dr. Sunita Verma", "Radiation Oncology"),
        ],
        "diagnoses": [
            ("Cancer", 0.85, (65000, 240000), (5, 16)),
            ("Pneumonia", 0.15, (24000, 62000), (3, 8)),
        ],
    },
    "Gynecology": {
        "weight": 0.10,
        "doctors": [
            ("Dr. Pooja Deshpande", "Obstetrics & Gynecology"),
            ("Dr. Ritu Agarwal", "Reproductive Medicine"),
        ],
        "diagnoses": [
            ("Diabetes", 0.35, (12000, 36000), (2, 5)),
            ("Hypertension", 0.35, (11000, 34000), (2, 5)),
            ("Anemia Care", 0.30, (9000, 27000), (1, 4)),
        ],
    },
}


def get_doctor_metadata():
    """Return a mapping of doctor_name -> (department, specialization)."""
    meta = {}
    for dept, info in DEPARTMENT_CONFIG.items():
        for doc_name, spec in info["doctors"]:
            meta[doc_name] = (dept, spec)
    return meta


def generate_hospital_dataset(
    output_path: str = "hospital_dataset.csv",
    num_records: int = 1200,
    total_beds: int = 120,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate a realistic hospital dataset with >= 1000 records and save to CSV.

    Returns the generated DataFrame.
    """
    random.seed(seed)
    np.random.seed(seed)

    # Generate a pool of ~900 unique patients so some patients have repeat admissions
    num_unique_patients = max(750, int(num_records * 0.76))
    patient_pool = []
    for i in range(1, num_unique_patients + 1):
        gender = random.choice(["Male", "Female"])
        first = random.choice(FIRST_NAMES_MALE if gender == "Male" else FIRST_NAMES_FEMALE)
        last = random.choice(LAST_NAMES)
        # Skew ages realistically across all 5 age buckets
        bucket = random.choices(
            ["0-18", "19-30", "31-45", "46-60", "60+"],
            weights=[0.14, 0.18, 0.25, 0.23, 0.20],
            k=1,
        )[0]
        if bucket == "0-18":
            age = random.randint(1, 18)
        elif bucket == "19-30":
            age = random.randint(19, 30)
        elif bucket == "31-45":
            age = random.randint(31, 45)
        elif bucket == "46-60":
            age = random.randint(46, 60)
        else:
            age = random.randint(61, 88)

        patient_pool.append({
            "Patient_ID": f"PAT-{1000 + i}",
            "Patient_Name": f"{first} {last}",
            "Age": age,
            "Gender": gender,
        })

    departments = list(DEPARTMENT_CONFIG.keys())
    dept_weights = [DEPARTMENT_CONFIG[d]["weight"] for d in departments]

    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=364)

    all_beds = [f"B-{101 + idx}" for idx in range(total_beds)]

    records = []

    # Reserve ~72% of beds for currently active inpatients (around 80-86 beds occupied)
    active_count = min(int(total_beds * 0.68), max(45, int(num_records * 0.07)))
    historical_count = num_records - active_count

    # Create seasonal monthly weights so revenue & admissions have realistic peaks
    for idx in range(num_records):
        is_active = idx >= historical_count

        dept = random.choices(departments, weights=dept_weights, k=1)[0]
        dept_info = DEPARTMENT_CONFIG[dept]

        # Match patient demographics to department sensibly
        if dept == "Pediatrics":
            candidates = [p for p in patient_pool if p["Age"] <= 18]
        elif dept == "Gynecology":
            candidates = [p for p in patient_pool if p["Gender"] == "Female" and p["Age"] >= 18]
        else:
            candidates = [p for p in patient_pool if p["Age"] >= 16]

        patient = random.choice(candidates if candidates else patient_pool)

        doctor_name, _ = random.choice(dept_info["doctors"])

        diag_choices = dept_info["diagnoses"]
        diag_names = [d[0] for d in diag_choices]
        diag_weights = [d[1] for d in diag_choices]
        chosen_idx = random.choices(range(len(diag_choices)), weights=diag_weights, k=1)[0]
        diagnosis, _, bill_range, stay_range = diag_choices[chosen_idx]

        los_days = random.randint(stay_range[0], stay_range[1])

        if is_active:
            # Active inpatient: admitted within last (los_days - 1) days, discharge in future
            days_ago = random.randint(0, max(0, min(los_days - 1, 6)))
            adm_date = end_date - timedelta(days=days_ago)
            disc_date = adm_date + timedelta(days=los_days)
            if disc_date <= end_date:
                disc_date = end_date + timedelta(days=random.randint(1, 4))
            bed_number = all_beds[(idx - historical_count) % len(all_beds)]
        else:
            # Historical discharged record within the past 364 days
            max_offset = max(10, 364 - los_days - 1)
            day_offset = random.randint(0, max_offset)
            adm_date = start_date + timedelta(days=day_offset)
            disc_date = adm_date + timedelta(days=los_days)
            if disc_date > end_date:
                adm_date = end_date - timedelta(days=los_days + random.randint(1, 10))
                disc_date = adm_date + timedelta(days=los_days)
            bed_number = random.choice(all_beds)

        base_bill = random.uniform(bill_range[0], bill_range[1])
        # Slight upward adjustment for longer stays and older age
        billing_amount = round(base_bill + (los_days * random.uniform(800, 2200)), 2)

        records.append({
            "Patient_ID": patient["Patient_ID"],
            "Patient_Name": patient["Patient_Name"],
            "Age": patient["Age"],
            "Gender": patient["Gender"],
            "Doctor": doctor_name,
            "Department": dept,
            "Admission_Date": adm_date.strftime("%Y-%m-%d"),
            "Discharge_Date": disc_date.strftime("%Y-%m-%d"),
            "Diagnosis": diagnosis,
            "Billing_Amount": billing_amount,
            "Bed_Number": bed_number,
        })

    df = pd.DataFrame(records)
    # Sort chronologically by Admission_Date
    df = df.sort_values(by=["Admission_Date", "Patient_ID"]).reset_index(drop=True)

    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    df.to_csv(output_path, index=False)
    return df


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "hospital_dataset.csv")
    generated_df = generate_hospital_dataset(output_path=csv_path, num_records=1200)
    print(f"Generated {len(generated_df)} records at: {csv_path}")
