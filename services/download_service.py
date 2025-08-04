from typing import Dict, Any, List, Optional
from io import BytesIO
import pandas as pd
from reportlab.lib.pagesizes import letter, A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from models.fees_report import FeesReportFilters, ReportType, ExportConfig, ExportFormat
from datetime import datetime
from contextlib import contextmanager
from pytz import timezone 

class DownloadService:
    """Service for generating Excel and PDF reports for fees data"""
    
    def __init__(self, config: Optional[ExportConfig] = None):
        self.config = config or ExportConfig()
        self._initialize_styles()
        
    def _initialize_styles(self) -> None:
        """Initialize ReportLab styles"""
        self.styles = getSampleStyleSheet()
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1  # Center alignment
        )
        self.subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=12,
            spaceAfter=20,
            alignment=1  # Center alignment
        )
    
    def _get_report_columns(self, report_type: ReportType) -> List[str]:
        """Get column names based on report type"""
        column_mapping = {
            ReportType.AGGREGATED: [
                "Student Name", "PRN No", "Registration ID", "Course Name", "Class Name", "Division", 
                "Total Amount", "Paid Amount", "Pending Amount", "Mode of Payment", "Payment Date", "Status"
            ],
            ReportType.UNPAID: [
                "Student Name", "PRN No", "Registration ID", "Course Name", "Class Name", "Division",
                "Total Amount", "Status"
            ],
            ReportType.MISC: [
                "Name", "Type", "Amount", "Payment Date"
            ],
            ReportType.CANCELED: [
                "Student Name", "PRN No", "Registration ID", "Course Name", "Class Name", 
                "Division", "Paid Amount", "Payment Date", "Cancellation Date"
            ]
        }
        return column_mapping.get(report_type, [])
    
    def _get_report_title(self, report_type: ReportType) -> str:
        """Get report title based on report type"""
        title_mapping = {
            ReportType.AGGREGATED: "Aggregated Fees Report",
            ReportType.UNPAID: "Unpaid Fees Report", 
            ReportType.MISC: "Miscellaneous Payments Report",
            ReportType.CANCELED: "Canceled Fees Report"
        }
        return title_mapping.get(report_type, "Fees Report")
    
    def _get_pdf_headers_and_widths(self, report_type: ReportType) -> tuple[List[str], List]:
        """Get PDF table headers and column widths based on report type"""
        
        headers_and_widths = {
            ReportType.UNPAID: (
                ['Student Name', 'Course Name', 'Class Name','Division', 
                 'Total Amount', 'Status'],
                [1.8*inch, 1.2*inch, 1.0*inch, 0.8*inch, 1.0*inch, 0.8*inch]
            ),
            ReportType.AGGREGATED: (
                ['Student Name', 'Course Name', 'Class Name', 'Division',
                 'Total Amount', 'Paid Amount', 'Pending Amount',
                 'Due Date', 'Payment Date', 'Status'],
                [1.4*inch, 1.0*inch, 0.8*inch, 0.6*inch, 0.8*inch, 0.8*inch, 0.8*inch, 0.8*inch, 0.8*inch, 0.6*inch]
            ),
            ReportType.MISC: (
                ['Name', 'Type', 'Amount', 'Payment Date'],
                [1.4*inch, 1.2*inch, 0.8*inch, 0.8*inch]
            ),
            ReportType.CANCELED: (
                ['Student Name', 'Course Name', 'Class Name', 'Division',
                 'Paid Amount', 'Payment Date', 'Cancellation Date'],
                [1.8*inch, 1.2*inch, 1.0*inch, 0.8*inch, 1.0*inch, 1.0*inch, 1.0*inch]
            )
        }
        
        return headers_and_widths.get(report_type, ([], []))
    
    def _format_date_value(self, date_value: Any) -> str:
        """Format date value to string in specified format"""
        if not date_value or pd.isna(date_value):
            return ""
        
        try:
            if isinstance(date_value, datetime):
                return date_value.strftime(self.config.date_format)
            
            if hasattr(date_value, 'strftime'):
                return date_value.strftime(self.config.date_format)
            
            if isinstance(date_value, str):
                if '+' in date_value:
                    date_value = date_value.split('+')[0]
                elif 'T' in date_value:
                    date_value = date_value.split('T')[0]
                try:
                    parsed_date = pd.to_datetime(date_value, errors='coerce')
                    if not pd.isna(parsed_date):
                        return parsed_date.strftime(self.config.date_format)
                except:
                    pass
                for fmt in ['%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d']:
                    try:
                        parsed_date = datetime.strptime(date_value, fmt)
                        return parsed_date.strftime(self.config.date_format)
                    except ValueError:
                        continue
            return str(date_value)
        except Exception:
            return str(date_value) if date_value else ""

    def _format_filters_info(self, filters: FeesReportFilters) -> str:
        """Format filter information for display"""
        try:
            filter_info = []
            filter_dict = filters.dict(exclude_none=True)
            
            if 'start_date' in filter_dict:
                formatted_date = self._format_date_value(filter_dict['start_date'])
                filter_info.append(f"Start Date: {formatted_date}")
            if 'end_date' in filter_dict:
                formatted_date = self._format_date_value(filter_dict['end_date'])
                filter_info.append(f"End Date: {formatted_date}")
                
            return " | ".join(filter_info) if filter_info else "No filters applied"
        except Exception:
            return "Filter information unavailable"
    
    def _prepare_data_for_export(self, data: Dict[str, Any], report_type: ReportType) -> List[Dict]:
        """Prepare data for export based on report type"""
        try:
            export_data = []
            rows = data.get("rows", [])
            
            if not rows:
                return export_data
            
            columns = self._get_report_columns(report_type)
            date_columns = ["Payment Date", "Cancellation Date"]

            for row in rows:
                export_row = {}
                for column in columns:
                    key = column.lower().replace(" ", "_")
                    value = row.get(key, "")
                    
                    if column in ["Student Name", "Name"]:
                        export_row[column] = str(value).title() if value else ""
                    elif column == "Status":
                        export_row[column] = str(value).title() if value else ""
                    elif column in date_columns:
                        export_row[column] = self._format_date_value(value)
                    else:
                        export_row[column] = value
                        
                export_data.append(export_row)
                
            return export_data
        except Exception:
            raise
    
    def _create_pdf_table_data(self, export_data: List[Dict], report_type: ReportType) -> List[List[str]]:
        """Create table data for PDF reports with proper text wrapping"""
        try:
            headers, _ = self._get_pdf_headers_and_widths(report_type)
            table_data = [headers]

            for row in export_data:
                row_data = []
                for header in headers:
                    value = row.get(header, '')
                    
                    # Handle different data types
                    if header in ['Student Name', 'Name']:
                        row_data.append(Paragraph(str(value or '')[:25].title(), self.cell_style))
                    elif header in ['Course Name', 'Type']:
                        row_data.append(Paragraph(str(value or '')[:15], self.cell_style))
                    elif header in ['Class Name', 'Division']:
                        row_data.append(Paragraph(str(value or ''), self.cell_style))
                    elif header in ['Total Amount', 'Paid Amount', 'Pending Amount', 'Amount']:
                        formatted_amount = f"{value if value is not None else 0:,.2f}"
                        row_data.append(formatted_amount)
                    elif header in ['Payment Date', 'Cancellation Date']:
                        row_data.append(str(value or ''))
                    elif header == 'Status':
                        row_data.append(Paragraph(str(value or '').title(), self.cell_style))
                    else:
                        row_data.append(str(value or ''))
                
                table_data.append(row_data)

            return table_data

        except Exception:
            return [['Error creating table data']]

    def _create_pdf_table_style(self, report_type: ReportType) -> tuple[TableStyle, List]:
        """Create table style for PDF reports with proper column widths"""
        _, col_widths = self._get_pdf_headers_and_widths(report_type)

        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8), 
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, 0), 8),
        
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 7),  
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),  
        
            ('ALIGN', (0, 1), (0, -1), 'LEFT'),    
            ('ALIGN', (1, 1), (3, -1), 'LEFT'),    
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 1), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
        ])
    
        return style, col_widths

    def _clean_datetime_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean datetime columns in DataFrame by removing timezone info and formatting dates"""
        try:
            df_copy = df.copy()
            date_columns = ["Payment Date", "Cancellation Date"]

            for col in df_copy.columns:
                if col in date_columns:
                    df_copy[col] = df_copy[col].apply(self._format_date_value)
                elif pd.api.types.is_datetime64_any_dtype(df_copy[col]):
                    df_copy[col] = df_copy[col].dt.tz_localize(None)
                    
            return df_copy
        except Exception:
            return df
    
    @contextmanager
    def _excel_writer(self, buffer: BytesIO):
        """Context manager for Excel writer"""
        try:
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                yield writer
        except Exception:
            raise
    
    def _add_excel_metadata(self, worksheet, title: str, filters: FeesReportFilters, report_type: ReportType) -> None:
        """Add metadata to Excel worksheet"""
        try:
            from openpyxl.styles import Font, Alignment
            worksheet.insert_rows(1, 3)
            ist = timezone('Asia/Kolkata')
            now_ist = datetime.now(ist).strftime("%d-%m-%Y %H:%M:%S")
            worksheet['A1'] = title
            worksheet['A2'] = f'Generated on: {now_ist}'
            
            # Add filters info for certain report types
            if report_type in [ReportType.AGGREGATED, ReportType.MISC, ReportType.CANCELED]:
                worksheet['A3'] = f'Filters: {self._format_filters_info(filters)}'
            
            worksheet['A1'].font = Font(bold=True, size=self.config.excel_title_font_size)
            worksheet['A1'].alignment = Alignment(horizontal='center')
            worksheet['A2'].font = Font(size=12)
            worksheet['A3'].font = Font(size=10)
        except Exception:
            pass
    
    def _auto_adjust_column_widths(self, worksheet) -> None:
        """Auto-adjust column widths based on content length"""
        try:
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                
                for cell in column:
                    try:
                        cell_length = len(str(cell.value)) if cell.value else 0
                        max_length = max(max_length, cell_length)
                    except Exception:
                        continue
                
                adjusted_width = min(max_length + 2, self.config.max_column_width)
                worksheet.column_dimensions[column_letter].width = adjusted_width
                
        except Exception:
            pass
    
    # Unified methods
    def generate_excel_report(self, data: Dict[str, Any], filters: FeesReportFilters, 
                             report_type: ReportType) -> BytesIO:
        """Generate Excel report for given data and report type"""
        try:
            buffer = BytesIO()
            export_data = self._prepare_data_for_export(data, report_type)
            
            if not export_data:
                df = pd.DataFrame({"Message": ["No data available for export"]})
            else:
                df = pd.DataFrame(export_data)
                df = self._clean_datetime_columns(df)
            
            title = self._get_report_title(report_type)
            sheet_name = title
            
            with self._excel_writer(buffer) as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                worksheet = writer.sheets[sheet_name]
                
                self._add_excel_metadata(worksheet, title, filters, report_type)
                self._auto_adjust_column_widths(worksheet)
            
            buffer.seek(0)
            return buffer
            
        except Exception:
            raise

    def generate_pdf_report(self, data: Dict[str, Any], filters: FeesReportFilters, 
                           report_type: ReportType) -> BytesIO:
        """Generate PDF report for given data and report type with landscape orientation"""
        try:
            buffer = BytesIO()
        
            doc = SimpleDocTemplate(
                buffer, 
                pagesize=landscape(A4), 
                leftMargin=0.5*inch, 
                rightMargin=0.5*inch,
                topMargin=0.5*inch,
                bottomMargin=0.5*inch
            )
        
            styles = getSampleStyleSheet()
            self.title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=16,
                spaceAfter=12,
                alignment=TA_CENTER,
                textColor=colors.black
            )
        
            self.cell_style = ParagraphStyle(
                'CellStyle',
                parent=styles['Normal'],
                fontSize=7,
                leading=8,
                alignment=TA_LEFT,
                wordWrap='LTR'
            )

            story = []
            title = self._get_report_title(report_type)

            story.append(Paragraph(title, self.title_style))
            ist = timezone('Asia/Kolkata')
            now_ist = datetime.now(ist).strftime("%d-%m-%Y %H:%M:%S")
            story.append(Paragraph(f"Generated on: {now_ist}", styles['Normal']))
            story.append(Spacer(1, 12))
        
            # Add filters info for certain report types
            if report_type in [ReportType.AGGREGATED, ReportType.MISC, ReportType.CANCELED]: 
                story.append(Paragraph(f"Filters Applied: {self._format_filters_info(filters)}", styles['Normal']))
                story.append(Spacer(1, 12))
            
            story.append(Paragraph(f"Total Records: {data.get('total_rows', 0)}", styles['Normal']))
            story.append(Spacer(1, 12))
        
            export_data = self._prepare_data_for_export(data, report_type)
        
            if export_data:
                table_data = self._create_pdf_table_data(export_data, report_type)
                table_style, col_widths = self._create_pdf_table_style(report_type)
            
                table = Table(table_data, colWidths=col_widths, repeatRows=1)
                table.setStyle(table_style)
                story.append(table)
            else:
                story.append(Paragraph("No data available for the selected filters.", styles['Normal']))

            doc.build(story)
            buffer.seek(0)
            return buffer
        
        except Exception:
            raise
    
    # Legacy methods for backward compatibility
    def generate_aggregated_excel(self, data: Dict[str, Any], filters: FeesReportFilters) -> BytesIO:
        """Generate Excel file for aggregated data"""
        return self.generate_excel_report(data, filters, ReportType.AGGREGATED)

    def generate_aggregated_pdf(self, data: Dict[str, Any], filters: FeesReportFilters) -> BytesIO:
        """Generate PDF file for aggregated data"""
        return self.generate_pdf_report(data, filters, ReportType.AGGREGATED)
    
    def generate_unpaid_excel(self, data: Dict[str, Any], filters: FeesReportFilters) -> BytesIO:
        """Generate Excel file for unpaid fees data"""
        return self.generate_excel_report(data, filters, ReportType.UNPAID)

    def generate_unpaid_pdf(self, data: Dict[str, Any], filters: FeesReportFilters) -> BytesIO:
        """Generate PDF file for unpaid fees data"""
        return self.generate_pdf_report(data, filters, ReportType.UNPAID)
    
    def generate_misc_payments_excel(self, data: Dict[str, Any], filters: FeesReportFilters) -> BytesIO:
        """Generate Excel file for miscellaneous payments data"""
        return self.generate_excel_report(data, filters, ReportType.MISC)

    def generate_misc_payments_pdf(self, data: Dict[str, Any], filters: FeesReportFilters) -> BytesIO:
        """Generate PDF file for miscellaneous payments data"""
        return self.generate_pdf_report(data, filters, ReportType.MISC)
    
    def generate_canceled_fees_excel(self, data: Dict[str, Any], filters: FeesReportFilters) -> BytesIO:
        """Generate Excel file for canceled fees data"""
        return self.generate_excel_report(data, filters, ReportType.CANCELED)

    def generate_canceled_fees_pdf(self, data: Dict[str, Any], filters: FeesReportFilters) -> BytesIO:
        """Generate PDF file for canceled fees data"""
        return self.generate_pdf_report(data, filters, ReportType.CANCELED) 