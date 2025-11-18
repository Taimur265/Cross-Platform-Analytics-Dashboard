from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Text, Float
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base


class InsightType(str, enum.Enum):
    PERFORMANCE = "performance"
    TREND = "trend"
    RECOMMENDATION = "recommendation"
    ALERT = "alert"
    OPPORTUNITY = "opportunity"
    BENCHMARK = "benchmark"


class Insight(Base):
    __tablename__ = "insights"

    id = Column(Integer, primary_key=True, index=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)

    insight_type = Column(Enum(InsightType), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)

    # Metrics related to insight
    metric_name = Column(String(100))
    metric_value = Column(Float)
    metric_change = Column(Float)
    benchmark_value = Column(Float)

    # AI-generated content
    ai_analysis = Column(Text)
    ai_recommendation = Column(Text)

    # Priority/importance
    priority = Column(Integer, default=5)  # 1-10, 10 being highest
    confidence_score = Column(Float, default=0.0)  # 0-1

    # Validity period
    valid_from = Column(DateTime, default=datetime.utcnow)
    valid_until = Column(DateTime)
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    channel = relationship("Channel")


# Need to import Boolean
from sqlalchemy import Boolean
