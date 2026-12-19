"""
Hospital Data Analytics Dashboard - Main Flask Application
"""

import atexit
from datetime import datetime
from functools import wraps
import os
import traceback

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
import pandas as pd
from sqlalchemy.exc import SQLAlchemyError

from analytics import (
    apply_filters,
    clean_dataframe,
    compute_analytics,
    compute_detailed_breakdown,
    get_filter_options,
    validate_and_inspect_dataframe,
)
from generate_dataset import generate_hospital_dataset
from models import DatabaseManager
from reports import generate_csv_export, generate_excel_report, generate_pdf_report


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "hospital.db")
PID_PATH = os.path.join(BASE_DIR, "database", ".server.pid")
DEFAULT_CSV_PATH = os.path.join(BASE_DIR, "hospital_dataset.csv")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")
STAGED_CSV_PATH = os.path.join(EXPORTS_DIR, "_staged_upload.csv")
CLEANED_CSV_PATH = os.path.join(EXPORTS_DIR, "cleaned_hospital_dataset.csv")

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)
app.secret_key = os.environ.get("HOSPITAL_APP_SECRET", "hospital-analytics-secret-key-2026")
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB max upload

os.makedirs(EXPORTS_DIR, exist_ok=True)
db_manager = DatabaseManager(DB_PATH)


def _read_csv_with_fallback(file_or_path) -> pd.DataFrame:
    """Read CSV safely supporting UTF-8 BOM and Latin-1 fallback."""
    try:
        return pd.read_csv(file_or_path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        if hasattr(file_or_path, "seek"):
            file_or_path.seek(0)
        return pd.read_csv(file_or_path, encoding="latin1")


def ensure_initial_data():
    """Ensure sample CSV exists and SQLite database is populated on first run."""
    if not os.path.exists(DEFAULT_CSV_PATH):
        generate_hospital_dataset(output_path=DEFAULT_CSV_PATH, num_records=1200)

    if not db_manager.has_admissions():
        raw_df = _read_csv_with_fallback(DEFAULT_CSV_PATH)
        cleaned_df, _ = clean_dataframe(raw_df)
        db_manager.sync_dataframe_to_db(cleaned_df)


ensure_initial_data()


def login_required(view_func):
    """Protect dashboard pages and API endpoints with session authentication."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required. Please log in."}), 401
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped


@app.context_processor
def inject_globals():
    """Inject hospital settings and active page helper into all Jinja templates."""
    try:
        settings = db_manager.get_settings()
    except Exception:
        settings = DatabaseManager.DEFAULT_SETTINGS
    return {
        "app_settings": settings,
        "current_user": session.get("username", "admin"),
    }


def _extract_filters_from_request() -> dict:
    return {
        "start_date": request.args.get("start_date", "").strip(),
        "end_date": request.args.get("end_date", "").strip(),
        "gender": request.args.get("gender", "all").strip(),
        "department": request.args.get("department", "all").strip(),
        "doctor": request.args.get("doctor", "all").strip(),
        "disease": request.args.get("disease", "all").strip(),
        "age_group": request.args.get("age_group", "all").strip(),
        "month": request.args.get("month", "all").strip(),
    }


def _load_active_dataframe() -> pd.DataFrame:
    """Load the active dataset from SQLite, returning an empty DataFrame on missing data."""
    try:
        return db_manager.load_joined_dataframe()
    except SQLAlchemyError as exc:
        raise RuntimeError(f"Database connection error: {exc}") from exc


# ==================== AUTHENTICATION ====================

@app.route("/health")
def health_check():
    """Health check endpoint used by startup script to verify server readiness."""
    return jsonify({"status": "ok", "app": "hospital-data-analytics"}), 200


@app.route("/")
def index():
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        settings = db_manager.get_settings()
        valid_user = settings.get("admin_username", "admin")
        valid_pass = settings.get("admin_password", "admin123")

        if username == valid_user and password == valid_pass:
            session["logged_in"] = True
            session["username"] = username
            return redirect(url_for("dashboard"))
        error = "Invalid username or password. Demo credentials: admin / admin123"

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out safely.", "info")
    return redirect(url_for("login"))


# ==================== PAGE ROUTES ====================

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", active_page="dashboard", page_title="Main Dashboard")


@app.route("/patients")
@login_required
def patients():
    return render_template("patients.html", active_page="patients", page_title="Patient Analytics")


@app.route("/departments")
@login_required
def departments():
    return render_template("departments.html", active_page="departments", page_title="Department Analytics")


@app.route("/doctors")
@login_required
def doctors():
    return render_template("doctors.html", active_page="doctors", page_title="Doctor Analytics")


@app.route("/revenue")
@login_required
def revenue():
    return render_template("revenue.html", active_page="revenue", page_title="Revenue Analytics")


@app.route("/admissions")
@login_required
def admissions():
    return render_template("admissions.html", active_page="admissions", page_title="Admission & Discharge Analytics")


@app.route("/diseases")
@login_required
def diseases():
    return render_template("diseases.html", active_page="diseases", page_title="Disease Analytics")


@app.route("/bed-occupancy")
@login_required
def bed_occupancy():
    return render_template("bed_occupancy.html", active_page="bed_occupancy", page_title="Bed Occupancy Analytics")


@app.route("/dataset")
@login_required
def dataset():
    return render_template("dataset.html", active_page="dataset", page_title="Dataset Management")


@app.route("/reports")
@login_required
def reports():
    return render_template("reports.html", active_page="reports", page_title="Reports & Exports")


@app.route("/settings")
@login_required
def settings_page():
    counts = db_manager.get_table_counts()
    return render_template("settings.html", active_page="settings", page_title="Settings", table_counts=counts)


# ==================== ANALYTICS API ====================

@app.route("/api/analytics")
@login_required
def api_analytics():
    try:
        full_df = _load_active_dataframe()
        if full_df.empty:
            return jsonify({
                "status": "error",
                "message": "No dataset is currently loaded in the database. Please upload a CSV/Excel file or restore the sample dataset.",
            }), 404

        settings = db_manager.get_settings()
        total_beds = int(settings.get("total_beds", 120))
        filters = _extract_filters_from_request()
        filtered_df = apply_filters(full_df, filters)

        analytics_data = compute_analytics(filtered_df, total_beds=total_beds)
        filter_options = get_filter_options(full_df)

        non_gender_df = apply_filters(full_df, {**filters, "gender": "all"})
        ng_unique = non_gender_df.drop_duplicates(subset=["Patient_ID"]) if not non_gender_df.empty else non_gender_df
        ng_gender_counts = ng_unique["Gender"].value_counts() if not ng_unique.empty else pd.Series(dtype=int)
        gender_baseline = {
            "total_patients": int(len(ng_unique)),
            "labels": ng_gender_counts.index.tolist(),
            "counts": [int(v) for v in ng_gender_counts.values],
        }

        return jsonify({
            "status": "ok",
            "analytics": analytics_data,
            "gender_baseline": gender_baseline,
            "filter_options": filter_options,
            "settings": {
                "hospital_name": settings.get("hospital_name", "MedCare Analytics Hospital"),
                "currency_symbol": settings.get("currency_symbol", "₹"),
                "total_beds": total_beds,
            },
        })
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"status": "error", "message": f"Failed to compute analytics: {exc}"}), 500


@app.route("/api/patient-breakdown")
@login_required
def api_patient_breakdown():
    try:
        full_df = _load_active_dataframe()
        if full_df.empty:
            return jsonify({"status": "error", "message": "No dataset loaded."}), 404

        filters = _extract_filters_from_request()
        filtered_df = apply_filters(full_df, filters)

        search = request.args.get("search", "").strip()
        sort_by = request.args.get("sort_by", "admission_date").strip()
        sort_dir = request.args.get("sort_dir", "desc").strip()
        view_mode = request.args.get("view_mode", "patients").strip()
        try:
            page = int(request.args.get("page", 1))
            per_page = int(request.args.get("per_page", 15))
        except ValueError:
            page, per_page = 1, 15

        breakdown = compute_detailed_breakdown(
            full_df=full_df,
            filtered_df=filtered_df,
            search=search,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            per_page=per_page,
            view_mode=view_mode,
        )
        settings = db_manager.get_settings()
        return jsonify({
            "status": "ok",
            "applied_filters": filters,
            "currency_symbol": settings.get("currency_symbol", "₹"),
            **breakdown,
        })
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"status": "error", "message": f"Failed to load patient breakdown: {exc}"}), 500


# ==================== DATASET MANAGEMENT API ====================

@app.route("/api/dataset/status")
@login_required
def api_dataset_status():
    try:
        active_df = _load_active_dataframe()
        core_cols = [
            c for c in [
                "Patient_ID", "Patient_Name", "Age", "Gender", "Doctor",
                "Department", "Admission_Date", "Discharge_Date",
                "Diagnosis", "Billing_Amount", "Bed_Number"
            ] if c in active_df.columns
        ]
        display_df = active_df[core_cols].copy()
        for col in ["Admission_Date", "Discharge_Date"]:
            if col in display_df.columns:
                display_df[col] = pd.to_datetime(display_df[col]).dt.strftime("%Y-%m-%d")

        inspection = validate_and_inspect_dataframe(display_df)
        return jsonify({
            "status": "ok",
            "source": "Active SQLite Database",
            "inspection": inspection,
            "has_staged": os.path.exists(STAGED_CSV_PATH),
        })
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/api/dataset/upload", methods=["POST"])
@login_required
def api_dataset_upload():
    if "file" not in request.files:
        return jsonify({"status": "error", "message": "No file part found in request."}), 400

    uploaded_file = request.files["file"]
    if not uploaded_file or uploaded_file.filename == "":
        return jsonify({"status": "error", "message": "Please select a CSV or Excel file to upload."}), 400

    filename = uploaded_file.filename
    _, ext = os.path.splitext(filename.lower())
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({
            "status": "error",
            "message": f"Invalid file type '{ext}'. Supported formats: .csv, .xlsx, .xls",
        }), 400

    try:
        if ext == ".csv":
            raw_df = _read_csv_with_fallback(uploaded_file)
        else:
            raw_df = pd.read_excel(uploaded_file)
    except Exception as exc:
        return jsonify({
            "status": "error",
            "message": f"Could not parse '{filename}': {exc}. Ensure the file is a valid CSV or Excel spreadsheet.",
        }), 400

    inspection = validate_and_inspect_dataframe(raw_df)
    if not inspection["valid"]:
        return jsonify({
            "status": "error",
            "message": " | ".join(inspection["errors"]),
            "inspection": inspection,
        }), 400

    # Save staged dataset for inspection & cleaning
    raw_df.columns = [str(c).strip() for c in raw_df.columns]
    raw_df.to_csv(STAGED_CSV_PATH, index=False)

    auto_clean = request.form.get("auto_clean", "false").lower() == "true"
    if auto_clean or (
        inspection["stats"]["missing_values"] == 0
        and inspection["stats"]["duplicate_records"] == 0
        and len(inspection["warnings"]) == 0
    ):
        try:
            cleaned_df, clean_report = clean_dataframe(raw_df)
            db_manager.sync_dataframe_to_db(cleaned_df)
            generate_csv_export(cleaned_df, CLEANED_CSV_PATH)
            if os.path.exists(STAGED_CSV_PATH):
                os.remove(STAGED_CSV_PATH)
            return jsonify({
                "status": "activated",
                "message": f"Dataset '{filename}' validated, processed ({clean_report['final_rows']} records), and loaded into the dashboard!",
                "inspection": validate_and_inspect_dataframe(cleaned_df),
                "clean_report": clean_report,
            })
        except Exception as exc:
            return jsonify({"status": "error", "message": f"Error processing dataset: {exc}"}), 400

    return jsonify({
        "status": "staged",
        "message": (
            f"Uploaded '{filename}' ({inspection['stats']['rows']} rows). "
            "Review detected warnings/missing values/duplicates and click 'Clean & Load Dataset'."
        ),
        "inspection": inspection,
    })


@app.route("/api/dataset/clean", methods=["POST"])
@login_required
def api_dataset_clean():
    try:
        if os.path.exists(STAGED_CSV_PATH):
            raw_df = _read_csv_with_fallback(STAGED_CSV_PATH)
        else:
            raw_df = _load_active_dataframe()

        if raw_df.empty:
            return jsonify({"status": "error", "message": "No dataset available to clean."}), 400

        cleaned_df, clean_report = clean_dataframe(raw_df)
        db_manager.sync_dataframe_to_db(cleaned_df)
        generate_csv_export(cleaned_df, CLEANED_CSV_PATH)

        if os.path.exists(STAGED_CSV_PATH):
            os.remove(STAGED_CSV_PATH)

        post_df = _load_active_dataframe()
        core_cols = [
            c for c in [
                "Patient_ID", "Patient_Name", "Age", "Gender", "Doctor",
                "Department", "Admission_Date", "Discharge_Date",
                "Diagnosis", "Billing_Amount", "Bed_Number"
            ] if c in post_df.columns
        ]
        display_df = post_df[core_cols].copy()
        for col in ["Admission_Date", "Discharge_Date"]:
            display_df[col] = pd.to_datetime(display_df[col]).dt.strftime("%Y-%m-%d")

        return jsonify({
            "status": "ok",
            "message": (
                f"Dataset cleaned successfully! Removed {clean_report['duplicates_removed']} duplicate(s), "
                f"fixed missing values, and loaded {clean_report['final_rows']} records into SQLite."
            ),
            "clean_report": clean_report,
            "inspection": validate_and_inspect_dataframe(display_df),
        })
    except Exception as exc:
        return jsonify({"status": "error", "message": f"Cleaning failed: {exc}"}), 400


@app.route("/api/dataset/download-cleaned")
@login_required
def api_download_cleaned():
    try:
        active_df = _load_active_dataframe()
        if active_df.empty:
            return jsonify({"status": "error", "message": "No dataset available to download."}), 404
        generate_csv_export(active_df, CLEANED_CSV_PATH)
        return send_file(
            CLEANED_CSV_PATH,
            as_attachment=True,
            download_name="cleaned_hospital_dataset.csv",
            mimetype="text/csv",
        )
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/api/dataset/reset-sample", methods=["POST"])
@login_required
def api_reset_sample():
    try:
        if os.path.exists(STAGED_CSV_PATH):
            os.remove(STAGED_CSV_PATH)
        df = generate_hospital_dataset(output_path=DEFAULT_CSV_PATH, num_records=1200)
        cleaned_df, _ = clean_dataframe(df)
        db_manager.sync_dataframe_to_db(cleaned_df)
        return jsonify({
            "status": "ok",
            "message": f"Sample dataset restored successfully ({len(cleaned_df)} records loaded into SQLite).",
        })
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


# ==================== REPORT EXPORTS ====================

@app.route("/api/reports/pdf")
@login_required
def api_export_pdf():
    try:
        full_df = _load_active_dataframe()
        filters = _extract_filters_from_request()
        filtered_df = apply_filters(full_df, filters)
        if filtered_df.empty:
            return jsonify({"status": "error", "message": "Cannot export report: 0 records match current filters."}), 400

        settings = db_manager.get_settings()
        total_beds = int(settings.get("total_beds", 120))
        hospital_name = settings.get("hospital_name", "MedCare Analytics Hospital")
        analytics_data = compute_analytics(filtered_df, total_beds=total_beds)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        pdf_path = os.path.join(EXPORTS_DIR, f"Hospital_Analytics_Report_{stamp}.pdf")
        generate_pdf_report(analytics_data, filters, hospital_name, pdf_path)

        return send_file(
            pdf_path,
            as_attachment=True,
            download_name=f"Hospital_Analytics_Report_{stamp}.pdf",
            mimetype="application/pdf",
        )
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"status": "error", "message": f"PDF export failed: {exc}"}), 500


@app.route("/api/reports/excel")
@login_required
def api_export_excel():
    try:
        full_df = _load_active_dataframe()
        filters = _extract_filters_from_request()
        filtered_df = apply_filters(full_df, filters)
        if filtered_df.empty:
            return jsonify({"status": "error", "message": "Cannot export Excel: 0 records match current filters."}), 400

        settings = db_manager.get_settings()
        total_beds = int(settings.get("total_beds", 120))
        analytics_data = compute_analytics(filtered_df, total_beds=total_beds)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        xlsx_path = os.path.join(EXPORTS_DIR, f"Hospital_Analytics_Report_{stamp}.xlsx")
        generate_excel_report(filtered_df, analytics_data, xlsx_path)

        return send_file(
            xlsx_path,
            as_attachment=True,
            download_name=f"Hospital_Analytics_Report_{stamp}.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"status": "error", "message": f"Excel export failed: {exc}"}), 500


@app.route("/api/reports/csv")
@login_required
def api_export_csv():
    try:
        full_df = _load_active_dataframe()
        filters = _extract_filters_from_request()
        filtered_df = apply_filters(full_df, filters)

        search = request.args.get("search", "").strip().lower()
        if search and not filtered_df.empty:
            mask = (
                filtered_df["Patient_ID"].astype(str).str.lower().str.contains(search, na=False)
                | filtered_df["Patient_Name"].astype(str).str.lower().str.contains(search, na=False)
                | filtered_df["Doctor"].astype(str).str.lower().str.contains(search, na=False)
                | filtered_df["Department"].astype(str).str.lower().str.contains(search, na=False)
                | filtered_df["Diagnosis"].astype(str).str.lower().str.contains(search, na=False)
            )
            filtered_df = filtered_df[mask]

        view_mode = request.args.get("view_mode", "all").strip().lower()
        if view_mode == "patients" and not filtered_df.empty:
            filtered_df = (
                filtered_df.sort_values(by=["Admission_Date", "Admission_ID"], ascending=[False, False])
                .drop_duplicates(subset=["Patient_ID"], keep="first")
            )

        if filtered_df.empty:
            return jsonify({"status": "error", "message": "Cannot export CSV: 0 records match current filters."}), 400

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = os.path.join(EXPORTS_DIR, f"Filtered_Hospital_Data_{stamp}.csv")
        generate_csv_export(filtered_df, csv_path)

        return send_file(
            csv_path,
            as_attachment=True,
            download_name=f"Filtered_Hospital_Data_{stamp}.csv",
            mimetype="text/csv",
        )
    except Exception as exc:
        return jsonify({"status": "error", "message": f"CSV export failed: {exc}"}), 500


# ==================== RECORDS & MANAGEMENT API ====================

@app.route("/api/records", methods=["GET", "POST"])
@login_required
def api_records():
    if request.method == "GET":
        try:
            df = _load_active_dataframe()
            if df.empty:
                return jsonify({"status": "ok", "total": 0, "records": []})

            search = request.args.get("search", "").strip().lower()
            if search:
                mask = (
                    df["Patient_ID"].astype(str).str.lower().str.contains(search, na=False)
                    | df["Patient_Name"].astype(str).str.lower().str.contains(search, na=False)
                    | df["Doctor"].astype(str).str.lower().str.contains(search, na=False)
                    | df["Department"].astype(str).str.lower().str.contains(search, na=False)
                    | df["Diagnosis"].astype(str).str.lower().str.contains(search, na=False)
                )
                df = df[mask]

            total = int(len(df))
            recent = df.sort_values(by=["Admission_Date", "Admission_ID"], ascending=False).head(100)
            records = []
            for _, r in recent.iterrows():
                records.append({
                    "admission_id": int(r["Admission_ID"]),
                    "patient_id": str(r["Patient_ID"]),
                    "patient_name": str(r["Patient_Name"]),
                    "age": int(r["Age"]),
                    "gender": str(r["Gender"]),
                    "contact": str(r.get("Contact") or ""),
                    "address": str(r.get("Address") or ""),
                    "doctor": str(r["Doctor"]),
                    "department": str(r["Department"]),
                    "diagnosis": str(r["Diagnosis"]),
                    "admission_date": r["Admission_Date"].strftime("%Y-%m-%d"),
                    "discharge_date": r["Discharge_Date"].strftime("%Y-%m-%d"),
                    "billing_amount": round(float(r["Billing_Amount"]), 2),
                    "bed_number": str(r["Bed_Number"]),
                })
            return jsonify({"status": "ok", "total": total, "records": records})
        except Exception as exc:
            return jsonify({"status": "error", "message": str(exc)}), 500

    # POST: Add a new patient admission record
    payload = request.get_json(silent=True) or request.form.to_dict()
    try:
        created = db_manager.add_patient_admission(payload)
        return jsonify({
            "status": "ok",
            "message": f"Patient record '{created['patient_id']}' saved to SQLite database.",
            "record": created,
        }), 201
    except ValueError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    except Exception as exc:
        return jsonify({"status": "error", "message": f"Failed to save record: {exc}"}), 500


@app.route("/api/doctors", methods=["POST"])
@login_required
def api_add_doctor():
    payload = request.get_json(silent=True) or request.form.to_dict()
    try:
        created = db_manager.add_doctor(
            payload.get("doctor_name", ""),
            payload.get("department", ""),
            payload.get("specialization", ""),
        )
        return jsonify({
            "status": "ok",
            "message": f"Doctor '{created['doctor_name']}' added to {created['department']}.",
            "doctor": created,
        }), 201
    except ValueError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/api/departments", methods=["POST"])
@login_required
def api_add_department():
    payload = request.get_json(silent=True) or request.form.to_dict()
    try:
        created = db_manager.add_department(payload.get("department_name", ""))
        return jsonify({
            "status": "ok",
            "message": f"Department '{created['department_name']}' added successfully.",
            "department": created,
        }), 201
    except ValueError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


# ==================== SETTINGS API ====================

@app.route("/api/settings", methods=["POST"])
@login_required
def api_update_settings():
    data = request.get_json(silent=True) or request.form.to_dict()
    updates = {}

    if "hospital_name" in data and str(data["hospital_name"]).strip():
        updates["hospital_name"] = str(data["hospital_name"]).strip()

    if "total_beds" in data:
        try:
            beds = int(data["total_beds"])
            if beds < 1 or beds > 10000:
                return jsonify({"status": "error", "message": "Total beds must be between 1 and 10,000."}), 400
            updates["total_beds"] = str(beds)
        except ValueError:
            return jsonify({"status": "error", "message": "Total beds must be a valid integer."}), 400

    if "currency_symbol" in data and str(data["currency_symbol"]).strip():
        updates["currency_symbol"] = str(data["currency_symbol"]).strip()[:4]

    if "new_password" in data and str(data["new_password"]).strip():
        pwd = str(data["new_password"]).strip()
        if len(pwd) < 4:
            return jsonify({"status": "error", "message": "Password must be at least 4 characters."}), 400
        updates["admin_password"] = pwd

    try:
        if updates:
            db_manager.update_settings(updates)
        return jsonify({"status": "ok", "message": "Settings saved successfully.", "settings": db_manager.get_settings()})
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.errorhandler(413)
def file_too_large(_e):
    return jsonify({"status": "error", "message": "Uploaded file exceeds 25 MB limit."}), 413


def _cleanup_pid_file():
    try:
        if os.path.exists(PID_PATH):
            os.remove(PID_PATH)
    except OSError:
        pass


if __name__ == "__main__":
    os.makedirs(os.path.dirname(PID_PATH), exist_ok=True)
    with open(PID_PATH, "w", encoding="utf-8") as pid_file:
        pid_file.write(str(os.getpid()))
    atexit.register(_cleanup_pid_file)

    port = int(os.environ.get("PORT", 5000))
    print(f" * [SUCCESS] Hospital Data Analytics Dashboard is LIVE at http://127.0.0.1:{port}", flush=True)
    print(" * [INFO] Demo Login -> Username: admin | Password: admin123", flush=True)
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)
