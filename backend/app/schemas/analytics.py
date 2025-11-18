from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import date, datetime


class DateRangeRequest(BaseModel):
    start_date: date
    end_date: date


class AnalyticsOverview(BaseModel):
    total_views: int
    total_subscribers: int
    total_engagement: int
    engagement_rate: float
    watch_time_hours: float
    avg_view_duration: int

    # Period comparisons
    views_change: float
    subscribers_change: float
    engagement_change: float

    # Time series data
    dates: List[str]
    daily_views: List[int]
    daily_subscribers: List[int]
    daily_engagement: List[int]


class EngagementMetricsResponse(BaseModel):
    overall_rate: float
    like_rate: float
    comment_rate: float
    share_rate: float
    save_rate: float

    # Trend data
    dates: List[str]
    rates: List[float]

    # Comparison
    vs_previous_period: float
    vs_platform_average: float


class AudienceDemographicsResponse(BaseModel):
    age_groups: Dict[str, float]
    gender_distribution: Dict[str, float]
    top_countries: Dict[str, float]
    device_types: Dict[str, float]

    # Audience overlap (for cross-platform)
    platform_overlap: Optional[Dict[str, float]] = None


class OptimalPostingTime(BaseModel):
    day_of_week: str
    hour: int
    score: float
    avg_views: int
    avg_engagement: float


class PostingTimeRecommendation(BaseModel):
    best_times: List[OptimalPostingTime]
    worst_times: List[OptimalPostingTime]
    analysis: str


class PlatformComparison(BaseModel):
    youtube: Optional[AnalyticsOverview] = None
    tiktok: Optional[AnalyticsOverview] = None
    combined_reach: int
    audience_overlap_estimate: float
    platform_recommendations: List[str]
