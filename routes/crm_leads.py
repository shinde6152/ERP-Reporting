from fastapi import APIRouter, HTTPException, Query
from services.crm_leads_service import CrmLeadsService
from models.crm_leads import LeadsCountResponse, LeadsDataResponse
import math
from config.logging_config import logger
logger=logger(__name__)

router = APIRouter(prefix="/crm-leads", tags=["CRM Leads"])


@router.get("/count", response_model=LeadsCountResponse)
def get_leads_count_by_status(
    client_id: str = Query(..., description="Client ID is required")
):
    """Get leads count by client_id"""
    if not client_id or client_id.strip() == "":
        logger.warning("client_id is missing or empty in get_leads_count_by_status")
        raise HTTPException(status_code=400, detail="client_id is required and cannot be empty")
    
    try:
        logger.info("Fetching leads count for client_id: %s", client_id.strip())
        counts_response = CrmLeadsService.get_leads_count_by_status(client_id.strip())
        return counts_response
    except Exception as e:
        logger.error("Error fetching leads count for client_id %s: %s", client_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error fetching leads count: {str(e)}")


@router.get("/data", response_model=LeadsDataResponse)
def get_leads_data_by_status(
    client_id: str = Query(..., description="Client ID is required"),
    status: str = Query(..., description="Lead status is required"),
    page_no: int = Query(1, ge=1, description="Page number (starts from 1)"),
    limit: int = Query(20, ge=1, description="Number of records per page")
):
    """Get leads data by status with pagination"""
    if not client_id or client_id.strip() == "":
        logger.warning("client_id is missing or empty in get_leads_data_by_status")
        raise HTTPException(status_code=400, detail="client_id is required and cannot be empty")
    
    if not status or status.strip() == "":
        logger.warning("status is missing or empty in get_leads_data_by_status")
        raise HTTPException(status_code=400, detail="status is required and cannot be empty")
    
    try:
        logger.info("Fetching leads data for client_id: %s, status: %s, page_no: %d, limit: %d", client_id.strip(), status.strip().lower(), page_no, limit)
        # Get total count first
        total_count = CrmLeadsService.get_leads_count_by_status_single(client_id.strip(), status.strip().lower())
        
        # Calculate total pages
        total_pages = math.ceil(total_count / limit) if total_count > 0 else 1
        
        # Validate page number
        if page_no > total_pages:
            logger.warning("Requested page_no %d exceeds total_pages %d for client_id %s and status %s", page_no, total_pages, client_id, status)
            raise HTTPException(
                status_code=400,
                detail=f"Page number {page_no} exceeds total pages {total_pages}"
            )
        
        # Get paginated leads
        data_response = CrmLeadsService.get_leads_data_by_status_paginated(
            client_id.strip(), 
            status.strip().lower(), 
            page_no, 
            limit
        )

        data_response.status = status.strip().lower()
        data_response.count = len(data_response.leads)
        # Update response with pagination info
        data_response.total_rows = total_count
        data_response.page_no = page_no
        data_response.limit = limit
        data_response.total_pages = total_pages
        
        return data_response
    except Exception as e:
        logger.error("Error fetching leads data for client_id %s, status %s: %s", client_id, status, e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error fetching leads data: {str(e)}")