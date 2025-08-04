from pydantic import BaseModel
from typing import Dict, List, Any


class CrmLead(BaseModel):
    """Model for CRM Lead data"""
    lead_name: str
    phone: str
    location: str
    status: str


class LeadsCountResponse(BaseModel):
    """Response model for leads count by status"""
    total_leads_count: int
    data: List[Dict[str, Any]]


class LeadsDataResponse(BaseModel):
    """Response model for leads data by status with pagination"""
    status: str
    count: int
    leads: List[CrmLead]
    total_rows: int
    page_no: int
    limit: int
    total_pages: int