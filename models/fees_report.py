from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum
from dataclasses import dataclass

class FeesReportFilters(BaseModel):
    client_id: Optional[str] = None
    academic_session_id: Optional[str] = None
    class_id: Optional[str] = None  
    course_id: Optional[str] = None  
    user_id: Optional[str] = None
    admission_id: Optional[str] = None
    division_id: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None

class PaginationParams(BaseModel):
    page_number: int = Field(default=1, ge=1)
    limit: int = Field(default=10, ge=1)  

class FeesReportRow(BaseModel):
    user_id: str  
    course_name: Optional[str] = None
    class_name: Optional[str] = None
    total_amount: Optional[float] = None
    paid_amount: Optional[float] = None
    pending_amount: Optional[float] = None  
    student_name: Optional[str] = None
    template_name: Optional[str] = None
    academic_year: Optional[str] = None  
    template_type: Optional[str] = None
    division: Optional[str] = None
    mode_of_payment: Optional[str] = None
    received: Optional[str] = None
    status: Optional[str] = None
    installments_no: Optional[int] = None
    due_date: Optional[str] = None
    remarks: Optional[str] = None
    payment_date: Optional[str] = None
    sources: Optional[str] = None
    description: Optional[str] = None

class PaginatedResponse(BaseModel):
    rows: List[Dict[str, Any]]
    total_rows: int
    limit: int
    offset: int
    page_number: int
    total_pages: int

class PaymentSummary(BaseModel):
    source: Optional[str]
    total_collected: float

class PaymentModeSummary(BaseModel):
    mode_of_payment: Optional[str]
    total_collected: float

class CourseWiseSummary(BaseModel):
    course_name: Optional[str]
    total_paid: float
    total_amount: float
    pending_amount: float

class TotalsSummary(BaseModel):
    paid_amount_total: float
    total_amount: float
    pending_amount: float
    received_count: int

class ExportFormat(Enum):
    EXCEL = "excel"
    PDF = "pdf"

class ReportType(Enum):
    AGGREGATED = "aggregated"
    UNPAID = "unpaid"
    MISC = "miscellaneous"
    CANCELED = "canceled"

@dataclass
class ExportConfig:
    """Configuration class for export settings"""
    max_column_width: int = 50
    pdf_font_size_header: int = 8
    pdf_font_size_body: int = 7
    excel_title_font_size: int = 16
    truncate_name_length: int = 35
    truncate_course_length: int = 25
    date_format: str = "%d-%m-%Y"