# MedCare BI Enterprise — Portfolio, Academic Report & Viva Walkthrough Pack

> **Project:** Hospital Data Analytics Web App & 8-Page Enterprise Power BI Suite  
> **Source Dataset:** `hospital_dataset.csv` (`1,200` Clinical Admissions | `2025-12-09` to `2026-12-20`)  
> **Report Brand:** MedCare BI | Enterprise Healthcare ERP Analytics  

---

## 1. Star Schema Data Model Architecture (`MedCare_BI_Enterprise.SemanticModel`)

The semantic model normalizes the flat operational CSV into a clean **Kimball Star Schema** in TMDL format, plus two disconnected `GENERATESERIES` What-If parameter tables for scenario modeling:

```mermaid
erDiagram
    Fact_Admissions ||--o{ Dim_Patient : "Patient_ID (Many:1)"
    Fact_Admissions ||--o{ Dim_Doctor : "Doctor_ID (Many:1)"
    Fact_Admissions ||--o{ Dim_Department : "Department_ID (Many:1)"
    Fact_Admissions ||--o{ Dim_Disease : "Disease_ID (Many:1)"
    Fact_Admissions ||--o{ Dim_Date : "Admission_Date (Active 1:*)"
    Fact_Admissions ||..o{ Dim_Date : "Discharge_Date (Inactive 1:*)"

    Fact_Admissions {
        string Admission_ID PK
        string Patient_ID FK
        string Doctor_ID FK
        string Department_ID FK
        string Disease_ID FK
        date Admission_Date FK
        date Discharge_Date FK
        int Length_of_Stay
        string LOS_Bucket
        string Admission_Status
        double Billing_Amount
        string Bed_Number
    }
    Dim_Patient {
        string Patient_ID PK
        string Patient_Name
        int Age
        string Gender
        string Age_Group
        int Admission_Count
        string Patient_Loyalty
    }
    Dim_Doctor {
        string Doctor_ID PK
        string Doctor_Name
        string Department_Name
        string Specialization
    }
    Dim_Department {
        string Department_ID PK
        string Department_Name
        int Bed_Capacity
    }
    Dim_Disease {
        string Disease_ID PK
        string Disease_Name
        string Primary_Department
        string Clinical_Category
    }
    Dim_Date {
        date Date PK
        int Year
        string Quarter
        string Month_Year
        string Weekday
        string Is_Weekend
    }
    Hospital_Capacity {
        string Hospital_Name
        int Total_Beds
        date Snapshot_Date
        double Target_Occupancy_Pct
    }
    Param_Additional_Beds {
        int Value "-20 to +50 Beds"
    }
    Param_Cost_Sensitivity {
        int Value "-15% to +25%"
    }
```

### Why This Model Performs Cleanly in Power BI
- **Single-Direction Star Filtering:** All dimension-to-fact relationships are strict `1:*` single-direction (`Dim_* -> Fact_Admissions`), preventing ambiguous filter propagation.
- **Role-Playing Date Dimension:** `Dim_Date[Date]` joins actively on `Admission_Date` and inactively on `Discharge_Date`, activated dynamically inside DAX via `USERELATIONSHIP( Fact_Admissions[Discharge_Date], Dim_Date[Date] )`.
- **Disconnected Parameter Tables:** `Param_Additional_Beds` (`-20` to `+50`) and `Param_Cost_Sensitivity` (`-15%` to `+25%`) enable real-time ward capacity and tariff simulations without touching underlying fact rows.

---

## 2. Verified Baseline KPIs & Clinical/Financial Insights

All figures below are verified directly against `hospital_dataset.csv` and `analytics.py`:

| Metric | Verified Value | Clinical / Business Meaning |
| :--- | :--- | :--- |
| **Total Unique Patients** | `651` | Distinct patients served across the active calendar span |
| **Total Admissions** | `1,200` | Multi-visit utilization indicates repeat chronic-care follow-up |
| **Total Discharges** | `1,119` | `93.25%` completed discharge ratio (`81` active inpatients on snapshot `2026-12-08`) |
| **Total Doctors / Departments** | `18` / `8` | Average physician caseload of `66.7` admissions (`1,200 / 18`) |
| **Hospital Revenue** | `₹6,33,86,361.41` (`₹6.34 Cr`) | Average billing of `₹52,821.97` per admission |
| **Average Patient Age** | `43.2 yrs` | Balanced adult-to-senior inpatient risk cohort |
| **Average Length of Stay (LOS)** | `5.1 days` (`5.08` exact) | Primary driver of bed turnover efficiency |
| **Current Bed Occupancy Rate** | `67.5%` (`81 / 120` beds) | Safely below the `80.0%` hospital bottleneck threshold (`39` beds free) |

### Key Analytical Takeaways for Viva / Executive Presentation
1. **Top Revenue Specialties:** **Oncology** leads billing at `₹2,02,42,242.27` across `134` admissions (driven by **Cancer**, the highest average treatment cost diagnosis at `₹1,73,640.11` per stay), followed by **Cardiology** (`₹1,31,01,768.59` across hospital-high `194` admissions) and **Orthopedics** (`₹94,34,465.23`, `167` admissions).
2. **Primary Clinical Demand:** **Hypertension** (`229` cases) and **Diabetes** (`148` cases) represent the largest inpatient intake volume, ahead of **Pneumonia** (`142`), **Heart Disease** (`129`), and **Asthma** (`115`).
3. **Top Physician Contributors:** **Dr. Siddharth Banerjee** (`₹1,02,09,012.73`, `70` cases) and **Dr. Sunita Verma** (`₹1,00,33,229.54`, `64` cases) anchor high-value specialist revenue, while **Dr. Meenakshi Iyer** handles high clinical throughput (`74` admissions, `₹52,27,589.00`).
4. **Peak Seasonality:** Peak monthly billing occurred in **Apr 2026** (`₹60,56,933.71`), with peak intake volume observed on **Tuesday** and **Sunday** (`190` admissions each).

---

## 3. Dual-Stack Architecture Comparison: Flask Web App vs. Power BI Suite

| Capability | Flask + Chart.js Web Application | Power BI Enterprise Suite (`.pbip` / `.pbix`) |
| :--- | :--- | :--- |
| **Primary Audience** | Hospital admins, ward staff, live dataset curation | Executive leadership, finance/capacity planners |
| **Data Pipeline** | Python (`analytics.py`, `models.py`) -> SQLite `hospital.db` | Power Query M -> TMDL Star Schema (`Fact_Admissions` + `Dim_*`) |
| **Calculation Engine** | Vectorized Pandas & NumPy REST API endpoints | In-memory VertiPaq engine + categorized DAX (`_Measures.tmdl`) |
| **Self-Service Filtering** | Global web filter bar + instant dynamic JSON updates | Synced 6-slicer ERP header + `BookmarkResetFilters` |
| **Deep-Dive Interactivity** | Multi-page operational views + PDF/Excel/CSV export | Report Page Tooltips (`440x280`), `DrillThrough_Clinical_Cases`, Decomposition Tree |
| **Scenario Planning** | Live dataset upload, validation, and data cleaning | Disconnected What-If sliders (`Param_Additional_Beds`, `Param_Cost_Sensitivity`) |

---

## 4. 5-Minute Live Demo & Viva Walkthrough Script

- **Minute 0:00 – 1:00 | Architecture & Data Integrity (`START_PROJECT.bat` -> Flask Web App)**
  - Show the live MedCare Hospital Analytics web portal and `Reports` page linking SQLite + `hospital_dataset.csv` with the 8-page BI suite.
  - Point out identical verified KPIs (`651` patients, `1,200` cases, `₹6.34 Cr`, `67.5%` occupancy) across both platforms.
- **Minute 1:00 – 2:00 | Page 1 (`Executive Overview`) & Global ERP Shell**
  - Open `MedCare_BI_Enterprise.pbip` in Power BI Desktop (`OPEN_POWERBI_DASHBOARD.bat`).
  - Demonstrate the fixed `#0F3D3E` left navigation rail, the `Executive Smart Narrative` insight banner updating live, and Indian Rupee formatting (`₹ Cr / L`).
  - Hover over a department bar (`Cardiology` or `Oncology`) to trigger the `Tooltip_Department` custom `440x280` card.
- **Minute 2:00 – 3:00 | Pages 2–4 (`Patient`, `Department`, `Doctor Analytics`)**
  - Show the RAG conditional formatting badges on `Bed Occupancy Rate` (Page 3) and `Doctor Utilization Status` (Page 4), plus the `Tooltip_Doctor` hover card.
  - Right-click any **Department**, **Doctor**, or **Disease** bar -> **Drill through -> `DrillThrough_Clinical_Cases`** to inspect individual `ADM-xxxxx` records, billing amounts, and return via **Back to Report**.
- **Minute 3:00 – 4:15 | Pages 5–7 (`Revenue`, `Admissions & Discharges`, `Clinical`)**
  - On **Page 5**, adjust the **What-If Cost Sensitivity (%)** slider (`-15%` to `+25%`) and point out real-time updates to `Projected Revenue (Cr/L)` and `Revenue Smart Narrative`.
  - On **Page 6**, show the dual-date-relationship Admissions vs. Discharges flow (`USERELATIONSHIP`) alongside Peak Intake Day and Weekday/Weekend split cards.
  - On **Page 7**, interactively expand one branch of the **Clinical Decomposition Tree** (`Department -> Disease -> Age Group`).
- **Minute 4:15 – 5:00 | Page 8 (`Bed Occupancy & Capacity`) & Bookmark Reset**
  - Point out the `80% Threshold` dashed reference line on Departmental Bed Occupancy % and adjust **What-If: Add / Remove Beds** (`-20` to `+50`) to simulate how adding beds lowers `Simulated Occupancy Rate`.
  - Click **Reset Filters** in the top-right header (`BookmarkResetFilters`) to clear all synced slicers and return cleanly to baseline KPIs.
