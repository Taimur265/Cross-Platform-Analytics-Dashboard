from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.channel import Channel, Platform
from app.schemas.channel import ChannelCreate, ChannelUpdate, ChannelResponse
from app.services.youtube_service import YouTubeService
from app.services.tiktok_service import TikTokService

router = APIRouter()


@router.get("/", response_model=List[ChannelResponse])
async def get_channels(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all channels for current user"""
    result = await db.execute(
        select(Channel).where(Channel.user_id == current_user.id)
    )
    channels = result.scalars().all()
    return channels


@router.post("/", response_model=ChannelResponse)
async def create_channel(
    channel_data: ChannelCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add a new channel"""
    # Check if channel already exists
    result = await db.execute(
        select(Channel).where(
            Channel.user_id == current_user.id,
            Channel.platform == channel_data.platform,
            Channel.platform_channel_id == channel_data.platform_channel_id
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Channel already connected"
        )

    channel = Channel(
        user_id=current_user.id,
        platform=channel_data.platform,
        platform_channel_id=channel_data.platform_channel_id,
        channel_name=channel_data.channel_name,
        channel_url=channel_data.channel_url,
        access_token=channel_data.access_token,
        refresh_token=channel_data.refresh_token
    )
    db.add(channel)
    await db.commit()
    await db.refresh(channel)

    return channel


@router.get("/{channel_id}", response_model=ChannelResponse)
async def get_channel(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get specific channel"""
    result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.user_id == current_user.id
        )
    )
    channel = result.scalar_one_or_none()

    if not channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found"
        )

    return channel


@router.patch("/{channel_id}", response_model=ChannelResponse)
async def update_channel(
    channel_id: int,
    channel_data: ChannelUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update channel settings"""
    result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.user_id == current_user.id
        )
    )
    channel = result.scalar_one_or_none()

    if not channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found"
        )

    if channel_data.channel_name is not None:
        channel.channel_name = channel_data.channel_name
    if channel_data.is_active is not None:
        channel.is_active = channel_data.is_active

    await db.commit()
    await db.refresh(channel)

    return channel


@router.delete("/{channel_id}")
async def delete_channel(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a channel"""
    result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.user_id == current_user.id
        )
    )
    channel = result.scalar_one_or_none()

    if not channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found"
        )

    await db.delete(channel)
    await db.commit()

    return {"message": "Channel deleted"}


@router.post("/{channel_id}/sync")
async def sync_channel(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Manually trigger channel data sync"""
    result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.user_id == current_user.id
        )
    )
    channel = result.scalar_one_or_none()

    if not channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found"
        )

    try:
        if channel.platform == Platform.YOUTUBE:
            service = YouTubeService(db)
        else:
            service = TikTokService(db)

        await service.sync_channel_data(channel)

        return {"message": "Sync completed", "last_synced": channel.last_synced_at}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sync failed: {str(e)}"
        )
