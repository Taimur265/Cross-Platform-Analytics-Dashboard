from fastapi import APIRouter
from app.api.routes import auth, channels, analytics, content, competitors, reports, insights

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(channels.router, prefix="/channels", tags=["Channels"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(content.router, prefix="/content", tags=["Content"])
api_router.include_router(competitors.router, prefix="/competitors", tags=["Competitors"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
api_router.include_router(insights.router, prefix="/insights", tags=["Insights"])
