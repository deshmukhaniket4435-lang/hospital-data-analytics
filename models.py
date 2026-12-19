"""
SQLAlchemy Database Models & Sync Layer for Hospital Data Analytics Dashboard
"""

from datetime import datetime
import hashlib
import os
import random

import pandas as pd
from sqlalchemy import (
    Column,
    Date,
    Float,
    ForeignKey,
    Integer,
    String,
    create_engine,
    text,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import declarative_base, relationship, scoped_session, sessionmaker

from generate_dataset import get_doctor_metadata


Base = declarative_base()

CITIES = [
    "Mumbai, MH", "Pune, MH", "Bengaluru, KA", "Hyderabad, TS",
    "Chennai, TN", "Delhi, DL", "Ahmedabad, GJ", "Kolkata, WB",
    "Jaipur, RJ", "Nagpur, MH"
]


class Department(Base):
    __tablename__ = "departments"

    department_id = Column(Integer, primary_key=True, autoincrement=True)
    department_name = Column(String(100), unique=True, nullable=False)

    doctors = relationship("Doctor", back_populates="department_rel", cascade="all, delete-orphan")
    admissions = relationship("Admission", back_populates="department_rel", cascade="all, delete-orphan")


class Doctor(Base):
    __tablename__ = "doctors"

    doctor_id = Column(Integer, primary_key=True, autoincrement=True)
    doctor_name = Column(String(120), unique=True, nullable=False)
    department = Column(String(100), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.department_id"), nullable=False)
    specialization = Column(String(120), nullable=False)

    department_rel = relationship("Department", back_populates="doctors")
    admissions = relationship("Admission", back_populates="doctor_rel", cascade="all, delete-orphan")


class Patient(Base):
    __tablename__ = "patients"

    patient_id = Column(String(40), primary_key=True)
    patient_name = Column(String(120), nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String(20), nullable=False)
    contact = Column(String(30), nullable=True)
    address = Column(String(200), nullable=True)

    admissions = relationship("Admission", back_populates="patient_rel", cascade="all, delete-orphan")


class Admission(Base):
    __tablename__ = "admissions"

    admission_id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(String(40), ForeignKey("patients.patient_id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.doctor_id"), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.department_id"), nullable=False)
    admission_date = Column(Date, nullable=False)
    discharge_date = Column(Date, nullable=False)
    diagnosis = Column(String(150), nullable=False)
    billing_amount = Column(Float, nullable=False)
    bed_number = Column(String(30), nullable=False)

    patient_rel = relationship("Patient", back_populates="admissions")
    doctor_rel = relationship("Doctor", back_populates="admissions")
    department_rel = relationship("Department", back_populates="admissions")


class AppSetting(Base):
    __tablename__ = "settings"

    key = Column(String(60), primary_key=True)
    value = Column(String(255), nullable=False)


class DatabaseManager:
    """Manages SQLite connection, schema initialization, settings, and dataset sync."""

    DEFAULT_SETTINGS = {
        "hospital_name": "MedCare Analytics Hospital",
        "total_beds": "120",
        "currency_symbol": "₹",
        "admin_username": "admin",
        "admin_password": "admin123",
    }

    def __init__(self, db_path: str):
        self.db_path = db_path
        db_dir = os.path.dirname(os.path.abspath(db_path))
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self.engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
            future=True,
        )
        self.SessionFactory = scoped_session(
            sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        )
        self.init_db()

    def init_db(self):
        """Create tables and populate default application settings if missing."""
        Base.metadata.create_all(self.engine)
        session = self.SessionFactory()
        try:
            for key, val in self.DEFAULT_SETTINGS.items():
                existing = session.get(AppSetting, key)
                if not existing:
                    session.add(AppSetting(key=key, value=val))
            session.commit()
        except SQLAlchemyError:
            session.rollback()
            raise
        finally:
            session.close()

    def get_settings(self) -> dict:
        """Return all application settings as a dictionary."""
        session = self.SessionFactory()
        try:
            rows = session.query(AppSetting).all()
            settings = dict(self.DEFAULT_SETTINGS)
            for r in rows:
                settings[r.key] = r.value
            return settings
        finally:
            session.close()

    def update_settings(self, updates: dict):
        """Persist updated settings into the settings table."""
        session = self.SessionFactory()
        try:
            for key, val in updates.items():
                existing = session.get(AppSetting, key)
                if existing:
                    existing.value = str(val)
                else:
                    session.add(AppSetting(key=key, value=str(val)))
            session.commit()
        except SQLAlchemyError:
            session.rollback()
            raise
        finally:
            session.close()

    def has_admissions(self) -> bool:
        """Return True if the admissions table contains at least one row."""
        session = self.SessionFactory()
        try:
            return session.query(Admission).first() is not None
        finally:
            session.close()

    def get_table_counts(self) -> dict:
        """Return row counts for every table in SQLite."""
        session = self.SessionFactory()
        try:
            return {
                "patients": session.query(Patient).count(),
                "doctors": session.query(Doctor).count(),
                "departments": session.query(Department).count(),
                "admissions": session.query(Admission).count(),
            }
        finally:
            session.close()

    @staticmethod
    def _synthetic_contact(patient_id: str) -> str:
        digest = int(hashlib.md5(patient_id.encode("utf-8")).hexdigest()[:8], 16)
        return f"+91-9{(digest % 900000000) + 100000000}"

    @staticmethod
    def _synthetic_address(patient_id: str) -> str:
        digest = int(hashlib.md5(patient_id.encode("utf-8")).hexdigest()[8:16], 16)
        return CITIES[digest % len(CITIES)]

    def sync_dataframe_to_db(self, df: pd.DataFrame):
        """
        Replace relational tables (Departments, Doctors, Patients, Admissions)
        with the contents of the provided validated & cleaned DataFrame.
        """
        if df.empty:
            raise ValueError("Cannot sync an empty dataset to the database.")

        doctor_meta = get_doctor_metadata()
        session = self.SessionFactory()
        try:
            # Clear existing transactional & lookup records in FK-safe order
            session.query(Admission).delete()
            session.query(Doctor).delete()
            session.query(Patient).delete()
            session.query(Department).delete()
            session.flush()

            # 1. Departments
            dept_names = sorted(df["Department"].astype(str).str.strip().unique())
            dept_map = {}
            for name in dept_names:
                dept = Department(department_name=name)
                session.add(dept)
                session.flush()
                dept_map[name] = dept.department_id

            # 2. Doctors (unique by Doctor name)
            doc_df = df[["Doctor", "Department"]].drop_duplicates(subset=["Doctor"])
            doc_map = {}
            for _, row in doc_df.iterrows():
                doc_name = str(row["Doctor"]).strip()
                dept_name = str(row["Department"]).strip()
                _, spec = doctor_meta.get(doc_name, (dept_name, f"{dept_name} Specialist"))
                doc = Doctor(
                    doctor_name=doc_name,
                    department=dept_name,
                    department_id=dept_map[dept_name],
                    specialization=spec,
                )
                session.add(doc)
                session.flush()
                doc_map[doc_name] = doc.doctor_id

            # 3. Patients (unique by Patient_ID)
            pat_df = df.drop_duplicates(subset=["Patient_ID"])
            patient_objs = []
            for _, row in pat_df.iterrows():
                pid = str(row["Patient_ID"]).strip()
                patient_objs.append(
                    Patient(
                        patient_id=pid,
                        patient_name=str(row["Patient_Name"]).strip(),
                        age=int(row["Age"]),
                        gender=str(row["Gender"]).strip(),
                        contact=str(row["Contact"]).strip()
                        if "Contact" in df.columns and pd.notna(row.get("Contact"))
                        else self._synthetic_contact(pid),
                        address=str(row["Address"]).strip()
                        if "Address" in df.columns and pd.notna(row.get("Address"))
                        else self._synthetic_address(pid),
                    )
                )
            session.bulk_save_objects(patient_objs)
            session.flush()

            # 4. Admissions
            adm_objs = []
            for _, row in df.iterrows():
                adm_dt = pd.to_datetime(row["Admission_Date"]).date()
                disc_dt = pd.to_datetime(row["Discharge_Date"]).date()
                dept_name = str(row["Department"]).strip()
                doc_name = str(row["Doctor"]).strip()
                adm_objs.append(
                    Admission(
                        patient_id=str(row["Patient_ID"]).strip(),
                        doctor_id=doc_map[doc_name],
                        department_id=dept_map[dept_name],
                        admission_date=adm_dt,
                        discharge_date=disc_dt,
                        diagnosis=str(row["Diagnosis"]).strip(),
                        billing_amount=float(row["Billing_Amount"]),
                        bed_number=str(row["Bed_Number"]).strip(),
                    )
                )
            session.bulk_save_objects(adm_objs)
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def load_joined_dataframe(self) -> pd.DataFrame:
        """
        Query joined records from SQLite (Admissions + Patients + Doctors + Departments)
        into a Pandas DataFrame matching the analytics schema.
        """
        query = text(
            """
            SELECT
                a.admission_id AS Admission_ID,
                p.patient_id AS Patient_ID,
                p.patient_name AS Patient_Name,
                p.age AS Age,
                p.gender AS Gender,
                p.contact AS Contact,
                p.address AS Address,
                d.doctor_name AS Doctor,
                d.specialization AS Specialization,
                dept.department_name AS Department,
                a.admission_date AS Admission_Date,
                a.discharge_date AS Discharge_Date,
                a.diagnosis AS Diagnosis,
                a.billing_amount AS Billing_Amount,
                a.bed_number AS Bed_Number
            FROM admissions a
            JOIN patients p ON a.patient_id = p.patient_id
            JOIN doctors d ON a.doctor_id = d.doctor_id
            JOIN departments dept ON a.department_id = dept.department_id
            ORDER BY a.admission_date ASC, a.admission_id ASC
            """
        )
        with self.engine.connect() as conn:
            df = pd.read_sql_query(query, conn)
        if not df.empty:
            df["Admission_Date"] = pd.to_datetime(df["Admission_Date"])
            df["Discharge_Date"] = pd.to_datetime(df["Discharge_Date"])
            df["Length_of_Stay"] = (
                df["Discharge_Date"] - df["Admission_Date"]
            ).dt.days.clip(lower=0)
        return df

    def add_department(self, department_name: str) -> dict:
        """Create a new department if it does not already exist."""
        name = str(department_name).strip()
        if not name:
            raise ValueError("Department name is required.")
        session = self.SessionFactory()
        try:
            existing = session.query(Department).filter_by(department_name=name).first()
            if existing:
                raise ValueError(f"Department '{name}' already exists.")
            dept = Department(department_name=name)
            session.add(dept)
            session.commit()
            return {"department_id": dept.department_id, "department_name": dept.department_name}
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def add_doctor(self, doctor_name: str, department_name: str, specialization: str) -> dict:
        """Add a new doctor and ensure their department exists."""
        d_name = str(doctor_name).strip()
        dept_name = str(department_name).strip()
        spec = str(specialization).strip() or f"{dept_name} Specialist"
        if not d_name or not dept_name:
            raise ValueError("Doctor name and department are required.")

        session = self.SessionFactory()
        try:
            if session.query(Doctor).filter_by(doctor_name=d_name).first():
                raise ValueError(f"Doctor '{d_name}' already exists.")
            dept = session.query(Department).filter_by(department_name=dept_name).first()
            if not dept:
                dept = Department(department_name=dept_name)
                session.add(dept)
                session.flush()
            doc = Doctor(
                doctor_name=d_name,
                department=dept.department_name,
                department_id=dept.department_id,
                specialization=spec,
            )
            session.add(doc)
            session.commit()
            return {"doctor_id": doc.doctor_id, "doctor_name": doc.doctor_name, "department": doc.department}
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def add_patient_admission(self, data: dict) -> dict:
        """Create or update a patient and insert a new admission record into SQLite."""
        pid = str(data.get("patient_id", "")).strip()
        pname = str(data.get("patient_name", "")).strip()
        gender = str(data.get("gender", "")).strip()
        dept_name = str(data.get("department", "")).strip()
        doc_name = str(data.get("doctor", "")).strip()
        diagnosis = str(data.get("diagnosis", "")).strip()
        bed_number = str(data.get("bed_number", "")).strip() or "B-101"
        contact = str(data.get("contact", "")).strip()
        address = str(data.get("address", "")).strip()

        if not all([pid, pname, gender, dept_name, doc_name, diagnosis]):
            raise ValueError("Patient ID, Name, Gender, Department, Doctor, and Diagnosis are required.")

        try:
            age = int(data.get("age", 0))
            if age < 0 or age > 120:
                raise ValueError("Age must be between 0 and 120.")
            billing_amount = float(data.get("billing_amount", 0))
            if billing_amount < 0:
                raise ValueError("Billing amount cannot be negative.")
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid numeric input: {exc}") from exc

        adm_dt = pd.to_datetime(data.get("admission_date"), errors="coerce")
        disc_dt = pd.to_datetime(data.get("discharge_date"), errors="coerce")
        if pd.isna(adm_dt) or pd.isna(disc_dt):
            raise ValueError("Valid Admission Date and Discharge Date are required.")
        if disc_dt < adm_dt:
            raise ValueError("Discharge Date cannot be earlier than Admission Date.")

        session = self.SessionFactory()
        try:
            dept = session.query(Department).filter_by(department_name=dept_name).first()
            if not dept:
                dept = Department(department_name=dept_name)
                session.add(dept)
                session.flush()

            doc = session.query(Doctor).filter_by(doctor_name=doc_name).first()
            if not doc:
                doc = Doctor(
                    doctor_name=doc_name,
                    department=dept.department_name,
                    department_id=dept.department_id,
                    specialization=f"{dept.department_name} Specialist",
                )
                session.add(doc)
                session.flush()

            patient = session.get(Patient, pid)
            if not patient:
                patient = Patient(
                    patient_id=pid,
                    patient_name=pname,
                    age=age,
                    gender=gender,
                    contact=contact or self._synthetic_contact(pid),
                    address=address or self._synthetic_address(pid),
                )
                session.add(patient)
            else:
                patient.patient_name = pname
                patient.age = age
                patient.gender = gender
                if contact:
                    patient.contact = contact
                if address:
                    patient.address = address
            session.flush()

            adm = Admission(
                patient_id=pid,
                doctor_id=doc.doctor_id,
                department_id=dept.department_id,
                admission_date=adm_dt.date(),
                discharge_date=disc_dt.date(),
                diagnosis=diagnosis,
                billing_amount=round(billing_amount, 2),
                bed_number=bed_number,
            )
            session.add(adm)
            session.commit()
            return {"admission_id": adm.admission_id, "patient_id": pid}
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
