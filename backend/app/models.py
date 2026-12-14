from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from .database import Base, utc_now


class User(Base):
    __tablename__ = "users"

    id = Column(String(20), primary_key=True, index=True)
    nama = Column(String(100), nullable=False)
    level = Column(String(30), nullable=False, default="Staf")  # Admin, Staf, Pimpinan
    email = Column(String(120), nullable=False, default="")
    telepon = Column(String(30), nullable=False, default="")
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    status = Column(String(20), nullable=False, default="Aktif")
    keterangan = Column(Text, nullable=False, default="-")
    created_at = Column(DateTime, default=utc_now)

    actions = relationship("ActionLog", back_populates="user")


class Relawan(Base):
    __tablename__ = "relawan"

    id = Column(String(20), primary_key=True, index=True)
    nik = Column(String(32), nullable=False, default="")
    nama = Column(String(100), nullable=False)
    tanggal_lahir = Column(String(20), nullable=False, default="")
    jenis_kelamin = Column(String(20), nullable=False, default="Laki-laki")
    alamat = Column(Text, nullable=False, default="")
    telepon = Column(String(30), nullable=False, default="")
    email = Column(String(120), nullable=False, default="")
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    status = Column(String(20), nullable=False, default="Aktif")
    keterangan = Column(Text, nullable=False, default="-")
    created_at = Column(DateTime, default=utc_now)

    reports = relationship("Report", back_populates="relawan")


class IncidentCluster(Base):
    __tablename__ = "incident_clusters"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    code = Column(String(30), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(60), nullable=False, index=True)
    location_summary = Column(String(255), nullable=False, default="")
    area_name = Column(String(100), nullable=False, default="Tidak Diketahui", index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    severity = Column(String(20), nullable=False, default="Sedang")  # Kritis, Tinggi, Sedang, Rendah
    urgency_score = Column(Float, nullable=False, default=0.5)
    status = Column(String(25), nullable=False, default="Baru")  # Baru, Eskalasi, Proses, Selesai
    report_count = Column(Integer, nullable=False, default=1)
    summary = Column(Text, nullable=False, default="")
    is_escalated = Column(Boolean, nullable=False, default=False)
    escalation_reason = Column(String(255), nullable=False, default="")
    first_reported_at = Column(DateTime, default=utc_now)
    last_reported_at = Column(DateTime, default=utc_now)

    reports = relationship("Report", back_populates="cluster", cascade="all, delete-orphan")
    actions = relationship("ActionLog", back_populates="incident", cascade="all, delete-orphan")
    media_analyses = relationship("MediaAnalysis", back_populates="incident")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    code = Column(String(30), unique=True, nullable=False, index=True)
    reported_at = Column(DateTime, default=utc_now, index=True)
    source = Column(String(30), nullable=False, default="WhatsApp")  # WhatsApp, Web Relawan, Web Admin
    sender_name = Column(String(100), nullable=False, default="Warga")
    sender_phone = Column(String(30), nullable=False, default="")
    relawan_id = Column(String(20), ForeignKey("relawan.id", ondelete="SET NULL"), nullable=True)
    cluster_id = Column(Integer, ForeignKey("incident_clusters.id", ondelete="SET NULL"), nullable=True)

    raw_message = Column(Text, nullable=False, default="")
    what = Column(Text, nullable=False, default="")
    where = Column(Text, nullable=False, default="")
    when = Column(Text, nullable=False, default="")
    who = Column(Text, nullable=False, default="")
    why = Column(Text, nullable=False, default="")
    how = Column(Text, nullable=False, default="")

    category = Column(String(60), nullable=False, default="Lainnya", index=True)
    topic = Column(String(150), nullable=False, default="")
    area_name = Column(String(100), nullable=False, default="Tidak Diketahui", index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    urgency_level = Column(String(20), nullable=False, default="Sedang")
    urgency_score = Column(Float, nullable=False, default=0.4)
    urgency_keywords = Column(String(255), nullable=False, default="")
    sentiment = Column(String(20), nullable=False, default="Netral")  # Mendesak, Khawatir, Marah, Netral

    is_hoax = Column(Boolean, nullable=False, default=False, index=True)
    hoax_score = Column(Float, nullable=False, default=0.0)
    hoax_reason = Column(String(255), nullable=False, default="")
    nlp_engine = Column(String(40), nullable=False, default="hybrid-local")

    status = Column(String(25), nullable=False, default="Proses")  # Baru, Proses, Selesai, Ditolak (Hoax)
    notes = Column(Text, nullable=False, default="-")
    media_url = Column(String(255), nullable=True)
    blurred_media_url = Column(String(255), nullable=True)

    relawan = relationship("Relawan", back_populates="reports")
    cluster = relationship("IncidentCluster", back_populates="reports")
    actions = relationship("ActionLog", back_populates="report")
    wa_logs = relationship("WhatsAppLog", back_populates="report")


class ActionLog(Base):
    __tablename__ = "action_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    incident_id = Column(Integer, ForeignKey("incident_clusters.id", ondelete="CASCADE"), nullable=True)
    report_id = Column(Integer, ForeignKey("reports.id", ondelete="SET NULL"), nullable=True)
    user_id = Column(String(20), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action_time = Column(DateTime, default=utc_now)
    assigned_unit = Column(String(100), nullable=False, default="Tim Reaksi Cepat")
    description = Column(Text, nullable=False)
    status = Column(String(25), nullable=False, default="Berjalan")  # Dijadwalkan, Berjalan, Selesai
    message = Column(Text, nullable=False, default="")

    incident = relationship("IncidentCluster", back_populates="actions")
    report = relationship("Report", back_populates="actions")
    user = relationship("User", back_populates="actions")


class WhatsAppLog(Base):
    __tablename__ = "whatsapp_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    external_message_id = Column(String(120), unique=True, nullable=True, index=True)
    received_at = Column(DateTime, default=utc_now, index=True)
    sender_name = Column(String(100), nullable=False, default="Warga")
    sender_phone = Column(String(30), nullable=False, default="")
    message = Column(Text, nullable=False)
    media_url = Column(String(255), nullable=True)
    is_valid_report = Column(Boolean, nullable=False, default=False)
    is_hoax = Column(Boolean, nullable=False, default=False)
    ai_reply = Column(Text, nullable=False, default="")
    report_id = Column(Integer, ForeignKey("reports.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(30), nullable=False, default="Diterima")  # Diproses, Perlu Lengkapi, Hoax/Noise, Non-Laporan

    report = relationship("Report", back_populates="wa_logs")


class MediaAnalysis(Base):
    __tablename__ = "media_analyses"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    created_at = Column(DateTime, default=utc_now)
    original_filename = Column(String(255), nullable=False)
    original_url = Column(String(255), nullable=False)
    processed_url = Column(String(255), nullable=False)
    csv_url = Column(String(255), nullable=False)
    persons_detected = Column(Integer, nullable=False, default=0)
    faces_blurred = Column(Integer, nullable=False, default=0)
    processing_ms = Column(Integer, nullable=False, default=0)
    summary_json = Column(Text, nullable=False, default="[]")
    incident_id = Column(Integer, ForeignKey("incident_clusters.id", ondelete="SET NULL"), nullable=True)

    incident = relationship("IncidentCluster", back_populates="media_analyses")
