from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date
from enum import Enum


class AdmissionStatus(str, Enum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    PENDING = "pending"
    CANCELED = "canceled"


class AdmissionType(str, Enum):
    INTERNAL = "internal"
    EXTERNAL = "external"


class Gender(str, Enum):
    MALE = "Male"
    FEMALE = "Female"
    M = "M"
    F = "F"


class KPISummaryResponse(BaseModel):
    total_admissions: int
    male_count: int
    male_percent: str
    female_count: int
    female_percent: str
    other_count: int
    other_percent: str


class AdmissionTrendItem(BaseModel):
        class_name: Optional[str] = None
        division_name: Optional[str] = None
        course_name: Optional[str] = None
        admission_count: int

class AdmissionTrendResponse(BaseModel):
    trend_data: List[AdmissionTrendItem]


class AdmissionFunnelItem(BaseModel):
    stage: str
    count: int
    status: str


class AdmissionFunnelResponse(BaseModel):
    funnel_data: List[AdmissionFunnelItem]


class AdmissionTypeItem(BaseModel):
    admission_type: str
    count: int
    percentage: float


class AdmissionTypeResponse(BaseModel):
    admission_type_data: List[AdmissionTypeItem]


class CategoryDistributionItem(BaseModel):
    category: str
    count: int
    percentage: float


class CategoryDistributionResponse(BaseModel):
    category_distribution: List[CategoryDistributionItem]



class AdmissionReport(BaseModel):
    """Base model for admission report database record"""
    id: Optional[int] = None
    client_id: str
    academic_session_id: Optional[str] = None
    class_id: Optional[str] = None
    course_id: Optional[str] = None
    division_id: Optional[str] = None
    class_name: Optional[str] = None
    admission_date: Optional[date] = None
    status: Optional[AdmissionStatus] = None
    gender: Optional[str] = None
    admission_type: Optional[str] = None
    category: Optional[str] = None
    session_id: Optional[str] = None
    user_id: Optional[str] = None  

    class Config:
        from_attributes = True
