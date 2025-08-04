from typing import Optional
from config.logging_config import logger

from fastapi import APIRouter, Query

from routes.attendance_report import router
from services.chart_service import fetch_data_from_view
import io
import csv
import pandas as pd
from fpdf import FPDF
from fastapi.responses import StreamingResponse, JSONResponse, UJSONResponse

logger=logger(__name__)

@router.get("/download-data")
def download_report_data(
    view_name: str = Query(..., description="Name of the SQL view to fetch data from"),
    file_format: str = Query(..., description="Format of download: csv, excel, pdf"),
    limit: int = Query(1000, ge=1),
    offset: int = Query(0, ge=0),
    client_id: Optional[str] = Query(None)
):
    logger.info("Download requested: view=%s, format=%s, limit=%d, offset=%d, client_id=%s", view_name, file_format, limit, offset, client_id)
    data = fetch_data_from_view(view_name, limit, offset, client_id)

    if not data:
        logger.warning("No data found for view: %s with client_id: %s", view_name, client_id)
        return JSONResponse(status_code=404, content={"message": "No data found"})

    df = pd.DataFrame(data)

    if file_format.lower() == "csv":
        output = io.StringIO()
        df.to_csv(output, index=False)
        output.seek(0)
        logger.info("Returning CSV file for view: %s", view_name)
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode()),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={view_name}.csv"}
        )

    elif file_format.lower() == "excel":
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Data', index=False)
        output.seek(0)
        logger.info("Returning Excel file for view: %s", view_name)
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={view_name}.xlsx"}
        )

    elif file_format.lower() == "pdf":
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Arial", size=10)
        col_width = pdf.w / (len(df.columns) + 1)
        row_height = 8

        for column in df.columns:
            pdf.cell(col_width, row_height, str(column), border=1)
        pdf.ln(row_height)

        for _, row in df.iterrows():
            for item in row:
                pdf.cell(col_width, row_height, str(item), border=1)
            pdf.ln(row_height)

        pdf_bytes = pdf.output(dest='S').encode('latin-1')
        output = io.BytesIO(pdf_bytes)
        output.seek(0)
        logger.info("Returning PDF file for view: %s", view_name)
        return StreamingResponse(
            output,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={view_name}.pdf"}
        )

    else:
        logger.warning("Invalid file_format requested: %s", file_format)
        return JSONResponse(status_code=400, content={
            "message": "Invalid file_format. Use one of: csv, excel, pdf"
        })