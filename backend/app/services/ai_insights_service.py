from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import json
import openai
from sklearn.linear_model import LinearRegression
import numpy as np

from app.core.config import settings
from app.models.channel import Channel
from app.models.content import Content
from app.models.analytics import ChannelAnalytics
from app.models.insight import Insight, InsightType
from app.models.competitor import Competitor


class AIInsightsService:
    """Service for generating AI-powered insights and recommendations"""

    def __init__(self, db: AsyncSession):
        self.db = db
        if settings.OPENAI_API_KEY:
            openai.api_key = settings.OPENAI_API_KEY

    async def generate_performance_insights(
        self,
        channel_ids: List[int],
        start_date: date,
        end_date: date
    ) -> List[Dict[str, Any]]:
        """Generate AI insights for channel performance"""
        # Fetch analytics data
        result = await self.db.execute(
            select(ChannelAnalytics).where(
                and_(
                    ChannelAnalytics.channel_id.in_(channel_ids),
                    ChannelAnalytics.date >= start_date,
                    ChannelAnalytics.date <= end_date
                )
            ).order_by(ChannelAnalytics.date)
        )
        analytics = result.scalars().all()

        if not analytics:
            return []

        insights = []

        # Trend analysis
        views_trend = self._analyze_trend([a.views for a in analytics])
        if views_trend["direction"] != "stable":
            insights.append({
                "type": InsightType.TREND,
                "title": f"Views are {views_trend['direction']}",
                "description": (
                    f"Your views have {'increased' if views_trend['direction'] == 'up' else 'decreased'} "
                    f"by {abs(views_trend['change']):.1f}% over this period."
                ),
                "metric_name": "views",
                "metric_change": views_trend["change"],
                "priority": 8 if abs(views_trend["change"]) > 20 else 5
            })

        # Engagement analysis
        engagement_rates = []
        for a in analytics:
            if a.views > 0:
                rate = ((a.likes + a.comments + a.shares) / a.views) * 100
                engagement_rates.append(rate)

        if engagement_rates:
            avg_engagement = sum(engagement_rates) / len(engagement_rates)
            if avg_engagement < 2:
                insights.append({
                    "type": InsightType.ALERT,
                    "title": "Low engagement rate detected",
                    "description": (
                        f"Your average engagement rate is {avg_engagement:.2f}%, "
                        "which is below the typical benchmark of 2-3%."
                    ),
                    "metric_name": "engagement_rate",
                    "metric_value": avg_engagement,
                    "benchmark_value": 2.5,
                    "priority": 7
                })
            elif avg_engagement > 5:
                insights.append({
                    "type": InsightType.PERFORMANCE,
                    "title": "Excellent engagement rate",
                    "description": (
                        f"Your engagement rate of {avg_engagement:.2f}% "
                        "significantly exceeds industry standards."
                    ),
                    "metric_name": "engagement_rate",
                    "metric_value": avg_engagement,
                    "benchmark_value": 2.5,
                    "priority": 6
                })

        # Content performance patterns
        content_result = await self.db.execute(
            select(Content).where(
                Content.channel_id.in_(channel_ids)
            ).order_by(Content.view_count.desc())
        )
        content = content_result.scalars().all()

        if len(content) >= 5:
            top_content = content[:5]
            bottom_content = content[-5:]

            # Analyze what makes top content successful
            top_avg_duration = sum(c.duration_seconds or 0 for c in top_content) / 5
            bottom_avg_duration = sum(c.duration_seconds or 0 for c in bottom_content) / 5

            if top_avg_duration > 0 and abs(top_avg_duration - bottom_avg_duration) > 60:
                optimal_length = "longer" if top_avg_duration > bottom_avg_duration else "shorter"
                insights.append({
                    "type": InsightType.RECOMMENDATION,
                    "title": f"Consider making {optimal_length} content",
                    "description": (
                        f"Your top-performing content averages {int(top_avg_duration)}s, "
                        f"while lower-performing content averages {int(bottom_avg_duration)}s."
                    ),
                    "metric_name": "duration",
                    "metric_value": top_avg_duration,
                    "priority": 6
                })

        # Add AI-generated analysis if OpenAI is configured
        if settings.OPENAI_API_KEY and insights:
            ai_analysis = await self._get_ai_analysis(analytics, insights)
            for insight in insights:
                insight["ai_analysis"] = ai_analysis.get("analysis", "")
                insight["ai_recommendation"] = ai_analysis.get("recommendations", "")

        return insights

    async def generate_content_recommendations(
        self,
        channel_id: int
    ) -> List[Dict[str, Any]]:
        """Generate AI recommendations for content strategy"""
        # Get recent content
        result = await self.db.execute(
            select(Content).where(
                Content.channel_id == channel_id
            ).order_by(Content.published_at.desc()).limit(50)
        )
        content = result.scalars().all()

        if not content:
            return []

        recommendations = []

        # Analyze posting frequency
        if len(content) >= 2:
            dates = [c.published_at for c in content if c.published_at]
            if len(dates) >= 2:
                intervals = []
                for i in range(1, len(dates)):
                    interval = (dates[i-1] - dates[i]).days
                    intervals.append(interval)

                avg_interval = sum(intervals) / len(intervals)

                if avg_interval > 7:
                    recommendations.append({
                        "type": InsightType.RECOMMENDATION,
                        "title": "Consider posting more frequently",
                        "description": (
                            f"You're posting every {avg_interval:.0f} days on average. "
                            "More frequent posting can help maintain audience engagement."
                        ),
                        "priority": 7
                    })
                elif avg_interval < 1:
                    recommendations.append({
                        "type": InsightType.RECOMMENDATION,
                        "title": "Consider spacing out your content",
                        "description": (
                            "You're posting multiple times per day. "
                            "This might overwhelm your audience and reduce individual post visibility."
                        ),
                        "priority": 6
                    })

        # Analyze content types
        content_types = {}
        for c in content:
            ct = c.content_type.value
            if ct not in content_types:
                content_types[ct] = {"count": 0, "views": 0, "engagement": 0}
            content_types[ct]["count"] += 1
            content_types[ct]["views"] += c.view_count
            content_types[ct]["engagement"] += c.engagement_rate

        best_type = max(
            content_types.items(),
            key=lambda x: x[1]["views"] / max(x[1]["count"], 1),
            default=None
        )

        if best_type:
            type_name, stats = best_type
            avg_views = stats["views"] / max(stats["count"], 1)
            recommendations.append({
                "type": InsightType.OPPORTUNITY,
                "title": f"Focus on {type_name} content",
                "description": (
                    f"Your {type_name} content averages {int(avg_views)} views, "
                    "which outperforms other content types."
                ),
                "priority": 6
            })

        return recommendations

    async def predict_growth(
        self,
        channel_id: int,
        days_ahead: int = 30
    ) -> Dict[str, Any]:
        """Predict future growth based on historical data"""
        # Get historical analytics
        result = await self.db.execute(
            select(ChannelAnalytics).where(
                ChannelAnalytics.channel_id == channel_id
            ).order_by(ChannelAnalytics.date.desc()).limit(90)
        )
        analytics = list(result.scalars().all())
        analytics.reverse()  # Chronological order

        if len(analytics) < 7:
            return {
                "prediction": None,
                "message": "Not enough historical data for prediction"
            }

        # Prepare data for regression
        X = np.array(range(len(analytics))).reshape(-1, 1)
        y_views = np.array([a.views for a in analytics])
        y_subs = np.array([a.subscribers_gained or 0 for a in analytics])

        # Train models
        views_model = LinearRegression()
        views_model.fit(X, y_views)

        subs_model = LinearRegression()
        subs_model.fit(X, y_subs)

        # Predict future values
        future_X = np.array(range(len(analytics), len(analytics) + days_ahead)).reshape(-1, 1)
        predicted_views = views_model.predict(future_X)
        predicted_subs = subs_model.predict(future_X)

        # Calculate confidence based on R² score
        views_r2 = views_model.score(X, y_views)
        subs_r2 = subs_model.score(X, y_subs)

        return {
            "predicted_total_views": int(sum(max(0, v) for v in predicted_views)),
            "predicted_total_subscribers": int(sum(max(0, s) for s in predicted_subs)),
            "views_confidence": round(max(0, views_r2) * 100, 2),
            "subs_confidence": round(max(0, subs_r2) * 100, 2),
            "trend": "growing" if views_model.coef_[0] > 0 else "declining",
            "daily_predictions": {
                "views": [int(max(0, v)) for v in predicted_views],
                "subscribers": [int(max(0, s)) for s in predicted_subs]
            }
        }

    async def compare_with_competitors(
        self,
        channel_id: int,
        competitor_ids: List[int]
    ) -> Dict[str, Any]:
        """Generate competitive analysis insights"""
        # Get channel data
        channel_result = await self.db.execute(
            select(Channel).where(Channel.id == channel_id)
        )
        channel = channel_result.scalar_one_or_none()

        if not channel:
            return {"error": "Channel not found"}

        # Get competitors
        comp_result = await self.db.execute(
            select(Competitor).where(Competitor.id.in_(competitor_ids))
        )
        competitors = comp_result.scalars().all()

        insights = []

        for comp in competitors:
            # Subscriber comparison
            sub_diff = channel.subscriber_count - comp.subscriber_count
            sub_pct = (sub_diff / max(comp.subscriber_count, 1)) * 100

            if sub_pct < -20:
                insights.append({
                    "type": InsightType.BENCHMARK,
                    "title": f"Growing gap with {comp.channel_name}",
                    "description": (
                        f"{comp.channel_name} has {abs(sub_diff):,} more subscribers. "
                        f"Consider analyzing their content strategy."
                    ),
                    "competitor": comp.channel_name,
                    "priority": 7
                })

            # Engagement comparison
            if channel.subscriber_count > 0:
                # This would need actual engagement data
                pass

        return {
            "channel": channel.channel_name,
            "competitors": [c.channel_name for c in competitors],
            "insights": insights
        }

    async def save_insights(
        self,
        channel_id: int,
        insights: List[Dict[str, Any]]
    ) -> None:
        """Save generated insights to database"""
        for insight_data in insights:
            insight = Insight(
                channel_id=channel_id,
                insight_type=insight_data.get("type", InsightType.PERFORMANCE),
                title=insight_data["title"],
                description=insight_data["description"],
                metric_name=insight_data.get("metric_name"),
                metric_value=insight_data.get("metric_value"),
                metric_change=insight_data.get("metric_change"),
                benchmark_value=insight_data.get("benchmark_value"),
                ai_analysis=insight_data.get("ai_analysis"),
                ai_recommendation=insight_data.get("ai_recommendation"),
                priority=insight_data.get("priority", 5),
                confidence_score=insight_data.get("confidence", 0.8)
            )
            self.db.add(insight)

        await self.db.commit()

    def _analyze_trend(self, values: List[int]) -> Dict[str, Any]:
        """Analyze trend in a series of values"""
        if len(values) < 2:
            return {"direction": "stable", "change": 0}

        # Split into first and second half
        mid = len(values) // 2
        first_half = sum(values[:mid]) / max(mid, 1)
        second_half = sum(values[mid:]) / max(len(values) - mid, 1)

        if first_half == 0:
            change = 100 if second_half > 0 else 0
        else:
            change = ((second_half - first_half) / first_half) * 100

        if change > 10:
            direction = "up"
        elif change < -10:
            direction = "down"
        else:
            direction = "stable"

        return {"direction": direction, "change": change}

    async def _get_ai_analysis(
        self,
        analytics: List[ChannelAnalytics],
        insights: List[Dict[str, Any]]
    ) -> Dict[str, str]:
        """Get AI-generated analysis using OpenAI"""
        if not settings.OPENAI_API_KEY:
            return {}

        try:
            # Prepare summary for AI
            total_views = sum(a.views for a in analytics)
            total_engagement = sum(a.likes + a.comments + a.shares for a in analytics)
            avg_daily_views = total_views / max(len(analytics), 1)

            insight_summaries = [
                f"- {i['title']}: {i['description']}"
                for i in insights[:5]
            ]

            prompt = f"""Analyze this social media performance data and provide actionable insights:

Performance Summary:
- Total views: {total_views:,}
- Total engagement: {total_engagement:,}
- Average daily views: {avg_daily_views:,.0f}
- Period: {len(analytics)} days

Key Observations:
{chr(10).join(insight_summaries)}

Provide:
1. A brief analysis (2-3 sentences)
2. Top 3 specific recommendations to improve performance"""

            client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            response = await client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a social media analytics expert."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500
            )

            content = response.choices[0].message.content
            parts = content.split("\n\n")

            return {
                "analysis": parts[0] if parts else "",
                "recommendations": parts[1] if len(parts) > 1 else ""
            }

        except Exception as e:
            return {"error": str(e)}
