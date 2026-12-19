"""
Report Generation Module (PDF with Matplotlib/Seaborn charts, Excel, and CSV)
"""

from datetime import datetime
import html
import os
import tempfile

os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "hospital_mpl_cache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


sns.set_theme(style="whitegrid")


def _safe_pdf_text(text: str) -> str:
    """Replace symbols unsupported by default ReportLab Type1 Helvetica fonts and escape XML."""
    if text is None:
        return ""
    cleaned = str(text).replace("₹", "INR ").replace("—", "-").replace("–", "-")
    return html.escape(cleaned, quote=False)


def _create_report_charts(analytics: dict, temp_dir: str) -> dict:
    """Render high-resolution Matplotlib/Seaborn charts for embedding into the PDF report."""
    chart_paths = {}

    # 1. Department-wise Patients & Revenue
    depts = analytics["departments"]["summary"]
    if depts:
        fig, ax = plt.subplots(figsize=(7.2, 3.3), dpi=160)
        dept_df = pd.DataFrame(depts)
        palette = sns.color_palette("crest", n_colors=len(dept_df))
        sns.barplot(
            data=dept_df,
            x="department",
            y="admissions",
            hue="department",
            palette=palette,
            legend=False,
            ax=ax,
        )
        ax.set_title("Department-wise Patient Admissions", fontsize=11, fontweight="bold", color="#0f3d5e")
        ax.set_xlabel("")
        ax.set_ylabel("Admissions")
        plt.xticks(rotation=25, ha="right", fontsize=8.5)
        plt.tight_layout()
        p1 = os.path.join(temp_dir, "dept_patients.png")
        fig.savefig(p1)
        plt.close(fig)
        chart_paths["dept"] = p1

    # 2. Monthly Revenue Trend
    rev = analytics["revenue"]
    if rev["monthly_labels"]:
        fig, ax = plt.subplots(figsize=(7.2, 3.1), dpi=160)
        x_vals = rev["monthly_labels"]
        y_vals = [v / 1000.0 for v in rev["monthly_values"]]
        ax.plot(x_vals, y_vals, marker="o", linewidth=2.4, color="#0d9488", markersize=5)
        ax.fill_between(range(len(x_vals)), y_vals, color="#0d9488", alpha=0.14)
        ax.set_title("Monthly Hospital Revenue Trend (in Thousands INR)", fontsize=11, fontweight="bold", color="#0f3d5e")
        ax.set_ylabel("Revenue (K INR)")
        plt.xticks(rotation=30, ha="right", fontsize=8)
        plt.tight_layout()
        p2 = os.path.join(temp_dir, "monthly_revenue.png")
        fig.savefig(p2)
        plt.close(fig)
        chart_paths["revenue"] = p2

    # 3. Disease Distribution
    dis = analytics["diseases"]["summary"][:8]
    if dis:
        fig, ax = plt.subplots(figsize=(7.2, 3.2), dpi=160)
        dis_df = pd.DataFrame(dis)
        sns.barplot(
            data=dis_df,
            y="diagnosis",
            x="admissions",
            hue="diagnosis",
            palette="Blues_r",
            legend=False,
            ax=ax,
        )
        ax.set_title("Top Diagnosed Diseases by Case Count", fontsize=11, fontweight="bold", color="#0f3d5e")
        ax.set_xlabel("Patient Admissions")
        ax.set_ylabel("")
        plt.tight_layout()
        p3 = os.path.join(temp_dir, "diseases.png")
        fig.savefig(p3)
        plt.close(fig)
        chart_paths["disease"] = p3

    # 4. Monthly Admissions vs Discharges
    adm = analytics["admissions"]
    if adm["monthly_labels"]:
        fig, ax = plt.subplots(figsize=(7.2, 3.1), dpi=160)
        ax.plot(adm["monthly_labels"], adm["monthly_admissions"], marker="o", label="Admissions", color="#0284c7", linewidth=2.2)
        ax.plot(adm["monthly_labels"], adm["monthly_discharges"], marker="s", label="Discharges", color="#14b8a6", linewidth=2.2)
        ax.set_title("Monthly Admissions vs Discharges", fontsize=11, fontweight="bold", color="#0f3d5e")
        ax.set_ylabel("Count")
        ax.legend(frameon=True)
        plt.xticks(rotation=30, ha="right", fontsize=8)
        plt.tight_layout()
        p4 = os.path.join(temp_dir, "admissions_discharges.png")
        fig.savefig(p4)
        plt.close(fig)
        chart_paths["admissions"] = p4

    return chart_paths


def generate_pdf_report(
    analytics: dict,
    filters: dict,
    hospital_name: str,
    output_path: str,
) -> str:
    """Build a multi-section executive PDF analytics report using ReportLab and Matplotlib."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#0f3d5e"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#0284c7"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=5,
    )

    kpis = analytics["kpis"]
    bed = analytics["bed_occupancy"]

    active_filter_parts = [
        f"{k.replace('_', ' ').title()}: {v}"
        for k, v in (filters or {}).items()
        if v and str(v).lower() != "all"
    ]
    filter_summary = ", ".join(active_filter_parts) if active_filter_parts else "None (Full Dataset)"

    with tempfile.TemporaryDirectory() as tmp_dir:
        chart_paths = _create_report_charts(analytics, tmp_dir)

        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36,
        )
        story = []

        # Header
        story.append(Paragraph("Hospital Data Analytics Dashboard - Executive Report", title_style))
        story.append(
            Paragraph(
                _safe_pdf_text(
                    f"Facility: {hospital_name} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Active Filters: {filter_summary}"
                ),
                subtitle_style,
            )
        )

        # KPI Summary Table
        story.append(Paragraph("1. Key Performance Indicators (KPIs)", section_style))
        kpi_table_data = [
            ["Metric", "Value", "Metric", "Value"],
            ["Total Unique Patients", f"{kpis['total_patients']:,}", "Total Admissions", f"{kpis['total_admissions']:,}"],
            ["Total Doctors", f"{kpis['total_doctors']:,}", "Total Discharges", f"{kpis['total_discharges']:,}"],
            ["Total Departments", f"{kpis['total_departments']:,}", "Average Patient Age", f"{kpis['avg_age']} yrs"],
            ["Total Hospital Revenue", f"INR {kpis['total_revenue']:,.2f}", "Average Length of Stay", f"{kpis['avg_los']} days"],
            ["Average Billing Amount", f"INR {kpis['avg_billing']:,.2f}", "Bed Occupancy Rate", f"{bed['occupancy_rate']}% ({bed['occupied_beds']}/{bed['total_beds']})"],
        ]
        kpi_tbl = Table(kpi_table_data, colWidths=[1.75 * inch, 1.85 * inch, 1.75 * inch, 1.85 * inch])
        kpi_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f3d5e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8fafc"), colors.white]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ])
        )
        story.append(kpi_tbl)
        story.append(Spacer(1, 10))

        # AI Insights Summary
        story.append(Paragraph("2. Automated Analytics Insights", section_style))
        for ins in analytics.get("insights", []):
            cat_txt = _safe_pdf_text(ins.get("category", ""))
            title_txt = _safe_pdf_text(ins.get("title", ""))
            detail_txt = _safe_pdf_text(ins.get("detail", ""))
            story.append(
                Paragraph(
                    f"<b>[{cat_txt}] {title_txt}:</b> {detail_txt}",
                    body_style,
                )
            )

        # Department Analysis
        story.append(Paragraph("3. Department Performance Analysis", section_style))
        if "dept" in chart_paths:
            story.append(Image(chart_paths["dept"], width=6.8 * inch, height=3.1 * inch))
            story.append(Spacer(1, 6))

        dept_rows = [["Department", "Patients", "Admissions", "Revenue (INR)", "Avg Stay"]]
        for d in analytics["departments"]["summary"]:
            dept_rows.append([
                _safe_pdf_text(d["department"]),
                f"{d['patients']:,}",
                f"{d['admissions']:,}",
                f"{d['revenue']:,.2f}",
                f"{d['avg_los']} d",
            ])
        dept_tbl = Table(dept_rows, colWidths=[1.8 * inch, 1.1 * inch, 1.1 * inch, 2.0 * inch, 1.1 * inch])
        dept_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0284c7")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8fafc"), colors.white]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ])
        )
        story.append(dept_tbl)

        story.append(PageBreak())

        # Revenue & Admission Analysis
        story.append(Paragraph("4. Revenue & Admission Trends", section_style))
        if "revenue" in chart_paths:
            story.append(Image(chart_paths["revenue"], width=6.8 * inch, height=2.9 * inch))
            story.append(Spacer(1, 6))
        if "admissions" in chart_paths:
            story.append(Image(chart_paths["admissions"], width=6.8 * inch, height=2.9 * inch))
            story.append(Spacer(1, 8))

        # Disease Analysis
        story.append(Paragraph("5. Disease & Diagnosis Analysis", section_style))
        if "disease" in chart_paths:
            story.append(Image(chart_paths["disease"], width=6.8 * inch, height=3.0 * inch))
            story.append(Spacer(1, 6))

        dis_rows = [["Diagnosis", "Patients", "Cases", "Revenue (INR)", "Primary Dept"]]
        for d in analytics["diseases"]["summary"][:12]:
            dis_rows.append([
                _safe_pdf_text(d["diagnosis"]),
                f"{d['patients']:,}",
                f"{d['admissions']:,}",
                f"{d['revenue']:,.2f}",
                _safe_pdf_text(d["top_department"]),
            ])
        dis_tbl = Table(dis_rows, colWidths=[1.6 * inch, 1.0 * inch, 1.0 * inch, 1.9 * inch, 1.6 * inch])
        dis_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d9488")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f0fdfa"), colors.white]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ])
        )
        story.append(dis_tbl)

        doc.build(story)

    return output_path


def generate_excel_report(df: pd.DataFrame, analytics: dict, output_path: str) -> str:
    """Export multi-sheet Hospital Analytics workbook to Excel (.xlsx)."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    kpis = analytics["kpis"]
    bed = analytics["bed_occupancy"]

    summary_rows = [
        {"Metric": "Total Patients", "Value": kpis["total_patients"]},
        {"Metric": "Total Doctors", "Value": kpis["total_doctors"]},
        {"Metric": "Total Departments", "Value": kpis["total_departments"]},
        {"Metric": "Total Admissions", "Value": kpis["total_admissions"]},
        {"Metric": "Total Discharges", "Value": kpis["total_discharges"]},
        {"Metric": "Total Revenue", "Value": kpis["total_revenue"]},
        {"Metric": "Average Billing Amount", "Value": kpis["avg_billing"]},
        {"Metric": "Average Patient Age", "Value": kpis["avg_age"]},
        {"Metric": "Average Length of Stay (Days)", "Value": kpis["avg_los"]},
        {"Metric": "Total Beds", "Value": bed["total_beds"]},
        {"Metric": "Occupied Beds", "Value": bed["occupied_beds"]},
        {"Metric": "Available Beds", "Value": bed["available_beds"]},
        {"Metric": "Bed Occupancy Rate (%)", "Value": bed["occupancy_rate"]},
    ]

    export_df = df.copy()
    for col in ["Admission_Date", "Discharge_Date"]:
        if col in export_df.columns:
            export_df[col] = pd.to_datetime(export_df[col]).dt.strftime("%Y-%m-%d")

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="Executive Summary", index=False)
        pd.DataFrame(analytics["departments"]["summary"]).to_excel(writer, sheet_name="Department Analysis", index=False)
        pd.DataFrame(analytics["doctors"]["summary"]).to_excel(writer, sheet_name="Doctor Analysis", index=False)
        pd.DataFrame(analytics["diseases"]["summary"]).to_excel(writer, sheet_name="Disease Analysis", index=False)
        pd.DataFrame(analytics["insights"]).to_excel(writer, sheet_name="AI Insights", index=False)
        export_df.to_excel(writer, sheet_name="Filtered Records", index=False)

    return output_path


def generate_csv_export(df: pd.DataFrame, output_path: str) -> str:
    """Export DataFrame cleanly to CSV."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    export_df = df.copy()
    for col in ["Admission_Date", "Discharge_Date"]:
        if col in export_df.columns:
            export_df[col] = pd.to_datetime(export_df[col]).dt.strftime("%Y-%m-%d")
    core_cols = [
        c for c in [
            "Patient_ID", "Patient_Name", "Age", "Gender", "Doctor",
            "Department", "Admission_Date", "Discharge_Date",
            "Diagnosis", "Billing_Amount", "Bed_Number", "Length_of_Stay"
        ] if c in export_df.columns
    ]
    export_df[core_cols].to_csv(output_path, index=False)
    return output_path
