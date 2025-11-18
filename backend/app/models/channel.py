from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base


class Platform(str, enum.Enum):
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"


class Channel(Base):
    __tablename__ = "channels"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    platform = Column(Enum(Platform), nullable=False)
    platform_channel_id = Column(String(255), nullable=False)
    channel_name = Column(String(255), nullable=False)
    channel_url = Column(String(500))
    profile_image_url = Column(String(500))

    # OAuth tokens for API access
    access_token = Column(String(1000))
    refresh_token = Column(String(1000))
    token_expires_at = Column(DateTime)

    # Channel stats (cached)
    subscriber_count = Column(Integer, default=0)
    total_views = Column(Integer, default=0)
    video_count = Column(Integer, default=0)

    is_active = Column(Boolean, default=True)
    last_synced_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="channels")
    content = relationship("Content", back_populates="channel", cascade="all, delete-orphan")
    analytics = relationship("ChannelAnalytics", back_populates="channel", cascade="all, delete-orphan")
    audience_demographics = relationship("AudienceDemographics", back_populates="channel", cascade="all, delete-orphan")
