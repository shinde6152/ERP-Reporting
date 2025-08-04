from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional
from datetime import date
from models.admission_report import (
    KPISummaryResponse,
    AdmissionTrendResponse,
    AdmissionFunnelResponse,
    AdmissionTypeResponse,
    CategoryDistributionResponse
)
from services.admission_report_services import AdmissionReportService
from config.logging_config import logger
logger=logger(__name__)

router = APIRouter(prefix="/admission", tags=["Admission"])

def validate_client_id_requirement(
    client_id: Optional[str] = None,
    class_id: Optional[str] = None,
    course_id: Optional[str] = None,
    academic_session_id: Optional[str] = None,
    division_id: Optional[str] = None
):
    """Validate that client_id is provided when using other filters"""
    if (class_id or course_id or academic_session_id or division_id) and not client_id:
        logger.warning("client_id is required when using class_id, course_id, academic_session_id or division_id as filters")
        raise HTTPException(
            status_code=400,
            detail="client_id is required when using class_id, course_id, academic_session_id or division_id as filters"
        )

@router.get("/dashboard/kpi-summary", response_model=KPISummaryResponse)
async def get_kpi_summary(
    client_id: str = Query(..., description="Client ID"),
    academic_session_id: Optional[str] = Query(None, description="Academic session ID"),
    course_id: Optional[str] = Query(None, description="Course ID"),
    class_id: Optional[str] = Query(None, description="Class ID"),
    division_id: Optional[str] = Query(None, description="Division ID"),
    user_id: Optional[str] = Query(None, description="User ID")
):
    """Get KPI summary for admissions"""
    try:
        logger.info("Fetching KPI summary for client_id: %s", client_id)
        validate_client_id_requirement(
            client_id=client_id,
            class_id=class_id,
            course_id=course_id,
            academic_session_id=academic_session_id,
            division_id=division_id
        )
        
        result = AdmissionReportService.get_kpi_summary(
            client_id=client_id,
            academic_session_id=academic_session_id,
            class_id=class_id,
            course_id=course_id,
            division_id=division_id,
            user_id=user_id
        )
        
        return result
        
    except Exception as e:
        logger.error("Error fetching KPI summary for client_id %s: %s", client_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/admission-trend", response_model=AdmissionTrendResponse)
async def get_admission_trend(
    client_id: str = Query(..., description="Client ID"),
    academic_session_id: Optional[str] = Query(None, description="Academic session ID"),
    course_id: Optional[str] = Query(None, description="Course ID"),
    class_id: Optional[str] = Query(None, description="Class ID"),
    division_id: Optional[str] = Query(None, description="Division ID"),
    user_id: Optional[str] = Query(None, description="User ID")
):
    """Get admission trend analysis"""
    try:
        logger.info("Fetching admission trend for client_id: %s", client_id)
        validate_client_id_requirement(
            client_id=client_id,
            class_id=class_id,
            course_id=course_id,
            academic_session_id=academic_session_id,
            division_id=division_id
        )
        
        result = AdmissionReportService.get_admission_trend(
            client_id=client_id,
            class_id=class_id,
            course_id=course_id,
            academic_session_id=academic_session_id,
            division_id=division_id,
            user_id=user_id
        )
        
        return result
        
    except Exception as e:
        logger.error("Error fetching admission trend for client_id %s: %s", client_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/admission-funnel", response_model=AdmissionFunnelResponse)
async def get_admission_funnel(
    client_id: str = Query(..., description="Client ID"),
    academic_session_id: Optional[str] = Query(None, description="Academic session ID"),
    course_id: Optional[str] = Query(None, description="Course ID"),
    class_id: Optional[str] = Query(None, description="Class ID"),
    division_id: Optional[str] = Query(None, description="Division ID"),
    user_id: Optional[str] = Query(None, description="User ID")
):
    """Get admission funnel analysis"""
    try:
        logger.info("Fetching admission funnel for client_id: %s", client_id)
        validate_client_id_requirement(
            client_id=client_id,
            class_id=class_id,
            course_id=course_id,
            academic_session_id=academic_session_id,
            division_id=division_id
        )
        
        result = AdmissionReportService.get_admission_funnel(
            client_id=client_id,
            class_id=class_id,
            course_id=course_id,
            academic_session_id=academic_session_id,
            division_id=division_id,
            user_id=user_id
        )
        
        return result
        
    except Exception as e:
        logger.error("Error fetching admission funnel for client_id %s: %s", client_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/admission-type", response_model=AdmissionTypeResponse)
async def get_admission_type_distribution(
    client_id: str = Query(..., description="Client ID"),
    academic_session_id: Optional[str] = Query(None, description="Academic session ID"),
    course_id: Optional[str] = Query(None, description="Course ID"),
    class_id: Optional[str] = Query(None, description="Class ID"),
    division_id: Optional[str] = Query(None, description="Division ID"),
    user_id: Optional[str] = Query(None, description="User ID")
):
    """Get admission type (internal/external) distribution"""
    try:
        logger.info("Fetching admission type distribution for client_id: %s", client_id)
        validate_client_id_requirement(
            client_id=client_id,
            class_id=class_id,
            course_id=course_id,
            academic_session_id=academic_session_id,
            division_id=division_id
        )
        
        result = AdmissionReportService.get_admission_type_distribution(
            client_id=client_id,
            class_id=class_id,
            course_id=course_id,
            academic_session_id=academic_session_id,
            division_id=division_id,
            user_id=user_id
        )
        
        return result
        
    except Exception as e:
        logger.error("Error fetching admission type distribution for client_id %s: %s", client_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/category-distribution", response_model=CategoryDistributionResponse)
async def get_category_distribution(
    client_id: str = Query(..., description="Client ID"),
    academic_session_id: Optional[str] = Query(None, description="Academic session ID"),
    course_id: Optional[str] = Query(None, description="Course ID"),
    class_id: Optional[str] = Query(None, description="Class ID"),
    division_id: Optional[str] = Query(None, description="Division ID"),
    user_id: Optional[str] = Query(None, description="User ID")
):
    """Get caste distribution analysis"""
    try:
        logger.info("Fetching caste distribution for client_id: %s", client_id)
        validate_client_id_requirement(
            client_id=client_id,
            class_id=class_id,
            course_id=course_id,
            academic_session_id=academic_session_id,
            division_id=division_id
        )
        
        result = AdmissionReportService.get_category_distribution(
            client_id=client_id,
            class_id=class_id,
            course_id=course_id,
            academic_session_id=academic_session_id,
            division_id=division_id,
            user_id=user_id
        )
        
        return result
        
    except Exception as e:
        logger.error("Error fetching category distribution for client_id %s: %s", client_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

