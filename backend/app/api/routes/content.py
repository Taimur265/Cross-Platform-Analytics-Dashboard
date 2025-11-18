from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Optional

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.channel import Channel
from app.models.content import Content
from app.schemas.content import ContentResponse, ContentPerformance

router = APIRouter()


@router.get("/", response_model=List[ContentResponse])
async def get_content(
    channel_id: Optional[int] = Query(default=None),
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0),
    sort_by: str = Query(default="published_at"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get content for user's channels"""
    # Get user's channel IDs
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
    query = select(Content).where(Content.channel_id.in_(channel_ids))

    # Sort
    if sort_by == "views":
        query = query.order_by(desc(Content.view_count))
    elif sort_by == "engagement":
        query = query.order_by(desc(Content.engagement_rate))
    elif sort_by == "likes":
        query = query.order_by(desc(Content.like_count))
    else:
        query = query.order_by(desc(Content.published_at))

    query = query.offset(offset).limit(limit)

    result = await db.execute(query)
    content = result.scalars().all()

    return content


@router.get("/top", response_model=List[ContentResponse])
async def get_top_content(
    limit: int = Query(default=10, le=50),
    channel_ids: Optional[List[int]] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get top performing content"""
    if not channel_ids:
        result = await db.execute(
            select(Channel.id).where(Channel.user_id == current_user.id)
        )
        channel_ids = [row[0] for row in result.fetchall()]

    result = await db.execute(
        select(Content)
        .where(Content.channel_id.in_(channel_ids))
        .order_by(desc(Content.view_count))
        .limit(limit)
    )
    content = result.scalars().all()

    return content


@router.get("/performance", response_model=ContentPerformance)
async def get_content_performance(
    channel_ids: Optional[List[int]] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get content performance summary"""
    if not channel_ids:
        result = await db.execute(
            select(Channel.id).where(Channel.user_id == current_user.id)
        )
        channel_ids = [row[0] for row in result.fetchall()]

    result = await db.execute(
        select(Content).where(Content.channel_id.in_(channel_ids))
    )
    all_content = result.scalars().all()

    if not all_content:
        return ContentPerformance(
            total_views=0,
            total_likes=0,
            total_comments=0,
            total_shares=0,
            avg_engagement_rate=0,
            top_performing=[],
            recent_content=[]
        )

    total_views = sum(c.view_count for c in all_content)
    total_likes = sum(c.like_count for c in all_content)
    total_comments = sum(c.comment_count for c in all_content)
    total_shares = sum(c.share_count for c in all_content)
    avg_engagement = sum(c.engagement_rate for c in all_content) / len(all_content)

    # Top performing (by views)
    top_performing = sorted(all_content, key=lambda x: x.view_count, reverse=True)[:5]

    # Recent content
    recent_content = sorted(
        [c for c in all_content if c.published_at],
        key=lambda x: x.published_at,
        reverse=True
    )[:5]

    return ContentPerformance(
        total_views=total_views,
        total_likes=total_likes,
        total_comments=total_comments,
        total_shares=total_shares,
        avg_engagement_rate=round(avg_engagement, 2),
        top_performing=top_performing,
        recent_content=recent_content
    )


@router.get("/{content_id}", response_model=ContentResponse)
async def get_content_item(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get specific content item"""
    # Get user's channel IDs
    result = await db.execute(
        select(Channel.id).where(Channel.user_id == current_user.id)
    )
    channel_ids = [row[0] for row in result.fetchall()]

    result = await db.execute(
        select(Content).where(
            Content.id == content_id,
            Content.channel_id.in_(channel_ids)
        )
    )
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found"
        )

    return content
