from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class UserProfile(BaseModel):
    id: str
    nama: str
    role: str
    email: str = ""
    telepon: str = ""
    username: str


class LoginResponse(BaseModel):
    token: str
    user: UserProfile


class WhatsAppWebhookRequest(BaseModel):
    sender: str = Field(..., description="Nomor WhatsApp pengirim")
    name: str = Field(default="Warga", description="Nama kontak WhatsApp")
    message: str = Field(..., min_length=1, description="Isi pesan laporan warga")
    media_url: Optional[str] = None
    message_id: Optional[str] = Field(default=None, max_length=120, description="ID unik pesan untuk idempotensi")
    simulate: bool = True


class ReportCreate(BaseModel):
    what: str = Field(..., min_length=2)
    where: str = Field(..., min_length=2)
    when: str = Field(default="Baru saja")
    who: str = Field(default="Warga sekitar")
    why: str = Field(default="")
    how: str = Field(default="")
    category: Optional[str] = None
    sender_name: Optional[str] = None
    sender_phone: Optional[str] = None
    notes: str = "-"


class ReportUpdate(BaseModel):
    what: Optional[str] = None
    where: Optional[str] = None
    when: Optional[str] = None
    who: Optional[str] = None
    why: Optional[str] = None
    how: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    is_hoax: Optional[bool] = None
    notes: Optional[str] = None


class IncidentUpdate(BaseModel):
    status: Optional[str] = None
    severity: Optional[str] = None
    title: Optional[str] = None
    is_escalated: Optional[bool] = None
    escalation_reason: Optional[str] = None


class ActionCreate(BaseModel):
    incident_id: Optional[int] = None
    report_id: Optional[int] = None
    assigned_unit: str = "Tim Reaksi Cepat"
    description: str = Field(..., min_length=3)
    status: str = "Berjalan"
    message: str = ""


class ActionUpdate(BaseModel):
    assigned_unit: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    message: Optional[str] = None


class UserCreate(BaseModel):
    nama: str = Field(..., min_length=2)
    level: str = Field(default="Staf")
    email: str = ""
    telepon: str = ""
    username: str = Field(..., min_length=2)
    password: str = Field(..., min_length=4)
    status: str = "Aktif"
    keterangan: str = "-"


class UserUpdate(BaseModel):
    nama: Optional[str] = None
    level: Optional[str] = None
    email: Optional[str] = None
    telepon: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    status: Optional[str] = None
    keterangan: Optional[str] = None


class RelawanCreate(BaseModel):
    nik: str = ""
    nama: str = Field(..., min_length=2)
    tanggal_lahir: str = ""
    jenis_kelamin: str = "Laki-laki"
    alamat: str = ""
    telepon: str = ""
    email: str = ""
    username: str = Field(..., min_length=2)
    password: str = Field(..., min_length=4)
    status: str = "Aktif"
    keterangan: str = "-"


class RelawanUpdate(BaseModel):
    nik: Optional[str] = None
    nama: Optional[str] = None
    tanggal_lahir: Optional[str] = None
    jenis_kelamin: Optional[str] = None
    alamat: Optional[str] = None
    telepon: Optional[str] = None
    email: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    status: Optional[str] = None
    keterangan: Optional[str] = None


class ChatbotQueryRequest(BaseModel):
    question: str = Field(..., min_length=2)


class ChatbotQueryResponse(BaseModel):
    answer: str
    engine: str
    sql_intent: str
    metrics: Dict[str, Any] = Field(default_factory=dict)
    highlights: List[Dict[str, Any]] = Field(default_factory=list)
    suggested_questions: List[str] = Field(default_factory=list)
