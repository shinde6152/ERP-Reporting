from typing import Optional
from fastapi import APIRouter, Query, HTTPException
from services.chart_service import fetch_data_from_view
from constants.views import HOSTEL_VIEW
from collections import Counter,defaultdict
from datetime import datetime
from config.logging_config import logger
logger=logger(__name__)

router = APIRouter()

@router.get("/view-data/hostel-report")
def get_attendance_report(
    client_id: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None)
):
    if not client_id:
        logger.warning("Query parameter 'client_id' is required for hostel report.")
        raise HTTPException(status_code=400, detail="Query parameter 'client_id' is required.")

    try:
        view_name = HOSTEL_VIEW

        # Fetch all data
        result = fetch_data_from_view(view_name, None, 0, client_id)
        rows = result["rows"]

        # Apply user_id filters
        if user_id:
            rows = [row for row in rows if str(row.get("user_id")) == str(user_id)]


        # Apply date filter
        if start_date and end_date:
            try:
                start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
                end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
                
                filtered_rows = []
                for row in rows:
                    created_at = row.get("created_at")
                    if start_dt <= created_at <= end_dt:
                        filtered_rows.append(row)
                rows = filtered_rows
            except ValueError:
                logger.warning("Date must be in YYYY-MM-DD format in hostel report")
                raise HTTPException(status_code=400, detail="Date must be in YYYY-MM-DD format")

        #   Create KPI Card
        total_amount = sum(row.get("total_amount", 0) for row in rows)
        paid_amount = sum(row.get("total_paid", 0) for row in rows)
        pending_amount = sum(row.get("pending_amount", 0) for row in rows)
        
        #   Create Gender-Wise filter
        gender_list = [row.get('gender','Not-specified') for row in rows]
        gender_count = dict(Counter(gender_list))
        total_rows = len(rows)

        #   Create Role-Wise filter
        role_summary = defaultdict(lambda: {"total_fees": 0.0, "paid_amount": 0.0, "pending_amount": 0.0, "count":0})
        for row in rows:
            role = row.get("role_name", "Unknown")
            role_summary[role]["total_fees"] += int(row.get("total_amount", 0))
            role_summary[role]["paid_amount"] += int(row.get("total_paid", 0))
            role_summary[role]["pending_amount"] += int(row.get("pending_amount", 0))
            role_summary[role]["count"] += 1
        return {
            "total_amount": total_amount,
            "paid_amount": paid_amount,
            "pending_amount": pending_amount,
            "gender_count": gender_count,
            "role_summary": dict(role_summary),
            "total_rows": total_rows,
        }
    except Exception as e:
        logger.warning("Internal Server Error in hostel report :  {e}")
        raise HTTPException(status_code=500, detail=f"Internal Server Error {e}")
    


@router.get("/view-data/hostel_data-report")
def get_attendance_report(
    page_number: int = Query(1, ge=1),
    limit: int = Query(10, ge=1),
    client_id: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None)
):
    if not client_id:
        logger.warning("Query parameter 'client_id' is required for hostel report.")
        raise HTTPException(status_code=400, detail="Query parameter 'client_id' is required.")

    try:
        offset = (page_number - 1) * limit
        view_name = HOSTEL_VIEW

        # Fetch all data
        result = fetch_data_from_view(view_name, None, 0, client_id)
        rows = result["rows"]

        # Apply user_id filters
        if user_id:
            rows = [row for row in rows if str(row.get("user_id")) == str(user_id)]

        # Apply date filter
        if start_date and end_date:
            try:
                start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
                end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
                
                filtered_rows = []
                for row in rows:
                    created_at = row.get("created_at")
                    if start_dt <= created_at <= end_dt:
                        filtered_rows.append(row)
                rows = filtered_rows
            except ValueError:
                logger.warning("Date must be in YYYY-MM-DD format in hostel report")
                raise HTTPException(status_code=400, detail="Date must be in YYYY-MM-DD format")

        
        total_rows = len(rows)
        total_pages = (total_rows + limit - 1) // limit

        # Paginate
        paginated_rows = rows[offset: offset + limit]

        return {
            "rows": paginated_rows,
            "total_rows": total_rows,
            "limit": limit,
            "offset": offset,
            "page_number": page_number,
            "total_pages": total_pages
        }
    except Exception as e:
        logger.warning("Internal Server Error in hostel report :  {e}")
        raise HTTPException(status_code=500, detail=f"Internal Server Error {e}")