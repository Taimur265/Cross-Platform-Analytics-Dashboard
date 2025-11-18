from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text, Date
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class ChannelAnalytics(Base):
    __tablename__ = "channel_analytics"

    id = Column(Integer, primary_key=True, index=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    date = Column(Date, nullable=False)

    # Views and engagement
    views = Column(Integer, default=0)
    watch_time_minutes = Column(Integer, default=0)
    avg_view_duration_seconds = Column(Integer, default=0)

    # Subscriber metrics
    subscribers_gained = Column(Integer, default=0)
    subscribers_lost = Column(Integer, default=0)
    net_subscribers = Column(Integer, default=0)

    # Engagement metrics
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)

    # Traffic sources (JSON)
    traffic_sources = Column(Text)

    # Revenue (if monetized)
    estimated_revenue = Column(Float, default=0.0)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    channel = relationship("Channel", back_populates="analytics")


class ContentAnalytics(Base):
    __tablename__ = "content_analytics"

    id = Column(Integer, primary_key=True, index=True)
    content_id = Column(Integer, ForeignKey("content.id"), nullable=False)
    date = Column(Date, nullable=False)

    # View metrics
    views = Column(Integer, default=0)
    unique_viewers = Column(Integer, default=0)
    avg_view_duration_seconds = Column(Integer, default=0)
    avg_percentage_viewed = Column(Float, default=0.0)

    # Engagement
    likes = Column(Integer, default=0)
    dislikes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)

    # Click metrics
    click_through_rate = Column(Float, default=0.0)
    impressions = Column(Integer, default=0)

    # Retention data (JSON - timestamps with retention %)
    retention_data = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    content = relationship("Content", back_populates="analytics")


class AudienceDemographics(Base):
    __tablename__ = "audience_demographics"

    id = Column(Integer, primary_key=True, index=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    date = Column(Date, nullable=False)

    # Age groups (JSON - {"18-24": 25, "25-34": 35, ...})
    age_groups = Column(Text)

    # Gender distribution (JSON - {"male": 60, "female": 38, "other": 2})
    gender_distribution = Column(Text)

    # Geographic distribution (JSON - {"US": 40, "UK": 15, ...})
    geography = Column(Text)

    # Device types (JSON - {"mobile": 60, "desktop": 30, "tablet": 10})
    device_types = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    channel = relationship("Channel", back_populates="audience_demographics")


class EngagementMetrics(Base):
    __tablename__ = "engagement_metrics"

    id = Column(Integer, primary_key=True, index=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    date = Column(Date, nullable=False)

    # Overall engagement rate
    engagement_rate = Column(Float, default=0.0)

    # Breakdown
    like_rate = Column(Float, default=0.0)
    comment_rate = Column(Float, default=0.0)
    share_rate = Column(Float, default=0.0)
    save_rate = Column(Float, default=0.0)

    # Comparison to average
    engagement_vs_average = Column(Float, default=0.0)

    created_at = Column(DateTime, default=datetime.utcnow)

    channel = relationship("Channel")
