from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
from datetime import date, timedelta

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.channel import Channel, Platform
from app.schemas.analytics import (
    AnalyticsOverview, EngagementMetricsResponse,
    AudienceDemographicsResponse, PostingTimeRecommendation,
    PlatformComparison
)
from app.services.analytics_service import AnalyticsService

router = APIRouter()


@router.get("/overview", response_model=AnalyticsOverview)
async def get_analytics_overview(
    start_date: date = Query(default=None),
    end_date: date = Query(default=None),
    channel_ids: Optional[List[int]] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get analytics overview for user's channels"""
    # Default date range: last 30 days
    if not end_date:
        end_date = date.today()
    if not start_date:
        start_date = end_date - timedelta(days=30)

    # Get user's channel IDs if not specified
    if not channel_ids:
        result = await db.execute(
            select(Channel.id).where(Channel.user_id == current_user.id)
        )
        channel_ids = [row[0] for row in result.fetchall()]

    if not channel_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No channels found"
        )

    service = AnalyticsService(db)
    return await service.get_overview(channel_ids, start_date, end_date)


@router.get("/engagement", response_model=EngagementMetricsResponse)
async def get_engagement_metrics(
    start_date: date = Query(default=None),
    end_date: date = Query(default=None),
    channel_ids: Optional[List[int]] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed engagement metrics"""
    if not end_date:
        end_date = date.today()
    if not start_date:
        start_date = end_date - timedelta(days=30)

    if not channel_ids:
        result = await db.execute(
            select(Channel.id).where(Channel.user_id == current_user.id)
        )
        channel_ids = [row[0] for row in result.fetchall()]

    service = AnalyticsService(db)
    return await service.get_engagement_metrics(channel_ids, start_date, end_date)


@router.get("/demographics", response_model=AudienceDemographicsResponse)
async def get_audience_demographics(
    channel_ids: Optional[List[int]] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get audience demographics data"""
    if not channel_ids:
        result = await db.execute(
            select(Channel.id).where(Channel.user_id == current_user.id)
        )
        channel_ids = [row[0] for row in result.fetchall()]

    service = AnalyticsService(db)
    return await service.get_audience_demographics(channel_ids)


@router.get("/optimal-times", response_model=PostingTimeRecommendation)
async def get_optimal_posting_times(
    channel_ids: Optional[List[int]] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get optimal posting time recommendations"""
    if not channel_ids:
        result = await db.execute(
            select(Channel.id).where(Channel.user_id == current_user.id)
        )
        channel_ids = [row[0] for row in result.fetchall()]

    service = AnalyticsService(db)
    return await service.get_optimal_posting_times(channel_ids)


@router.get("/platform-comparison", response_model=PlatformComparison)
async def compare_platforms(
    start_date: date = Query(default=None),
    end_date: date = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Compare performance across YouTube and TikTok"""
    if not end_date:
        end_date = date.today()
    if not start_date:
        start_date = end_date - timedelta(days=30)

    # Get channels by platform
    yt_result = await db.execute(
        select(Channel.id).where(
            Channel.user_id == current_user.id,
            Channel.platform == Platform.YOUTUBE
        )
    )
    youtube_ids = [row[0] for row in yt_result.fetchall()]

    tt_result = await db.execute(
        select(Channel.id).where(
            Channel.user_id == current_user.id,
            Channel.platform == Platform.TIKTOK
        )
    )
    tiktok_ids = [row[0] for row in tt_result.fetchall()]

    service = AnalyticsService(db)

    youtube_overview = None
    tiktok_overview = None

    if youtube_ids:
        youtube_overview = await service.get_overview(youtube_ids, start_date, end_date)

    if tiktok_ids:
        tiktok_overview = await service.get_overview(tiktok_ids, start_date, end_date)

    # Calculate combined metrics
    combined_reach = 0
    if youtube_overview:
        combined_reach += youtube_overview.total_views
    if tiktok_overview:
        combined_reach += tiktok_overview.total_views

    # Estimate audience overlap
    overlap = 0.0
    if youtube_ids and tiktok_ids:
        overlap_data = await service.calculate_audience_overlap(youtube_ids, tiktok_ids)
        overlap = overlap_data.get("overlap_estimate", 0.0)

    # Generate recommendations
    recommendations = []
    if youtube_overview and tiktok_overview:
        if youtube_overview.engagement_rate > tiktok_overview.engagement_rate:
            recommendations.append("Your YouTube audience is more engaged. Consider creating more YouTube-first content.")
        else:
            recommendations.append("Your TikTok audience is more engaged. Focus on short-form content.")

        if youtube_overview.total_views > tiktok_overview.total_views * 2:
            recommendations.append("YouTube drives most of your views. Consider cross-promoting to grow TikTok.")
        elif tiktok_overview.total_views > youtube_overview.total_views * 2:
            recommendations.append("TikTok is outperforming YouTube. Repurpose top TikToks as YouTube Shorts.")

    return PlatformComparison(
        youtube=youtube_overview,
        tiktok=tiktok_overview,
        combined_reach=combined_reach,
        audience_overlap_estimate=overlap,
        platform_recommendations=recommendations
    )


@router.get("/audience-overlap")
async def get_audience_overlap(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze audience overlap between platforms"""
    # Get channels by platform
    yt_result = await db.execute(
        select(Channel.id).where(
            Channel.user_id == current_user.id,
            Channel.platform == Platform.YOUTUBE
        )
    )
    youtube_ids = [row[0] for row in yt_result.fetchall()]

    tt_result = await db.execute(
        select(Channel.id).where(
            Channel.user_id == current_user.id,
            Channel.platform == Platform.TIKTOK
        )
    )
    tiktok_ids = [row[0] for row in tt_result.fetchall()]

    if not youtube_ids or not tiktok_ids:
        return {
            "overlap_estimate": 0,
            "message": "Need both YouTube and TikTok channels connected for overlap analysis"
        }

    service = AnalyticsService(db)
    return await service.calculate_audience_overlap(youtube_ids, tiktok_ids)
