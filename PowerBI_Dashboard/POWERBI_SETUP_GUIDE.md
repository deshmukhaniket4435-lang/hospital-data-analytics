# MedCare BI Enterprise — Power BI Setup & Deployment Guide

This guide explains how to open, refresh, customize, and export **`MedCare_BI_Enterprise.pbip`** in **Microsoft Power BI Desktop**.

---

## 1. Prerequisites
- **Microsoft Power BI Desktop** (March 2024 or newer recommended for full TMDL & `.pbip` support).
- **Python 3.10+** (only needed if regenerating `star_schema/` CSVs or `backgrounds/*.png` templates).
- Ensure **Power BI Project (`.pbip`)** preview feature is enabled (enabled by default in modern Power BI Desktop; otherwise check *File > Options and settings > Options > Preview features > Power BI Project (.pbip) save option*).

---

## 2. Opening `MedCare_BI_Enterprise.pbip`
1. Navigate to `hospital-data-analytics\PowerBI_Dashboard\`.
2. Either double-click **`OPEN_POWERBI_DASHBOARD.bat`** or double-click **`MedCare_BI_Enterprise.pbip`** directly.
3. Power BI Desktop will automatically load:
   - **`MedCare_BI_Enterprise.SemanticModel/`** (TMDL Star Schema: `Fact_Admissions`, `Dim_Date`, `Dim_Department`, `Dim_Doctor`, `Dim_Disease`, `Dim_Patient`, `Hospital_Capacity`, and `_Measures`).
   - **`MedCare_BI_Enterprise.Report/`** (all 8 ERP pages at `1920x1080`, `MedCare_BI_Theme.json`, 8 `backgrounds/page*.png` templates, synced global slicers, page navigation buttons, and the **Reset Filters** bookmark).

---

## 3. Verifying the CSV Data Source Path
By default, every table partition reads directly from:
```
D:\Field project 4\hospital-data-analytics\hospital_dataset.csv
```
(`Dim_Date` is generated purely in Power Query M using `List.Dates` with zero external file dependency.)

If you move this project to another drive or folder:
1. In Power BI Desktop, go to **Home > Transform data > Data source settings** and update the path to your local `hospital_dataset.csv`, or inspect [PowerQuery_Transformations.pq](file:///d:/Field%20project%204/hospital-data-analytics/PowerBI_Dashboard/PowerQuery_Transformations.pq).
2. Click **Home > Refresh** to reload all 1,200 admission records.

---

## 4. Verification Checklist (Dataset Benchmarks)
After refreshing, confirm that Page 1 (**Executive Overview**) matches the core operational dataset metrics:
- **Total Patients:** `651`
- **Total Doctors:** `18`
- **Total Departments:** `8`
- **Total Admissions:** `1,200`
- **Total Discharges:** `1,119` (`93.25%` completion rate)
- **Active Inpatients / Occupied Beds:** `81` of `120` (`67.5%` Occupancy Rate)
- **Hospital Revenue:** `₹6,33,86,361.41` (`₹6.34 Cr`)
- **Avg Patient Age:** `43.2 yrs`
- **Avg Length of Stay:** `5.1 days`

---

## 5. Applying Conditional Formatting & Saving as `.pbix`
The semantic model includes pre-built conditional formatting color measures inside `_Measures` (`08_Conditional_Formatting`):
- `CF Occupancy Color` (`>= 80%` Red `#E11D48`, `45%-79%` Teal `#0D9488`, `< 45%` Amber `#F59E0B`)
- `CF Capacity Badge Color` & `CF Utilization Status Color`
- `CF MoM Growth Color`

To export a standalone single-file deliverable:
1. Click **File > Save as**.
2. Change **Save as type** to **Power BI files (`*.pbix`)**.
3. Save as **`MedCare_BI_Enterprise.pbix`** inside `PowerBI_Dashboard/`.
4. Publish to Power BI Service if sharing with hospital leadership.
