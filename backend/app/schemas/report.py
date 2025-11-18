from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.report import ReportType


class ReportCreate(BaseModel):
    report_type: ReportType
    title: str
    description: Optional[str] = None
    start_date: datetime
    end_date: datetime
    channel_ids: Optional[List[int]] = None


class ReportResponse(BaseModel):
    id: int
    report_type: ReportType
    title: str
    description: Optional[str] = None
    start_date: datetime
    end_date: datetime
    pdf_path: Optional[str] = None
    excel_path: Optional[str] = None
    ai_insights: Optional[str] = None
    ai_recommendations: Optional[str] = None
    is_generated: bool
    generation_completed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ReportDownload(BaseModel):
    report_id: int
    format: str  # "pdf" or "excel"
    download_url: str
    expires_at: datetime
