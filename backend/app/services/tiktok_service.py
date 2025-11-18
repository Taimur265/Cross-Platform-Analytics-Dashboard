import httpx
from typing import Optional, List, Dict, Any
from datetime import datetime, date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import json

from app.core.config import settings
from app.models.channel import Channel, Platform
from app.models.content import Content, ContentType
from app.models.analytics import ChannelAnalytics, ContentAnalytics, AudienceDemographics


class TikTokService:
    """Service for interacting with TikTok Business API"""

    BASE_URL = "https://business-api.tiktok.com/open_api/v1.3"

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_account_info(self, access_token: str) -> Dict[str, Any]:
        """Fetch TikTok account information"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.BASE_URL}/business/get/",
                headers={
                    "Access-Token": access_token,
                    "Content-Type": "application/json"
                }
            )
            response.raise_for_status()
            data = response.json()

            if data.get("code") != 0:
                raise ValueError(f"TikTok API error: {data.get('message')}")

            info = data["data"]
            return {
                "account_id": info["creator_id"],
                "username": info["display_name"],
                "profile_image_url": info.get("avatar_url", ""),
                "follower_count": info.get("follower_count", 0),
                "following_count": info.get("following_count", 0),
                "likes_count": info.get("likes_count", 0),
                "video_count": info.get("video_count", 0)
            }

    async def get_video_list(
        self,
        access_token: str,
        max_count: int = 50
    ) -> List[Dict[str, Any]]:
        """Fetch list of videos from TikTok account"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/business/video/list/",
                headers={
                    "Access-Token": access_token,
                    "Content-Type": "application/json"
                },
                json={
                    "business_id": "",  # Will use token's associated business
                    "fields": [
                        "id", "title", "video_description", "create_time",
                        "cover_image_url", "share_url", "duration",
                        "view_count", "like_count", "comment_count",
                        "share_count", "embed_link"
                    ],
                    "max_count": max_count
                }
            )
            response.raise_for_status()
            data = response.json()

            if data.get("code") != 0:
                raise ValueError(f"TikTok API error: {data.get('message')}")

            videos = []
            for video in data["data"].get("videos", []):
                videos.append({
                    "video_id": video["id"],
                    "title": video.get("title", ""),
                    "description": video.get("video_description", ""),
                    "thumbnail_url": video.get("cover_image_url", ""),
                    "content_url": video.get("share_url", ""),
                    "duration_seconds": video.get("duration", 0),
                    "published_at": datetime.fromtimestamp(video["create_time"]),
                    "view_count": video.get("view_count", 0),
                    "like_count": video.get("like_count", 0),
                    "comment_count": video.get("comment_count", 0),
                    "share_count": video.get("share_count", 0)
                })

            return videos

    async def get_video_insights(
        self,
        access_token: str,
        video_id: str,
        start_date: date,
        end_date: date
    ) -> Dict[str, Any]:
        """Fetch insights for a specific video"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.BASE_URL}/business/video/insights/",
                headers={
                    "Access-Token": access_token,
                    "Content-Type": "application/json"
                },
                params={
                    "video_id": video_id,
                    "fields": [
                        "impression", "reach", "video_views",
                        "likes", "comments", "shares", "profile_visits",
                        "average_time_watched", "full_video_watched_rate",
                        "total_time_watched"
                    ],
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat()
                }
            )
            response.raise_for_status()
            data = response.json()

            if data.get("code") != 0:
                raise ValueError(f"TikTok API error: {data.get('message')}")

            insights = data["data"]["insights"]
            return {
                "impressions": insights.get("impression", {}).get("value", 0),
                "reach": insights.get("reach", {}).get("value", 0),
                "views": insights.get("video_views", {}).get("value", 0),
                "likes": insights.get("likes", {}).get("value", 0),
                "comments": insights.get("comments", {}).get("value", 0),
                "shares": insights.get("shares", {}).get("value", 0),
                "avg_watch_time": insights.get("average_time_watched", {}).get("value", 0),
                "completion_rate": insights.get("full_video_watched_rate", {}).get("value", 0),
                "total_watch_time": insights.get("total_time_watched", {}).get("value", 0)
            }

    async def get_audience_insights(
        self,
        access_token: str,
        start_date: date,
        end_date: date
    ) -> Dict[str, Any]:
        """Fetch audience demographics and insights"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.BASE_URL}/business/audience/insights/",
                headers={
                    "Access-Token": access_token,
                    "Content-Type": "application/json"
                },
                params={
                    "fields": [
                        "followers_by_gender", "followers_by_age",
                        "followers_by_country", "followers_by_device",
                        "followers_activity"
                    ],
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat()
                }
            )
            response.raise_for_status()
            data = response.json()

            if data.get("code") != 0:
                raise ValueError(f"TikTok API error: {data.get('message')}")

            insights = data["data"]
            return {
                "gender_distribution": self._process_gender(
                    insights.get("followers_by_gender", [])
                ),
                "age_groups": self._process_age_groups(
                    insights.get("followers_by_age", [])
                ),
                "geography": self._process_geography(
                    insights.get("followers_by_country", [])
                ),
                "device_types": self._process_devices(
                    insights.get("followers_by_device", [])
                ),
                "active_hours": self._process_activity(
                    insights.get("followers_activity", [])
                )
            }

    async def get_account_metrics(
        self,
        access_token: str,
        start_date: date,
        end_date: date
    ) -> List[Dict[str, Any]]:
        """Fetch account-level metrics over time"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.BASE_URL}/business/account/metrics/",
                headers={
                    "Access-Token": access_token,
                    "Content-Type": "application/json"
                },
                params={
                    "fields": [
                        "followers_count", "profile_views",
                        "video_views", "likes", "comments", "shares"
                    ],
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                    "granularity": "day"
                }
            )
            response.raise_for_status()
            data = response.json()

            if data.get("code") != 0:
                raise ValueError(f"TikTok API error: {data.get('message')}")

            metrics = []
            for day_data in data["data"].get("metrics", []):
                metrics.append({
                    "date": datetime.strptime(day_data["date"], "%Y-%m-%d").date(),
                    "followers": day_data.get("followers_count", 0),
                    "profile_views": day_data.get("profile_views", 0),
                    "video_views": day_data.get("video_views", 0),
                    "likes": day_data.get("likes", 0),
                    "comments": day_data.get("comments", 0),
                    "shares": day_data.get("shares", 0)
                })

            return metrics

    async def sync_channel_data(self, channel: Channel) -> None:
        """Sync all data for a TikTok channel"""
        end_date = date.today()
        start_date = end_date - timedelta(days=30)

        # Sync account info
        account_info = await self.get_account_info(channel.access_token)
        channel.channel_name = account_info["username"]
        channel.profile_image_url = account_info["profile_image_url"]
        channel.subscriber_count = account_info["follower_count"]
        channel.total_views = account_info["likes_count"]  # TikTok uses likes as primary metric
        channel.video_count = account_info["video_count"]
        channel.last_synced_at = datetime.utcnow()

        # Sync daily metrics
        metrics = await self.get_account_metrics(
            channel.access_token, start_date, end_date
        )
        for data in metrics:
            existing = await self.db.execute(
                select(ChannelAnalytics).where(
                    ChannelAnalytics.channel_id == channel.id,
                    ChannelAnalytics.date == data["date"]
                )
            )
            record = existing.scalar_one_or_none()

            if record:
                record.views = data["video_views"]
                record.likes = data["likes"]
                record.comments = data["comments"]
                record.shares = data["shares"]
            else:
                record = ChannelAnalytics(
                    channel_id=channel.id,
                    date=data["date"],
                    views=data["video_views"],
                    likes=data["likes"],
                    comments=data["comments"],
                    shares=data["shares"]
                )
                self.db.add(record)

        # Sync videos
        videos = await self.get_video_list(channel.access_token)
        for video_data in videos:
            existing = await self.db.execute(
                select(Content).where(
                    Content.channel_id == channel.id,
                    Content.platform_content_id == video_data["video_id"]
                )
            )
            content = existing.scalar_one_or_none()

            engagement_rate = self._calculate_engagement_rate(
                video_data["view_count"],
                video_data["like_count"],
                video_data["comment_count"],
                video_data["share_count"]
            )

            if content:
                content.view_count = video_data["view_count"]
                content.like_count = video_data["like_count"]
                content.comment_count = video_data["comment_count"]
                content.share_count = video_data["share_count"]
                content.engagement_rate = engagement_rate
            else:
                content = Content(
                    channel_id=channel.id,
                    platform_content_id=video_data["video_id"],
                    content_type=ContentType.SHORT,  # TikTok videos are shorts
                    title=video_data["title"] or "TikTok Video",
                    description=video_data["description"],
                    thumbnail_url=video_data["thumbnail_url"],
                    content_url=video_data["content_url"],
                    duration_seconds=video_data["duration_seconds"],
                    published_at=video_data["published_at"],
                    view_count=video_data["view_count"],
                    like_count=video_data["like_count"],
                    comment_count=video_data["comment_count"],
                    share_count=video_data["share_count"],
                    engagement_rate=engagement_rate
                )
                self.db.add(content)

        # Sync audience demographics
        demographics = await self.get_audience_insights(
            channel.access_token, start_date, end_date
        )
        demo_record = AudienceDemographics(
            channel_id=channel.id,
            date=end_date,
            age_groups=json.dumps(demographics["age_groups"]),
            gender_distribution=json.dumps(demographics["gender_distribution"]),
            geography=json.dumps(demographics["geography"]),
            device_types=json.dumps(demographics["device_types"])
        )
        self.db.add(demo_record)

        await self.db.commit()

    def _calculate_engagement_rate(
        self,
        views: int,
        likes: int,
        comments: int,
        shares: int
    ) -> float:
        """Calculate engagement rate for TikTok"""
        if views == 0:
            return 0.0
        return ((likes + comments + shares) / views) * 100

    def _process_gender(self, data: List) -> Dict[str, float]:
        """Process gender distribution data"""
        result = {"male": 0, "female": 0, "other": 0}
        for item in data:
            gender = item.get("gender", "").lower()
            percentage = item.get("percentage", 0)
            if gender in result:
                result[gender] = percentage
        return result

    def _process_age_groups(self, data: List) -> Dict[str, float]:
        """Process age group data"""
        return {
            item.get("age_range", "unknown"): item.get("percentage", 0)
            for item in data
        }

    def _process_geography(self, data: List) -> Dict[str, float]:
        """Process geography data"""
        return {
            item.get("country", "unknown"): item.get("percentage", 0)
            for item in data[:20]  # Top 20 countries
        }

    def _process_devices(self, data: List) -> Dict[str, float]:
        """Process device type data"""
        return {
            item.get("device", "unknown"): item.get("percentage", 0)
            for item in data
        }

    def _process_activity(self, data: List) -> Dict[str, int]:
        """Process follower activity data"""
        return {
            f"{item.get('hour', 0):02d}:00": item.get("count", 0)
            for item in data
        }
