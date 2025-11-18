from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base


class ReportType(str, enum.Enum):
    PERFORMANCE = "performance"
    AUDIENCE = "audience"
    COMPETITOR = "competitor"
    CONTENT = "content"
    COMPREHENSIVE = "comprehensive"


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    report_type = Column(Enum(ReportType), nullable=False)

    # Report metadata
    title = Column(String(255), nullable=False)
    description = Column(Text)

    # Date range for report
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)

    # File paths for exports
    pdf_path = Column(String(500))
    excel_path = Column(String(500))

    # Report content (JSON - cached data for quick access)
    report_data = Column(Text)

    # AI-generated insights
    ai_insights = Column(Text)
    ai_recommendations = Column(Text)

    # Status
    is_generated = Column(Boolean, default=False)
    generation_started_at = Column(DateTime)
    generation_completed_at = Column(DateTime)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="reports")
