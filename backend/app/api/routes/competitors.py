from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.channel import Channel
from app.models.competitor import Competitor
from app.schemas.competitor import (
    CompetitorCreate, CompetitorResponse,
    CompetitorBenchmark, CompetitorAnalysis
)
from app.services.ai_insights_service import AIInsightsService

router = APIRouter()


@router.get("/", response_model=List[CompetitorResponse])
async def get_competitors(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all competitors for current user"""
    result = await db.execute(
        select(Competitor).where(Competitor.user_id == current_user.id)
    )
    competitors = result.scalars().all()
    return competitors


@router.post("/", response_model=CompetitorResponse)
async def add_competitor(
    competitor_data: CompetitorCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add a competitor to track"""
    # Check if already tracking
    result = await db.execute(
        select(Competitor).where(
            Competitor.user_id == current_user.id,
            Competitor.platform == competitor_data.platform,
            Competitor.platform_channel_id == competitor_data.platform_channel_id
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already tracking this competitor"
        )

    competitor = Competitor(
        user_id=current_user.id,
        platform=competitor_data.platform,
        platform_channel_id=competitor_data.platform_channel_id,
        channel_name=competitor_data.channel_name,
        channel_url=competitor_data.channel_url
    )
    db.add(competitor)
    await db.commit()
    await db.refresh(competitor)

    return competitor


@router.delete("/{competitor_id}")
async def delete_competitor(
    competitor_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Stop tracking a competitor"""
    result = await db.execute(
        select(Competitor).where(
            Competitor.id == competitor_id,
            Competitor.user_id == current_user.id
        )
    )
    competitor = result.scalar_one_or_none()

    if not competitor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competitor not found"
        )

    await db.delete(competitor)
    await db.commit()

    return {"message": "Competitor removed"}


@router.get("/benchmark", response_model=List[CompetitorBenchmark])
async def get_benchmarks(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get benchmark comparison against competitors"""
    # Get user's channel
    channel_result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.user_id == current_user.id
        )
    )
    channel = channel_result.scalar_one_or_none()

    if not channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found"
        )

    # Get competitors on same platform
    comp_result = await db.execute(
        select(Competitor).where(
            Competitor.user_id == current_user.id,
            Competitor.platform == channel.platform
        )
    )
    competitors = comp_result.scalars().all()

    benchmarks = []
    for comp in competitors:
        # Calculate differences
        sub_diff = channel.subscriber_count - comp.subscriber_count
        sub_pct = (sub_diff / max(comp.subscriber_count, 1)) * 100

        views_diff = channel.total_views - comp.total_views
        views_pct = (views_diff / max(comp.total_views, 1)) * 100

        # Engagement comparison (would need actual engagement data)
        engagement_diff = 0
        engagement_pct = 0

        benchmarks.append(CompetitorBenchmark(
            competitor_id=comp.id,
            competitor_name=comp.channel_name,
            subscriber_diff=sub_diff,
            subscriber_diff_pct=round(sub_pct, 2),
            views_diff=views_diff,
            views_diff_pct=round(views_pct, 2),
            engagement_diff=engagement_diff,
            engagement_diff_pct=engagement_pct,
            your_growth_rate=0,  # Would need historical data
            competitor_growth_rate=0,
            avg_views_per_video_diff=0,
            posting_frequency_diff=0
        ))

    return benchmarks


@router.get("/analysis", response_model=CompetitorAnalysis)
async def get_competitor_analysis(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI-powered competitor analysis"""
    # Get channel
    channel_result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.user_id == current_user.id
        )
    )
    channel = channel_result.scalar_one_or_none()

    if not channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found"
        )

    # Get competitors
    comp_result = await db.execute(
        select(Competitor).where(
            Competitor.user_id == current_user.id,
            Competitor.platform == channel.platform
        )
    )
    competitors = list(comp_result.scalars().all())

    # Get benchmarks
    benchmarks = []
    opportunities = []
    threats = []

    for comp in competitors:
        sub_diff = channel.subscriber_count - comp.subscriber_count
        sub_pct = (sub_diff / max(comp.subscriber_count, 1)) * 100

        views_diff = channel.total_views - comp.total_views
        views_pct = (views_diff / max(comp.total_views, 1)) * 100

        benchmarks.append(CompetitorBenchmark(
            competitor_id=comp.id,
            competitor_name=comp.channel_name,
            subscriber_diff=sub_diff,
            subscriber_diff_pct=round(sub_pct, 2),
            views_diff=views_diff,
            views_diff_pct=round(views_pct, 2),
            engagement_diff=0,
            engagement_diff_pct=0,
            your_growth_rate=0,
            competitor_growth_rate=0,
            avg_views_per_video_diff=0,
            posting_frequency_diff=0
        ))

        # Identify opportunities and threats
        if sub_pct < -50:
            threats.append(f"{comp.channel_name} has significantly more subscribers")
        elif sub_pct > 50:
            opportunities.append(f"You're outperforming {comp.channel_name} in subscribers")

        if views_pct < -50:
            threats.append(f"{comp.channel_name} has much higher total views")

    # Determine market position
    if not competitors:
        market_position = "No competitors tracked"
    else:
        avg_sub_diff = sum(b.subscriber_diff_pct for b in benchmarks) / len(benchmarks)
        if avg_sub_diff > 20:
            market_position = "Market leader"
        elif avg_sub_diff > 0:
            market_position = "Above average"
        elif avg_sub_diff > -20:
            market_position = "Average performer"
        else:
            market_position = "Growing challenger"

    return CompetitorAnalysis(
        competitors=competitors,
        benchmarks=benchmarks,
        market_position=market_position,
        opportunities=opportunities or ["Continue growing your content library"],
        threats=threats or ["No significant threats identified"]
    )
