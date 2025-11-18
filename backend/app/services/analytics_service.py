from typing import List, Dict, Any, Optional
from datetime import date, datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
import json
import numpy as np
from collections import defaultdict

from app.models.channel import Channel, Platform
from app.models.content import Content
from app.models.analytics import ChannelAnalytics, AudienceDemographics, EngagementMetrics
from app.schemas.analytics import (
    AnalyticsOverview, EngagementMetricsResponse,
    AudienceDemographicsResponse, OptimalPostingTime,
    PostingTimeRecommendation
)


class AnalyticsService:
    """Service for analytics calculations and aggregations"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_overview(
        self,
        channel_ids: List[int],
        start_date: date,
        end_date: date
    ) -> AnalyticsOverview:
        """Get analytics overview for channels"""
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

        # Calculate totals
        total_views = sum(a.views for a in analytics)
        total_watch_time = sum(a.watch_time_minutes or 0 for a in analytics)
        total_likes = sum(a.likes for a in analytics)
        total_comments = sum(a.comments for a in analytics)
        total_shares = sum(a.shares for a in analytics)
        total_subs_gained = sum(a.subscribers_gained or 0 for a in analytics)
        total_subs_lost = sum(a.subscribers_lost or 0 for a in analytics)

        # Calculate engagement rate
        engagement_rate = 0.0
        if total_views > 0:
            engagement_rate = ((total_likes + total_comments + total_shares) / total_views) * 100

        # Calculate average view duration
        avg_view_duration = 0
        durations = [a.avg_view_duration_seconds for a in analytics if a.avg_view_duration_seconds]
        if durations:
            avg_view_duration = sum(durations) // len(durations)

        # Get previous period for comparison
        period_days = (end_date - start_date).days
        prev_start = start_date - timedelta(days=period_days)
        prev_end = start_date - timedelta(days=1)

        prev_result = await self.db.execute(
            select(ChannelAnalytics).where(
                and_(
                    ChannelAnalytics.channel_id.in_(channel_ids),
                    ChannelAnalytics.date >= prev_start,
                    ChannelAnalytics.date <= prev_end
                )
            )
        )
        prev_analytics = prev_result.scalars().all()

        prev_views = sum(a.views for a in prev_analytics)
        prev_subs = sum(a.subscribers_gained or 0 for a in prev_analytics)
        prev_engagement = sum(a.likes + a.comments + a.shares for a in prev_analytics)

        # Calculate changes
        views_change = self._calculate_change(total_views, prev_views)
        subs_change = self._calculate_change(total_subs_gained, prev_subs)
        engagement_change = self._calculate_change(
            total_likes + total_comments + total_shares,
            prev_engagement
        )

        # Prepare daily data
        daily_data = defaultdict(lambda: {"views": 0, "subs": 0, "engagement": 0})
        for a in analytics:
            date_str = a.date.isoformat()
            daily_data[date_str]["views"] += a.views
            daily_data[date_str]["subs"] += (a.subscribers_gained or 0)
            daily_data[date_str]["engagement"] += (a.likes + a.comments + a.shares)

        dates = sorted(daily_data.keys())

        return AnalyticsOverview(
            total_views=total_views,
            total_subscribers=total_subs_gained - total_subs_lost,
            total_engagement=total_likes + total_comments + total_shares,
            engagement_rate=round(engagement_rate, 2),
            watch_time_hours=round(total_watch_time / 60, 2),
            avg_view_duration=avg_view_duration,
            views_change=round(views_change, 2),
            subscribers_change=round(subs_change, 2),
            engagement_change=round(engagement_change, 2),
            dates=dates,
            daily_views=[daily_data[d]["views"] for d in dates],
            daily_subscribers=[daily_data[d]["subs"] for d in dates],
            daily_engagement=[daily_data[d]["engagement"] for d in dates]
        )

    async def get_engagement_metrics(
        self,
        channel_ids: List[int],
        start_date: date,
        end_date: date
    ) -> EngagementMetricsResponse:
        """Get detailed engagement metrics"""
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

        # Calculate rates
        total_views = sum(a.views for a in analytics) or 1
        total_likes = sum(a.likes for a in analytics)
        total_comments = sum(a.comments for a in analytics)
        total_shares = sum(a.shares for a in analytics)

        like_rate = (total_likes / total_views) * 100
        comment_rate = (total_comments / total_views) * 100
        share_rate = (total_shares / total_views) * 100
        overall_rate = like_rate + comment_rate + share_rate

        # Daily engagement rates
        daily_rates = defaultdict(float)
        daily_views = defaultdict(int)
        daily_engagement = defaultdict(int)

        for a in analytics:
            date_str = a.date.isoformat()
            daily_views[date_str] += a.views
            daily_engagement[date_str] += (a.likes + a.comments + a.shares)

        for date_str in daily_views:
            if daily_views[date_str] > 0:
                daily_rates[date_str] = (
                    daily_engagement[date_str] / daily_views[date_str]
                ) * 100

        dates = sorted(daily_rates.keys())
        rates = [round(daily_rates[d], 2) for d in dates]

        # Previous period comparison
        period_days = (end_date - start_date).days
        prev_start = start_date - timedelta(days=period_days)

        prev_result = await self.db.execute(
            select(ChannelAnalytics).where(
                and_(
                    ChannelAnalytics.channel_id.in_(channel_ids),
                    ChannelAnalytics.date >= prev_start,
                    ChannelAnalytics.date < start_date
                )
            )
        )
        prev_analytics = prev_result.scalars().all()

        prev_views = sum(a.views for a in prev_analytics) or 1
        prev_engagement = sum(a.likes + a.comments + a.shares for a in prev_analytics)
        prev_rate = (prev_engagement / prev_views) * 100

        vs_previous = self._calculate_change(overall_rate, prev_rate)

        # Platform average (estimated)
        platform_avg = 3.5  # Industry average engagement rate

        return EngagementMetricsResponse(
            overall_rate=round(overall_rate, 2),
            like_rate=round(like_rate, 2),
            comment_rate=round(comment_rate, 2),
            share_rate=round(share_rate, 2),
            save_rate=0.0,  # Not available from APIs
            dates=dates,
            rates=rates,
            vs_previous_period=round(vs_previous, 2),
            vs_platform_average=round(overall_rate - platform_avg, 2)
        )

    async def get_audience_demographics(
        self,
        channel_ids: List[int]
    ) -> AudienceDemographicsResponse:
        """Get aggregated audience demographics"""
        result = await self.db.execute(
            select(AudienceDemographics).where(
                AudienceDemographics.channel_id.in_(channel_ids)
            ).order_by(AudienceDemographics.date.desc())
        )
        demographics = result.scalars().all()

        # Aggregate demographics
        age_totals = defaultdict(float)
        gender_totals = defaultdict(float)
        geo_totals = defaultdict(float)
        device_totals = defaultdict(float)
        count = 0

        for demo in demographics:
            count += 1
            if demo.age_groups:
                ages = json.loads(demo.age_groups)
                for age, pct in ages.items():
                    age_totals[age] += pct

            if demo.gender_distribution:
                genders = json.loads(demo.gender_distribution)
                for gender, pct in genders.items():
                    gender_totals[gender] += pct

            if demo.geography:
                geo = json.loads(demo.geography)
                for country, pct in geo.items():
                    geo_totals[country] += pct

            if demo.device_types:
                devices = json.loads(demo.device_types)
                for device, pct in devices.items():
                    device_totals[device] += pct

        # Average the totals
        if count > 0:
            age_groups = {k: round(v / count, 2) for k, v in age_totals.items()}
            gender_dist = {k: round(v / count, 2) for k, v in gender_totals.items()}
            top_countries = dict(sorted(
                {k: round(v / count, 2) for k, v in geo_totals.items()}.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10])
            device_types = {k: round(v / count, 2) for k, v in device_totals.items()}
        else:
            age_groups = {}
            gender_dist = {}
            top_countries = {}
            device_types = {}

        return AudienceDemographicsResponse(
            age_groups=age_groups,
            gender_distribution=gender_dist,
            top_countries=top_countries,
            device_types=device_types
        )

    async def get_optimal_posting_times(
        self,
        channel_ids: List[int]
    ) -> PostingTimeRecommendation:
        """Analyze content performance to find optimal posting times"""
        result = await self.db.execute(
            select(Content).where(
                Content.channel_id.in_(channel_ids)
            )
        )
        content = result.scalars().all()

        # Group performance by day and hour
        performance_by_time = defaultdict(list)

        for item in content:
            if item.published_at:
                day = item.published_at.strftime("%A")
                hour = item.published_at.hour

                # Calculate performance score
                score = (
                    item.view_count * 1 +
                    item.like_count * 2 +
                    item.comment_count * 3 +
                    item.share_count * 4
                )

                performance_by_time[(day, hour)].append({
                    "views": item.view_count,
                    "engagement": item.engagement_rate,
                    "score": score
                })

        # Calculate average performance for each time slot
        time_performance = []
        for (day, hour), performances in performance_by_time.items():
            if len(performances) >= 2:  # Need at least 2 data points
                avg_score = sum(p["score"] for p in performances) / len(performances)
                avg_views = sum(p["views"] for p in performances) // len(performances)
                avg_engagement = sum(p["engagement"] for p in performances) / len(performances)

                time_performance.append(OptimalPostingTime(
                    day_of_week=day,
                    hour=hour,
                    score=round(avg_score, 2),
                    avg_views=avg_views,
                    avg_engagement=round(avg_engagement, 2)
                ))

        # Sort by score
        time_performance.sort(key=lambda x: x.score, reverse=True)

        best_times = time_performance[:5]
        worst_times = time_performance[-5:] if len(time_performance) >= 10 else []

        # Generate analysis
        if best_times:
            best_days = list(set(t.day_of_week for t in best_times[:3]))
            best_hours = [t.hour for t in best_times[:3]]
            analysis = (
                f"Your content performs best on {', '.join(best_days)} "
                f"around {min(best_hours)}:00-{max(best_hours)}:00. "
                f"Posts during these times get {int(best_times[0].avg_views)} average views "
                f"with {best_times[0].avg_engagement}% engagement rate."
            )
        else:
            analysis = "Not enough data to determine optimal posting times. Continue posting to gather more insights."

        return PostingTimeRecommendation(
            best_times=best_times,
            worst_times=worst_times,
            analysis=analysis
        )

    async def calculate_audience_overlap(
        self,
        youtube_channel_ids: List[int],
        tiktok_channel_ids: List[int]
    ) -> Dict[str, Any]:
        """Estimate audience overlap between platforms"""
        # Get demographics for both platforms
        yt_result = await self.db.execute(
            select(AudienceDemographics).where(
                AudienceDemographics.channel_id.in_(youtube_channel_ids)
            ).order_by(AudienceDemographics.date.desc())
        )
        yt_demographics = yt_result.scalars().first()

        tt_result = await self.db.execute(
            select(AudienceDemographics).where(
                AudienceDemographics.channel_id.in_(tiktok_channel_ids)
            ).order_by(AudienceDemographics.date.desc())
        )
        tt_demographics = tt_result.scalars().first()

        if not yt_demographics or not tt_demographics:
            return {
                "overlap_estimate": 0,
                "analysis": "Not enough data for overlap analysis"
            }

        # Compare demographics
        yt_age = json.loads(yt_demographics.age_groups or "{}")
        tt_age = json.loads(tt_demographics.age_groups or "{}")

        yt_geo = json.loads(yt_demographics.geography or "{}")
        tt_geo = json.loads(tt_demographics.geography or "{}")

        # Calculate similarity scores
        age_similarity = self._calculate_distribution_similarity(yt_age, tt_age)
        geo_similarity = self._calculate_distribution_similarity(yt_geo, tt_geo)

        # Estimate overlap
        overlap_estimate = (age_similarity + geo_similarity) / 2

        analysis = (
            f"Estimated audience overlap: {overlap_estimate:.1f}%. "
            f"Age demographic similarity: {age_similarity:.1f}%. "
            f"Geographic similarity: {geo_similarity:.1f}%."
        )

        return {
            "overlap_estimate": round(overlap_estimate, 2),
            "age_similarity": round(age_similarity, 2),
            "geo_similarity": round(geo_similarity, 2),
            "analysis": analysis
        }

    def _calculate_change(self, current: float, previous: float) -> float:
        """Calculate percentage change"""
        if previous == 0:
            return 100.0 if current > 0 else 0.0
        return ((current - previous) / previous) * 100

    def _calculate_distribution_similarity(
        self,
        dist1: Dict[str, float],
        dist2: Dict[str, float]
    ) -> float:
        """Calculate similarity between two distributions using cosine similarity"""
        all_keys = set(dist1.keys()) | set(dist2.keys())
        if not all_keys:
            return 0.0

        vec1 = [dist1.get(k, 0) for k in all_keys]
        vec2 = [dist2.get(k, 0) for k in all_keys]

        # Cosine similarity
        dot = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = sum(a * a for a in vec1) ** 0.5
        norm2 = sum(b * b for b in vec2) ** 0.5

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = (dot / (norm1 * norm2)) * 100
        return similarity
