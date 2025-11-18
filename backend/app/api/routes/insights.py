from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Optional
from datetime import date, timedelta

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.channel import Channel
from app.models.insight import Insight
from app.schemas.insight import InsightResponse, InsightSummary, AIInsightRequest
from app.services.ai_insights_service import AIInsightsService

router = APIRouter()


@router.get("/", response_model=List[InsightResponse])
async def get_insights(
    channel_id: Optional[int] = Query(default=None),
    insight_type: Optional[str] = Query(default=None),
    limit: int = Query(default=20, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get insights for user's channels"""
    # Get channel IDs
    if channel_id:
        # Verify ownership
        result = await db.execute(
            select(Channel).where(
                Channel.id == channel_id,
                Channel.user_id == current_user.id
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Channel not found"
            )
        channel_ids = [channel_id]
    else:
        result = await db.execute(
            select(Channel.id).where(Channel.user_id == current_user.id)
        )
        channel_ids = [row[0] for row in result.fetchall()]

    # Build query
    query = select(Insight).where(
        Insight.channel_id.in_(channel_ids),
        Insight.is_active == True
    )

    if insight_type:
        query = query.where(Insight.insight_type == insight_type)

    query = query.order_by(desc(Insight.priority), desc(Insight.created_at)).limit(limit)

    result = await db.execute(query)
    insights = result.scalars().all()

    return insights


@router.get("/summary", response_model=InsightSummary)
async def get_insights_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get summary of all insights"""
    # Get channel IDs
    result = await db.execute(
        select(Channel.id).where(Channel.user_id == current_user.id)
    )
    channel_ids = [row[0] for row in result.fetchall()]

    # Get all active insights
    result = await db.execute(
        select(Insight).where(
            Insight.channel_id.in_(channel_ids),
            Insight.is_active == True
        )
    )
    insights = result.scalars().all()

    # Calculate summary
    total = len(insights)
    high_priority = sum(1 for i in insights if i.priority >= 7)

    # Group by type
    by_type = {}
    for insight in insights:
        type_name = insight.insight_type.value
        by_type[type_name] = by_type.get(type_name, 0) + 1

    # Top insights
    top_insights = sorted(insights, key=lambda x: x.priority, reverse=True)[:5]

    return InsightSummary(
        total_insights=total,
        high_priority_count=high_priority,
        insights_by_type=by_type,
        top_insights=top_insights
    )


@router.post("/generate")
async def generate_insights(
    request: AIInsightRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Manually trigger AI insight generation"""
    # Verify channel ownership
    for channel_id in request.channel_ids:
        result = await db.execute(
            select(Channel).where(
                Channel.id == channel_id,
                Channel.user_id == current_user.id
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Channel {channel_id} not found"
            )

    service = AIInsightsService(db)

    start = request.start_date.date() if hasattr(request.start_date, 'date') else request.start_date
    end = request.end_date.date() if hasattr(request.end_date, 'date') else request.end_date

    # Generate insights
    insights = await service.generate_performance_insights(
        request.channel_ids,
        start,
        end
    )

    # Get recommendations
    recommendations = []
    for channel_id in request.channel_ids:
        recs = await service.generate_content_recommendations(channel_id)
        recommendations.extend(recs)

    # Save insights
    for channel_id in request.channel_ids:
        await service.save_insights(channel_id, insights)

    return {
        "insights_generated": len(insights),
        "recommendations_generated": len(recommendations),
        "insights": insights,
        "recommendations": recommendations
    }


@router.get("/predictions")
async def get_predictions(
    channel_id: int,
    days: int = Query(default=30, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get growth predictions for a channel"""
    # Verify ownership
    result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.user_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found"
        )

    service = AIInsightsService(db)
    predictions = await service.predict_growth(channel_id, days)

    return predictions


@router.delete("/{insight_id}")
async def dismiss_insight(
    insight_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Dismiss/deactivate an insight"""
    # Get user's channel IDs
    result = await db.execute(
        select(Channel.id).where(Channel.user_id == current_user.id)
    )
    channel_ids = [row[0] for row in result.fetchall()]

    # Find insight
    result = await db.execute(
        select(Insight).where(
            Insight.id == insight_id,
            Insight.channel_id.in_(channel_ids)
        )
    )
    insight = result.scalar_one_or_none()

    if not insight:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Insight not found"
        )

    insight.is_active = False
    await db.commit()

    return {"message": "Insight dismissed"}
