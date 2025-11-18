from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.channel import Platform


class ChannelBase(BaseModel):
    platform: Platform
    channel_name: str
    channel_url: Optional[str] = None


class ChannelCreate(ChannelBase):
    platform_channel_id: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None


class ChannelUpdate(BaseModel):
    channel_name: Optional[str] = None
    is_active: Optional[bool] = None


class ChannelResponse(ChannelBase):
    id: int
    platform_channel_id: str
    profile_image_url: Optional[str] = None
    subscriber_count: int
    total_views: int
    video_count: int
    is_active: bool
    last_synced_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ChannelStats(BaseModel):
    channel_id: int
    platform: Platform
    subscriber_count: int
    total_views: int
    video_count: int
    engagement_rate: float
    growth_rate: float
