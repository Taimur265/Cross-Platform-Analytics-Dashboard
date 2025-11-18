from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum, Text, Float
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base


class ContentType(str, enum.Enum):
    VIDEO = "video"
    SHORT = "short"
    LIVE = "live"
    POST = "post"


class Content(Base):
    __tablename__ = "content"

    id = Column(Integer, primary_key=True, index=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    platform_content_id = Column(String(255), nullable=False)
    content_type = Column(Enum(ContentType), nullable=False)

    # Content metadata
    title = Column(String(500), nullable=False)
    description = Column(Text)
    thumbnail_url = Column(String(500))
    content_url = Column(String(500))
    duration_seconds = Column(Integer)

    # Publishing info
    published_at = Column(DateTime)
    is_public = Column(Boolean, default=True)

    # Cached metrics
    view_count = Column(Integer, default=0)
    like_count = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    share_count = Column(Integer, default=0)

    # Engagement calculations
    engagement_rate = Column(Float, default=0.0)

    # Tags and categories
    tags = Column(Text)  # JSON string
    category = Column(String(255))

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    channel = relationship("Channel", back_populates="content")
    analytics = relationship("ContentAnalytics", back_populates="content", cascade="all, delete-orphan")
