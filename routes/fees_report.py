from fastapi import APIRouter, Query, HTTPException, Depends
from typing import Optional, Dict, Any
from io import BytesIO
from fastapi.responses import JSONResponse, StreamingResponse
from services.fees_report_service import FeesReportService
from services.download_service import DownloadService
from models.fees_report import (
    FeesReportFilters, 
    PaginationParams,
    ReportType,
    ExportFormat
)
from config.logging_config import logger

logger=logger(__name__)
router = APIRouter(prefix="/fees-report", tags=["Fees Report"])

def get_fees_service() -> FeesReportService:
    """Dependency injection for fees report service"""
    return FeesReportService()

def get_download_service() -> DownloadService:
    """Dependency injection for download service"""
    return DownloadService()

def get_filters(
    client_id: Optional[str] = Query(None, description="Client ID"),
    class_id: Optional[str] = Query(None, description="Class ID"),
    course_id: Optional[str] = Query(None, description="Course ID"),
    user_id: Optional[str] = Query(None, description="User ID"),
    admission_id: Optional[str] = Query(None, description="Admission ID"),
    academic_session_id: Optional[str] = Query(None, description="Academic Session ID"),
    division_id: Optional[str] = Query(None, description="Division ID"),
    start_date: Optional[str] = Query(None, description="Start Date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End Date (YYYY-MM-DD)")
) -> FeesReportFilters:
    """Dependency to extract filters from query parameters"""
    return FeesReportFilters(
        client_id=client_id,
        class_id=class_id,
        course_id=course_id,
        user_id=user_id,
        admission_id=admission_id,
        academic_session_id=academic_session_id,
        division_id=division_id,
        start_date=start_date,
        end_date=end_date
    )

def get_pagination(
    page_number: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, description="Number of records per page")  
) -> PaginationParams:
    """Dependency to extract pagination parameters"""
    return PaginationParams(page_number=page_number, limit=limit)

@router.get("/aggregated")
async def get_aggregated_fees_data(
    filters: FeesReportFilters = Depends(get_filters),
    pagination: PaginationParams = Depends(get_pagination),
    service: FeesReportService = Depends(get_fees_service)
):
    """Get aggregated fees data grouped by user"""
    try:
        logger.info("Fetching aggregated fees data with filters: %s and pagination: %s", filters, pagination)
        service.validate_filters(filters)
        result = service.get_aggregated_data(filters, pagination)
        return result
    except ValueError as e:
        logger.warning("Validation error in aggregated fees data: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in aggregated fees data: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in aggregated fees data: {e}")

@router.get("/installments")
async def get_installments_data(
    filters: FeesReportFilters = Depends(get_filters),
    pagination: PaginationParams = Depends(get_pagination),
    service: FeesReportService = Depends(get_fees_service)
):
    """Get installments data"""
    try:
        logger.info("Fetching installments data with filters: %s and pagination: %s", filters, pagination)
        service.validate_filters(filters)
        result = service.get_installments_data(filters, pagination)
        return result
    except ValueError as e:
        logger.warning("Validation error in installments data: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in installments data: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in installments data: {e}")

@router.get("/totals_for_kpis")
async def get_totals_summary(
    filters: FeesReportFilters = Depends(get_filters),
    service: FeesReportService = Depends(get_fees_service)
):
    """Get totals summary for KPIs"""
    try:
        logger.info("Fetching totals summary with filters: %s", filters)
        service.validate_filters(filters)
        result = service.get_totals_summary(filters)
        return result
    except ValueError as e:
        logger.warning("Validation error in totals summary: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in totals summary: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in totals summary: {e}")

@router.get("/payment-sources")
async def get_payment_summary(
    filters: FeesReportFilters = Depends(get_filters),
    service: FeesReportService = Depends(get_fees_service)
):
    """Get payment summary by source"""
    try:
        logger.info("Fetching payment summary with filters: %s", filters)
        service.validate_filters(filters)
        result = service.get_payment_summary(filters)
        return result
    except ValueError as e:
        logger.warning("Validation error in payment summary: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in payment summary: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in payment summary: {e}")

@router.get("/payment-modes")
async def get_payment_mode_summary(
    filters: FeesReportFilters = Depends(get_filters),
    service: FeesReportService = Depends(get_fees_service)
):
    """Get payment summary by mode of payment"""
    try:
        logger.info("Fetching payment mode summary with filters: %s", filters)
        service.validate_filters(filters)
        result = service.get_payment_mode_summary(filters)
        return result
    except ValueError as e:
        logger.warning("Validation error in payment mode summary: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in payment mode summary: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in payment mode summary: {e}")

@router.get("/courses")
async def get_course_wise_summary(
    filters: FeesReportFilters = Depends(get_filters),
    service: FeesReportService = Depends(get_fees_service)
):
    """Get course-wise summary"""
    try:
        logger.info("Fetching course-wise summary with filters: %s", filters)
        service.validate_filters(filters)
        result = service.get_course_wise_summary(filters)
        return result
    except ValueError as e:
        logger.warning("Validation error in course-wise summary: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in course-wise summary: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in course-wise summary: {e}")

@router.get("/unpaid")
async def get_unpaid_fees_data(
    filters: FeesReportFilters = Depends(get_filters),
    pagination: PaginationParams = Depends(get_pagination),
    service: FeesReportService = Depends(get_fees_service)
):
    """Get unpaid fees data grouped by user"""
    try:
        logger.info("Fetching unpaid fees data with filters: %s and pagination: %s", filters, pagination)
        service.validate_filters(filters)
        result = service.get_unpaid_fees_data(filters, pagination)
        return result
    except ValueError as e:
        logger.warning("Validation error in unpaid fees data: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in unpaid fees data: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in unpaid fees data: {e}")

@router.get("/misc_payments")
async def get_misc_payments_summary(
    filters: FeesReportFilters = Depends(get_filters),
    service: FeesReportService = Depends(get_fees_service)
):
    """Get miscellaneous payments summary"""
    try:
        logger.info("Fetching miscellaneous payments summary with filters: %s", filters)
        service.validate_filters(filters)
        result = service.get_misc_payments_summary(filters)
        return result
    except ValueError as e:
        logger.warning("Validation error in miscellaneous payments summary: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in miscellaneous payments summary: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in miscellaneous payments summary: {e}")

@router.get("/misc_payments_data")
async def get_misc_payments_data(
    filters: FeesReportFilters = Depends(get_filters),
    pagination: PaginationParams = Depends(get_pagination),
    service: FeesReportService = Depends(get_fees_service)
):
    """Get miscellaneous payments data grouped by user"""
    try:
        logger.info("Fetching miscellaneous payments data with filters: %s and pagination: %s", filters, pagination)
        service.validate_filters(filters)
        result = service.get_misc_payments_data(filters, pagination)
        return result
    except ValueError as e:
        logger.warning("Validation error in miscellaneous payments data: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in miscellaneous payments data: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in miscellaneous payments data: {e}")
    
@router.get("/canceled_paid_data")
async def get_canceled_paid_data(
    filters: FeesReportFilters = Depends(get_filters),
    pagination: PaginationParams = Depends(get_pagination),
    service: FeesReportService = Depends(get_fees_service)
):
    """Get canceled paid fees data grouped by user"""
    try:
        logger.info("Fetching canceled paid fees data with filters: %s and pagination: %s", filters, pagination)
        service.validate_filters(filters)
        result = service.get_canceled_admissions_fees(filters, pagination)
        return result
    except ValueError as e:
        logger.warning("Validation error in canceled paid fees data: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in canceled paid fees data: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error in canceled paid fees data: {e}")


@router.get("/download")
async def download_fees_data(
    report_type: ReportType = Query(..., description="Type of report to download"),
    format: ExportFormat = Query(..., description="Download format: pdf, excel"),
    filters: FeesReportFilters = Depends(get_filters),
    service: FeesReportService = Depends(get_fees_service),
    download_service: DownloadService = Depends(get_download_service)
):
    """Download fees data in specified format based on report type"""
    try:
        logger.info("Downloading %s data in format: %s with filters: %s", 
                   report_type.value, format.value, filters)
        
        # Validate filters
        service.validate_filters(filters)
        
        # Get data based on report type
        data, filename_prefix = await _get_report_data(
            report_type, filters, service
        )
        
        # Generate file based on format
        if format == ExportFormat.PDF:
            file_buffer = _generate_pdf_report(
                download_service, data, filters, report_type
            )
            media_type = "application/pdf"
            file_extension = "pdf"
        elif format == ExportFormat.EXCEL:
            file_buffer = _generate_excel_report(
                download_service, data, filters, report_type
            )
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            file_extension = "xlsx"
        else:
            logger.warning("Unsupported download format requested: %s", format)
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported format. Use '{ExportFormat.PDF.value}' or '{ExportFormat.EXCEL.value}'"
            )
        
        filename = f"{filename_prefix}_report.{file_extension}"
        
        return StreamingResponse(
            file_buffer,
            media_type=media_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
           
    except ValueError as e:
        logger.warning("Validation error in %s data download: %s", report_type.value, e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error in %s data download: %s", report_type.value, e, exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Error in {report_type.value} data download: {e}"
        )


async def _get_report_data(
    report_type: ReportType, 
    filters: FeesReportFilters, 
    service: FeesReportService
) -> tuple[Dict[str, Any], str]:
    """Get report data based on report type"""
    
    if report_type == ReportType.AGGREGATED:
        count = service.get_count(filters, ReportType.AGGREGATED)
        if count == 0:
            raise HTTPException(status_code=404, detail="No data found for the given filters")
        all_data_pagination = PaginationParams(page_number=1, limit=count)
        data = service.get_aggregated_data(filters, all_data_pagination)
        filename_prefix = "aggregated_fees"
        
    elif report_type == ReportType.UNPAID:
        without_date_filters = filters.copy()
        without_date_filters.start_date, without_date_filters.end_date = None, None
        count = service.get_count(without_date_filters, ReportType.UNPAID)
        if count == 0:
            raise HTTPException(status_code=404, detail="No unpaid fees data found for the given filters")
        all_data_pagination = PaginationParams(page_number=1, limit=count)
        data = service.get_unpaid_fees_data(filters, all_data_pagination)
        filename_prefix = "unpaid_fees"
        
    elif report_type == ReportType.MISC:
        count = service.get_count(filters, ReportType.MISC)
        if count == 0:
            raise HTTPException(status_code=404, detail="No miscellaneous payments data found for the given filters")
        all_data_pagination = PaginationParams(page_number=1, limit=count)
        data = service.get_misc_payments_data(filters, all_data_pagination)
        filename_prefix = "misc_payments"
        
    elif report_type == ReportType.CANCELED:
        count = service.get_count(filters, ReportType.CANCELED)
        if count == 0:
            raise HTTPException(status_code=404, detail="No canceled fees data found for the given filters")
        all_data_pagination = PaginationParams(page_number=1, limit=count)
        data = service.get_canceled_admissions_fees(filters, all_data_pagination)  
        filename_prefix = "canceled_fees"
        
    else:
        raise ValueError(f"Unsupported report type: {report_type}")
    
    return data, filename_prefix


def _generate_pdf_report(
    download_service: DownloadService,
    data: Dict[str, Any],
    filters: FeesReportFilters,
    report_type: ReportType
) -> BytesIO:
    """Generate PDF report based on report type"""
    
    if report_type == ReportType.AGGREGATED:
        return download_service.generate_aggregated_pdf(data, filters)
    elif report_type == ReportType.UNPAID:
        return download_service.generate_unpaid_pdf(data, filters)
    elif report_type == ReportType.MISC:
        return download_service.generate_misc_payments_pdf(data, filters)
    elif report_type == ReportType.CANCELED:
        return download_service.generate_canceled_fees_pdf(data, filters)
    else:
        raise ValueError(f"Unsupported report type for PDF: {report_type}")


def _generate_excel_report(
    download_service: DownloadService,
    data: Dict[str, Any],
    filters: FeesReportFilters,
    report_type: ReportType
) -> BytesIO:
    """Generate Excel report based on report type"""
    
    if report_type == ReportType.AGGREGATED:
        return download_service.generate_aggregated_excel(data, filters)
    elif report_type == ReportType.UNPAID:
        return download_service.generate_unpaid_excel(data, filters)
    elif report_type == ReportType.MISC:
        return download_service.generate_misc_payments_excel(data, filters)
    elif report_type == ReportType.CANCELED:
        return download_service.generate_canceled_fees_excel(data, filters)
    else:
        raise ValueError(f"Unsupported report type for Excel: {report_type}")
    