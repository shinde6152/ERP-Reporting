from typing import Optional
from fastapi import APIRouter, Query, HTTPException
from services.chart_service import fetch_data_from_view
from constants.views import ATTENDANCE_VIEW
from collections import Counter

router = APIRouter()

@router.get("/view-data/attendance-report")
def get_attendance_report(
    page_number: int = Query(1, ge=1),
    limit: int = Query(10, ge=1),
    client_id: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    course_id: Optional[str] = Query(None),
    class_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None)
):
    if not client_id:
        raise HTTPException(status_code=400, detail="Query parameter 'client_id' is required.")

    offset = (page_number - 1) * limit
    view_name = ATTENDANCE_VIEW

    def apply_filters(rows):
        if course_id:
            rows = [row for row in rows if str(row.get("course_id")) == str(course_id)]
        if class_id:
            rows = [row for row in rows if str(row.get("class_id")) == str(class_id)]
        if status:
            rows = [row for row in rows if str(row.get("status")) == str(status)]
        return rows

    def calculate_status_stats(rows):
        total = len(rows)
        status_counts = Counter(row.get("status") for row in rows)
        return [
            {
                "status": k,
                "count": v,
                "percentage": round((v / total) * 100, 2) if total > 0 else 0.0
            }
            for k, v in status_counts.items()
        ]

    # Fetch all data
    result = fetch_data_from_view(view_name, None, 0, client_id)
    rows = result["rows"]

    # Apply filters
    if user_id:
        rows = [row for row in rows if str(row.get("user_id")) == str(user_id)]
    rows = apply_filters(rows)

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
        "total_pages": total_pages,
        "status_summary": calculate_status_stats(rows)
    }
