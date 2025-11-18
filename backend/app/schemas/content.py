from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.content import ContentType


class ContentResponse(BaseModel):
    id: int
    platform_content_id: str
    content_type: ContentType
    title: str
    description: Optional[str] = None
    thumbnail_url: Optional[str] = None
    content_url: Optional[str] = None
    duration_seconds: Optional[int] = None
    published_at: Optional[datetime] = None
    view_count: int
    like_count: int
    comment_count: int
    share_count: int
    engagement_rate: float

    class Config:
        from_attributes = True


class ContentAnalyticsResponse(BaseModel):
    content_id: int
    title: str
    dates: List[str]
    views: List[int]
    likes: List[int]
    comments: List[int]
    shares: List[int]
    avg_view_duration: List[int]
    retention_curve: List[float]


class ContentPerformance(BaseModel):
    total_views: int
    total_likes: int
    total_comments: int
    total_shares: int
    avg_engagement_rate: float
    top_performing: List[ContentResponse]
    recent_content: List[ContentResponse]
