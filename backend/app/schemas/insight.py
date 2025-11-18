from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.insight import InsightType


class InsightResponse(BaseModel):
    id: int
    channel_id: int
    insight_type: InsightType
    title: str
    description: str
    metric_name: Optional[str] = None
    metric_value: Optional[float] = None
    metric_change: Optional[float] = None
    benchmark_value: Optional[float] = None
    ai_analysis: Optional[str] = None
    ai_recommendation: Optional[str] = None
    priority: int
    confidence_score: float
    valid_from: datetime
    valid_until: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class InsightSummary(BaseModel):
    total_insights: int
    high_priority_count: int
    insights_by_type: dict
    top_insights: List[InsightResponse]


class AIInsightRequest(BaseModel):
    channel_ids: List[int]
    start_date: datetime
    end_date: datetime
    focus_areas: Optional[List[str]] = None
