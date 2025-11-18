from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Enum, Date
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base
from app.models.channel import Platform


class Competitor(Base):
    __tablename__ = "competitors"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    platform = Column(Enum(Platform), nullable=False)

    # Competitor info
    platform_channel_id = Column(String(255), nullable=False)
    channel_name = Column(String(255), nullable=False)
    channel_url = Column(String(500))
    profile_image_url = Column(String(500))

    # Current stats (cached)
    subscriber_count = Column(Integer, default=0)
    total_views = Column(Integer, default=0)
    video_count = Column(Integer, default=0)
    avg_views_per_video = Column(Integer, default=0)
    engagement_rate = Column(Float, default=0.0)

    # Tracking metadata
    is_active = Column(Boolean, default=True)
    last_synced_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="competitors")
    metrics = relationship("CompetitorMetrics", back_populates="competitor", cascade="all, delete-orphan")


# Need to import Boolean
from sqlalchemy import Boolean


class CompetitorMetrics(Base):
    __tablename__ = "competitor_metrics"

    id = Column(Integer, primary_key=True, index=True)
    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=False)
    date = Column(Date, nullable=False)

    # Metrics snapshot
    subscriber_count = Column(Integer, default=0)
    subscriber_change = Column(Integer, default=0)
    total_views = Column(Integer, default=0)
    views_change = Column(Integer, default=0)
    video_count = Column(Integer, default=0)
    videos_published = Column(Integer, default=0)

    # Engagement
    avg_engagement_rate = Column(Float, default=0.0)
    avg_views_per_video = Column(Integer, default=0)

    # Content performance
    top_video_views = Column(Integer, default=0)
    avg_video_duration = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    competitor = relationship("Competitor", back_populates="metrics")
