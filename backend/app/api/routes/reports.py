from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from datetime import date, timedelta
import json
import os

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.channel import Channel
from app.models.content import Content
from app.models.report import Report
from app.schemas.report import ReportCreate, ReportResponse
from app.services.analytics_service import AnalyticsService
from app.services.ai_insights_service import AIInsightsService
from app.services.export_service import ExportService

router = APIRouter()


@router.get("/", response_model=List[ReportResponse])
async def get_reports(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all reports for current user"""
    result = await db.execute(
        select(Report)
        .where(Report.user_id == current_user.id)
        .order_by(Report.created_at.desc())
    )
    reports = result.scalars().all()
    return reports


@router.post("/", response_model=ReportResponse)
async def create_report(
    report_data: ReportCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new report"""
    report = Report(
        user_id=current_user.id,
        report_type=report_data.report_type,
        title=report_data.title,
        description=report_data.description,
        start_date=report_data.start_date,
        end_date=report_data.end_date
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    # Generate report in background
    background_tasks.add_task(
        generate_report_task,
        report.id,
        current_user.id,
        report_data.channel_ids
    )

    return report


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get specific report"""
    result = await db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.user_id == current_user.id
        )
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    return report


@router.get("/{report_id}/download/pdf")
async def download_pdf(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Download report as PDF"""
    result = await db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.user_id == current_user.id
        )
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    if not report.pdf_path or not os.path.exists(report.pdf_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PDF not yet generated"
        )

    return FileResponse(
        report.pdf_path,
        media_type="application/pdf",
        filename=f"{report.title.replace(' ', '_')}.pdf"
    )


@router.get("/{report_id}/download/excel")
async def download_excel(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Download report as Excel"""
    result = await db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.user_id == current_user.id
        )
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    if not report.excel_path or not os.path.exists(report.excel_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Excel file not yet generated"
        )

    return FileResponse(
        report.excel_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=f"{report.title.replace(' ', '_')}.xlsx"
    )


@router.delete("/{report_id}")
async def delete_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a report"""
    result = await db.execute(
        select(Report).where(
            Report.id == report_id,
            Report.user_id == current_user.id
        )
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    # Delete files if they exist
    if report.pdf_path and os.path.exists(report.pdf_path):
        os.remove(report.pdf_path)
    if report.excel_path and os.path.exists(report.excel_path):
        os.remove(report.excel_path)

    await db.delete(report)
    await db.commit()

    return {"message": "Report deleted"}


async def generate_report_task(
    report_id: int,
    user_id: int,
    channel_ids: List[int] = None
):
    """Background task to generate report"""
    from app.core.database import AsyncSessionLocal
    from datetime import datetime

    async with AsyncSessionLocal() as db:
        # Get report
        result = await db.execute(select(Report).where(Report.id == report_id))
        report = result.scalar_one_or_none()

        if not report:
            return

        report.generation_started_at = datetime.utcnow()

        try:
            # Get channel IDs if not provided
            if not channel_ids:
                ch_result = await db.execute(
                    select(Channel.id).where(Channel.user_id == user_id)
                )
                channel_ids = [row[0] for row in ch_result.fetchall()]

            # Get analytics
            analytics_service = AnalyticsService(db)
            ai_service = AIInsightsService(db)
            export_service = ExportService(db)

            start = report.start_date.date() if hasattr(report.start_date, 'date') else report.start_date
            end = report.end_date.date() if hasattr(report.end_date, 'date') else report.end_date

            # Gather report data
            overview = await analytics_service.get_overview(channel_ids, start, end)
            demographics = await analytics_service.get_audience_demographics(channel_ids)

            # Get top content
            content_result = await db.execute(
                select(Content)
                .where(Content.channel_id.in_(channel_ids))
                .order_by(Content.view_count.desc())
                .limit(20)
            )
            top_content = [
                {
                    "title": c.title,
                    "view_count": c.view_count,
                    "like_count": c.like_count,
                    "comment_count": c.comment_count,
                    "share_count": c.share_count,
                    "engagement_rate": c.engagement_rate
                }
                for c in content_result.scalars().all()
            ]

            # Generate AI insights
            insights = await ai_service.generate_performance_insights(
                channel_ids, start, end
            )

            # Prepare data for export
            report_data = {
                "overview": {
                    "total_views": overview.total_views,
                    "total_subscribers": overview.total_subscribers,
                    "engagement_rate": overview.engagement_rate,
                    "watch_time_hours": overview.watch_time_hours,
                    "views_change": overview.views_change,
                    "subscribers_change": overview.subscribers_change,
                    "engagement_change": overview.engagement_change,
                    "dates": overview.dates,
                    "daily_views": overview.daily_views,
                    "daily_subscribers": overview.daily_subscribers,
                    "daily_engagement": overview.daily_engagement
                },
                "demographics": {
                    "age_groups": demographics.age_groups,
                    "gender_distribution": demographics.gender_distribution,
                    "top_countries": demographics.top_countries,
                    "device_types": demographics.device_types
                },
                "top_content": top_content,
                "ai_insights": insights,
                "recommendations": [
                    i.get("ai_recommendation", "") for i in insights if i.get("ai_recommendation")
                ]
            }

            # Generate PDF
            pdf_path = await export_service.generate_pdf_report(report, report_data)
            report.pdf_path = pdf_path

            # Generate Excel
            excel_path = await export_service.generate_excel_report(report, report_data)
            report.excel_path = excel_path

            # Save AI insights
            report.ai_insights = json.dumps([i.get("description", "") for i in insights])
            report.ai_recommendations = json.dumps(report_data["recommendations"])
            report.report_data = json.dumps(report_data["overview"])

            report.is_generated = True
            report.generation_completed_at = datetime.utcnow()

            await db.commit()

        except Exception as e:
            report.is_generated = False
            await db.commit()
            raise e
