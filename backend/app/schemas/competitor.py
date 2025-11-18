from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.channel import Platform


class CompetitorCreate(BaseModel):
    platform: Platform
    platform_channel_id: str
    channel_name: str
    channel_url: Optional[str] = None


class CompetitorResponse(BaseModel):
    id: int
    platform: Platform
    channel_name: str
    channel_url: Optional[str] = None
    profile_image_url: Optional[str] = None
    subscriber_count: int
    total_views: int
    video_count: int
    avg_views_per_video: int
    engagement_rate: float
    last_synced_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class CompetitorBenchmark(BaseModel):
    competitor_id: int
    competitor_name: str

    # Metrics comparison (positive = you're ahead)
    subscriber_diff: int
    subscriber_diff_pct: float
    views_diff: int
    views_diff_pct: float
    engagement_diff: float
    engagement_diff_pct: float

    # Growth comparison
    your_growth_rate: float
    competitor_growth_rate: float

    # Content comparison
    avg_views_per_video_diff: int
    posting_frequency_diff: float


class CompetitorAnalysis(BaseModel):
    competitors: List[CompetitorResponse]
    benchmarks: List[CompetitorBenchmark]
    market_position: str
    opportunities: List[str]
    threats: List[str]
