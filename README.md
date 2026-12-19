# Hospital Data Analytics Dashboard

A complete, full-stack **Hospital Data Analytics Dashboard** built with **Python, Flask, Pandas, NumPy, Matplotlib, Seaborn, SQLite, SQLAlchemy, Bootstrap 5, and Chart.js** for final-year B.Sc. Computer Science project submission and demonstration.

---

## 1. Project Overview & Two-Component Architecture

This final-year B.Sc. Computer Science project is organized into **two completely independent yet complementary components** that analyze the same `hospital_dataset.csv` source data:

1. **Part 1 — Hospital Data Analytics Website (`app.py` / `START_PROJECT.bat`):**
   A full-stack Python + Flask + SQLite operational web portal featuring Admin Login, Patient Management & Records, Doctor & Department Management, CSV/Excel Dataset Upload & Automated Data Cleaning, Interactive Chart.js Dashboard, Automated AI Insights, and PDF/Excel/CSV Report Generation.
2. **Part 2 — Microsoft Power BI Analytics Dashboard (`PowerBI_Dashboard/`):**
   An executive 8-page MedCare BI Enterprise Business Intelligence suite (`1920 x 1080`) with a normalized Star Schema (`TMDL`), DAX measures (`DAX_Measures_Library.dax`), Power Query M ETL script (`PowerQuery_Transformations.pq`), custom JSON theme (`MedCare_BI_Theme.json`), 8 ERP canvas backgrounds (`backgrounds/`), and a pre-configured Power BI Project (`MedCare_BI_Enterprise.pbip`).

### How Both Components Complement Each Other
- **Operational & Transactional Management (Flask Web App):** Handles day-to-day workflows — registering new patient admissions, managing doctors/departments, validating and cleaning uploaded CSV/Excel files into SQLite, and generating formatted PDF/Excel/CSV executive reports.
- **Executive BI & Slice-and-Dice Exploration (Power BI Desktop):** Connects to the Star Schema exported from `hospital_dataset.csv` via `prepare_powerbi_data.py` to deliver interactive executive slicers, cross-filtering, and DAX time-intelligence metrics (`MoM Revenue Growth %`, `Revenue Share %`, role-playing `Admission_Date` / `Discharge_Date` trends). Both components compute identical KPI totals on the 1,200-record dataset.

---

## 2. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | HTML5, CSS3, JavaScript (ES6), Bootstrap 5.3, Chart.js 4.4, Font Awesome 6 |
| **Backend** | Python 3, Flask 3.1, Werkzeug |
| **Data Analytics** | Pandas, NumPy, Matplotlib, Seaborn |
| **Database** | SQLite (`database/hospital.db`), SQLAlchemy 2.0 ORM |
| **Exports & Reports** | ReportLab (PDF), OpenPyXL (Excel `.xlsx`), CSV |

---

## 3. Quick Start (Windows 10 / Windows 11)

### Option A: One-Click Launch (Recommended)
1. Open the `hospital-data-analytics` folder.
2. Double-click **`START_PROJECT.bat`**.
3. The script automatically activates `venv`, verifies dependencies, checks port `5000` (falling back to `5050` if occupied), launches the Flask server, waits until `/health` responds via `open_browser.py`, and opens **`http://127.0.0.1:5000`** in Chrome or your default web browser.
4. Double-click **`STOP_PROJECT.bat`** (or press `Ctrl+C` / close the terminal window) when finished to stop the running server cleanly.

### Option B: First-Time Setup via Installer
1. Double-click **`INSTALL.bat`** to create the virtual environment, install packages, and verify the sample dataset.
2. Double-click **`START_PROJECT.bat`** to run the application.

### Option C: Launch Power BI Dashboard
1. Double-click **`PowerBI_Dashboard\OPEN_POWERBI_DASHBOARD.bat`** to open `MedCare_BI_Enterprise.pbip` (or `.pbix`) in Microsoft Power BI Desktop.
2. See `PowerBI_Dashboard\README.md` and `PowerBI_Dashboard\POWERBI_SETUP_GUIDE.md` for Star Schema relationships, DAX measures, data refresh, and saving `.pbix`.

### Option D: Manual CLI Execution
```powershell
cd hospital-data-analytics
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python generate_dataset.py
python app.py
```
Then open `http://127.0.0.1:5000` in your browser.

---

## 4. Demo Login Credentials

- **Username:** `admin`
- **Password:** `admin123`

*(Passwords and hospital settings like Total Beds and Hospital Name can be updated from the **Settings** page.)*

---

## 5. Modules Included

1. **Main Dashboard:** 8 dynamic KPI cards, Revenue Trend, Bed Occupancy snapshot, Department volume, Disease distribution, and AI-Based Insights.
2. **Patient Analytics:** Gender split (Pie), Age Group distribution `0-18`, `19-30`, `31-45`, `46-60`, `60+` (Bar), Monthly trends (Line), and Demographic matrix.
3. **Department Analytics:** Cardiology, Neurology, Orthopedics, General Medicine, Pediatrics, Dermatology, Oncology, and Gynecology comparisons.
4. **Doctor Analytics:** Physician caseloads, doctor-wise revenue, specializations, and department distribution.
5. **Revenue Analytics:** Monthly revenue trend, highest/lowest revenue months, department revenue share.
6. **Admission & Discharge Analytics:** Monthly admissions vs. discharges, Length of Stay (`Discharge_Date - Admission_Date`) breakdown, recent records table.
7. **Disease Analytics:** Common diagnoses (Diabetes, Hypertension, Heart Disease, Asthma, Arthritis, Pneumonia, Migraine, Cancer, etc.), case counts, and treatment revenue.
8. **Bed Occupancy Analytics:** Occupied vs. Available Beds, Bed Occupancy Rate (`Occupied / Total * 100`), department utilization, active inpatient bed list.
9. **Dataset Management:** Upload `.csv` / `.xlsx` / `.xls`, validate required columns & date formats, detect missing values & duplicates, clean data, download cleaned CSV, or restore the 1,200-record sample dataset.
10. **Reports:** Export filtered **PDF**, multi-sheet **Excel**, filtered **CSV**, or **Print Dashboard**.
11. **Settings:** Configure Hospital Name, Total Beds, Currency Symbol, Admin Password, and inspect SQLite table row counts.

---

## 6. Verified Dashboard KPIs (Sample 1,200-Record Dataset)

Both the Flask Web Application and the Power BI Star Schema report matching baseline KPIs on `hospital_dataset.csv`:

| KPI Metric | Verified Value |
| :--- | :--- |
| **Total Unique Patients** | `651` |
| **Total Doctors** | `18` |
| **Total Departments** | `8` |
| **Total Admissions** | `1,200` |
| **Total Discharges** | `1,119` |
| **Total Hospital Revenue** | `₹63,386,361.41` |
| **Average Patient Age** | `43.2 yrs` |
| **Average Length of Stay** | `5.1 days` |
| **Bed Occupancy Rate** | `67.5%` (`81 / 120` beds) |

---

## 7. Database Schema (`database/hospital.db`)

- **`departments`**: `department_id` (PK), `department_name`
- **`doctors`**: `doctor_id` (PK), `doctor_name`, `department`, `department_id` (FK), `specialization`
- **`patients`**: `patient_id` (PK), `patient_name`, `age`, `gender`, `contact`, `address`
- **`admissions`**: `admission_id` (PK), `patient_id` (FK), `doctor_id` (FK), `department_id` (FK), `admission_date`, `discharge_date`, `diagnosis`, `billing_amount`, `bed_number`
- **`settings`**: `key` (PK), `value`

### Power BI Star Schema (`PowerBI_Dashboard/MedCare_BI_Enterprise.SemanticModel`)

- **Fact Table:** `Fact_Admissions` (`Admission_ID`, `Patient_ID`, `Doctor_ID`, `Department_ID`, `Disease_ID`, `Admission_Date`, `Discharge_Date`, `Length_of_Stay`, `LOS_Bucket`, `Admission_Status`, `Billing_Amount`, `Bed_Number`)
- **Dimension Tables (1:* Relationships):** `Dim_Patient`, `Dim_Doctor`, `Dim_Department` (`Bed_Capacity`), `Dim_Disease`, `Dim_Date` (active on `Admission_Date`, inactive on `Discharge_Date` via `USERELATIONSHIP`), plus standalone `Hospital_Capacity`
- **What-If Parameter Tables (`GENERATESERIES`):** `Param_Additional_Beds` (`-20` to `+50` beds) & `Param_Cost_Sensitivity` (`-15%` to `+25%`)
- **Interactive Report Architecture (`MedCare_BI_Enterprise.Report`):**
  - **8 Core ERP Pages (`1920x1080`):** Executive Overview, Patient Analytics, Department Analytics, Doctor Analytics, Revenue Analytics, Admissions & Discharges, Disease & Clinical, Bed Occupancy & Capacity
  - **2 Report Page Tooltips (`440x280`):** `Tooltip_Department`, `Tooltip_Doctor`
  - **1 Interactive Drill-Through Audit Page:** `DrillThrough_Clinical_Cases` (triggered by Department, Doctor, or Disease with Back button and patient-level case trace)
  - **Dynamic DAX Narratives, RAG Conditional Formatting & Bookmarked Reset:** Auto-updating insight callout banners across key pages, RAG table badges, `80%` threshold reference line, and bookmarked synced slicer reset (`BookmarkResetFilters`)

---

## 8. Project Folder Structure

```text
hospital-data-analytics/
├── app.py                     # Flask application & REST API routes
├── models.py                  # SQLAlchemy ORM models & SQLite sync manager
├── analytics.py               # Pandas/NumPy data cleaning, filtering & insights
├── reports.py                 # ReportLab PDF, Matplotlib/Seaborn charts & Excel/CSV export
├── generate_dataset.py        # 1,200-record realistic hospital dataset generator
├── open_browser.py            # /health readiness waiter & browser launcher
├── hospital_dataset.csv       # Generated sample dataset (1,200 records)
├── requirements.txt           # Python dependencies
├── INSTALL.bat                # Windows environment installer
├── START_PROJECT.bat          # Double-click launcher + browser opener
├── STOP_PROJECT.bat           # Clean server shutdown script
├── README.md                  # Project documentation
├── database/
│   └── hospital.db            # SQLite relational database
├── PowerBI_Dashboard/         # Independent Power BI Desktop BI project & Star Schema
│   ├── MedCare_BI_Enterprise.pbip
│   ├── MedCare_BI_Enterprise.Report/
│   ├── MedCare_BI_Enterprise.SemanticModel/
│   ├── backgrounds/           # 8 ERP (1920x1080), tooltip_bg (440x280), drillthrough_bg
│   ├── star_schema/           # Fact_Admissions & Dim_* normalized CSV tables
│   ├── DAX_Measures_Library.dax
│   ├── PowerQuery_Transformations.pq
│   ├── MedCare_BI_Theme.json
│   ├── generate_erp_backgrounds.py
│   ├── prepare_powerbi_data.py
│   ├── OPEN_POWERBI_DASHBOARD.bat
│   ├── POWERBI_SETUP_GUIDE.md
│   ├── PORTFOLIO_AND_VIVA_PACK.md
│   └── README.md
├── templates/                 # Jinja2 HTML templates (13 templates)
├── static/
│   ├── css/style.css          # Custom medical blue/teal responsive theme
│   ├── js/dashboard.js        # Chart.js rendering & dynamic filter engine
│   └── images/
└── exports/                   # Generated PDF, Excel & CSV exports
```
