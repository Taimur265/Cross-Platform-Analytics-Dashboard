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


class YouTubeService:
    """Service for interacting with YouTube Analytics API"""

    BASE_URL = "https://www.googleapis.com/youtube/v3"
    ANALYTICS_URL = "https://youtubeanalytics.googleapis.com/v2"

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_channel_info(self, channel_id: str, access_token: str) -> Dict[str, Any]:
        """Fetch channel information from YouTube API"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.BASE_URL}/channels",
                params={
                    "part": "snippet,statistics,contentDetails",
                    "id": channel_id,
                    "key": settings.YOUTUBE_API_KEY
                },
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("items"):
                raise ValueError(f"Channel not found: {channel_id}")

            item = data["items"][0]
            return {
                "channel_id": item["id"],
                "channel_name": item["snippet"]["title"],
                "description": item["snippet"].get("description", ""),
                "profile_image_url": item["snippet"]["thumbnails"]["default"]["url"],
                "subscriber_count": int(item["statistics"].get("subscriberCount", 0)),
                "total_views": int(item["statistics"].get("viewCount", 0)),
                "video_count": int(item["statistics"].get("videoCount", 0)),
                "uploads_playlist": item["contentDetails"]["relatedPlaylists"]["uploads"]
            }

    async def get_channel_analytics(
        self,
        channel: Channel,
        start_date: date,
        end_date: date
    ) -> List[Dict[str, Any]]:
        """Fetch channel analytics for date range"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.ANALYTICS_URL}/reports",
                params={
                    "ids": f"channel=={channel.platform_channel_id}",
                    "startDate": start_date.isoformat(),
                    "endDate": end_date.isoformat(),
                    "metrics": "views,estimatedMinutesWatched,averageViewDuration,subscribersGained,subscribersLost,likes,comments,shares",
                    "dimensions": "day",
                    "sort": "day"
                },
                headers={"Authorization": f"Bearer {channel.access_token}"}
            )
            response.raise_for_status()
            data = response.json()

            analytics = []
            for row in data.get("rows", []):
                analytics.append({
                    "date": datetime.strptime(row[0], "%Y-%m-%d").date(),
                    "views": row[1],
                    "watch_time_minutes": row[2],
                    "avg_view_duration": row[3],
                    "subscribers_gained": row[4],
                    "subscribers_lost": row[5],
                    "likes": row[6],
                    "comments": row[7],
                    "shares": row[8]
                })

            return analytics

    async def get_video_list(
        self,
        channel: Channel,
        max_results: int = 50
    ) -> List[Dict[str, Any]]:
        """Fetch list of videos from channel"""
        async with httpx.AsyncClient() as client:
            # First get uploads playlist
            channel_info = await self.get_channel_info(
                channel.platform_channel_id,
                channel.access_token
            )
            playlist_id = channel_info["uploads_playlist"]

            # Get videos from playlist
            response = await client.get(
                f"{self.BASE_URL}/playlistItems",
                params={
                    "part": "snippet,contentDetails",
                    "playlistId": playlist_id,
                    "maxResults": max_results,
                    "key": settings.YOUTUBE_API_KEY
                },
                headers={"Authorization": f"Bearer {channel.access_token}"}
            )
            response.raise_for_status()
            data = response.json()

            video_ids = [item["contentDetails"]["videoId"] for item in data.get("items", [])]

            # Get video statistics
            if video_ids:
                stats_response = await client.get(
                    f"{self.BASE_URL}/videos",
                    params={
                        "part": "snippet,statistics,contentDetails",
                        "id": ",".join(video_ids),
                        "key": settings.YOUTUBE_API_KEY
                    },
                    headers={"Authorization": f"Bearer {channel.access_token}"}
                )
                stats_response.raise_for_status()
                stats_data = stats_response.json()

                videos = []
                for item in stats_data.get("items", []):
                    # Parse duration
                    duration = self._parse_duration(item["contentDetails"]["duration"])

                    videos.append({
                        "video_id": item["id"],
                        "title": item["snippet"]["title"],
                        "description": item["snippet"].get("description", ""),
                        "thumbnail_url": item["snippet"]["thumbnails"]["medium"]["url"],
                        "published_at": datetime.fromisoformat(
                            item["snippet"]["publishedAt"].replace("Z", "+00:00")
                        ),
                        "duration_seconds": duration,
                        "view_count": int(item["statistics"].get("viewCount", 0)),
                        "like_count": int(item["statistics"].get("likeCount", 0)),
                        "comment_count": int(item["statistics"].get("commentCount", 0)),
                        "tags": item["snippet"].get("tags", []),
                        "category_id": item["snippet"].get("categoryId")
                    })

                return videos

            return []

    async def get_video_analytics(
        self,
        channel: Channel,
        video_id: str,
        start_date: date,
        end_date: date
    ) -> List[Dict[str, Any]]:
        """Fetch analytics for specific video"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.ANALYTICS_URL}/reports",
                params={
                    "ids": f"channel=={channel.platform_channel_id}",
                    "filters": f"video=={video_id}",
                    "startDate": start_date.isoformat(),
                    "endDate": end_date.isoformat(),
                    "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,dislikes,comments,shares",
                    "dimensions": "day",
                    "sort": "day"
                },
                headers={"Authorization": f"Bearer {channel.access_token}"}
            )
            response.raise_for_status()
            data = response.json()

            analytics = []
            for row in data.get("rows", []):
                analytics.append({
                    "date": datetime.strptime(row[0], "%Y-%m-%d").date(),
                    "views": row[1],
                    "watch_time_minutes": row[2],
                    "avg_view_duration": row[3],
                    "avg_percentage_viewed": row[4],
                    "likes": row[5],
                    "dislikes": row[6],
                    "comments": row[7],
                    "shares": row[8]
                })

            return analytics

    async def get_demographics(
        self,
        channel: Channel,
        start_date: date,
        end_date: date
    ) -> Dict[str, Any]:
        """Fetch audience demographics"""
        async with httpx.AsyncClient() as client:
            # Age and gender
            age_gender_response = await client.get(
                f"{self.ANALYTICS_URL}/reports",
                params={
                    "ids": f"channel=={channel.platform_channel_id}",
                    "startDate": start_date.isoformat(),
                    "endDate": end_date.isoformat(),
                    "metrics": "viewerPercentage",
                    "dimensions": "ageGroup,gender",
                    "sort": "gender,ageGroup"
                },
                headers={"Authorization": f"Bearer {channel.access_token}"}
            )
            age_gender_response.raise_for_status()
            age_gender_data = age_gender_response.json()

            # Geography
            geo_response = await client.get(
                f"{self.ANALYTICS_URL}/reports",
                params={
                    "ids": f"channel=={channel.platform_channel_id}",
                    "startDate": start_date.isoformat(),
                    "endDate": end_date.isoformat(),
                    "metrics": "views",
                    "dimensions": "country",
                    "sort": "-views",
                    "maxResults": 20
                },
                headers={"Authorization": f"Bearer {channel.access_token}"}
            )
            geo_response.raise_for_status()
            geo_data = geo_response.json()

            # Device types
            device_response = await client.get(
                f"{self.ANALYTICS_URL}/reports",
                params={
                    "ids": f"channel=={channel.platform_channel_id}",
                    "startDate": start_date.isoformat(),
                    "endDate": end_date.isoformat(),
                    "metrics": "views",
                    "dimensions": "deviceType"
                },
                headers={"Authorization": f"Bearer {channel.access_token}"}
            )
            device_response.raise_for_status()
            device_data = device_response.json()

            return {
                "age_gender": self._process_age_gender(age_gender_data.get("rows", [])),
                "geography": self._process_geography(geo_data.get("rows", [])),
                "device_types": self._process_device_types(device_data.get("rows", []))
            }

    async def get_traffic_sources(
        self,
        channel: Channel,
        start_date: date,
        end_date: date
    ) -> Dict[str, int]:
        """Fetch traffic source data"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.ANALYTICS_URL}/reports",
                params={
                    "ids": f"channel=={channel.platform_channel_id}",
                    "startDate": start_date.isoformat(),
                    "endDate": end_date.isoformat(),
                    "metrics": "views",
                    "dimensions": "insightTrafficSourceType",
                    "sort": "-views"
                },
                headers={"Authorization": f"Bearer {channel.access_token}"}
            )
            response.raise_for_status()
            data = response.json()

            return {row[0]: row[1] for row in data.get("rows", [])}

    async def sync_channel_data(self, channel: Channel) -> None:
        """Sync all data for a channel"""
        end_date = date.today()
        start_date = end_date - timedelta(days=30)

        # Sync channel info
        channel_info = await self.get_channel_info(
            channel.platform_channel_id,
            channel.access_token
        )
        channel.channel_name = channel_info["channel_name"]
        channel.profile_image_url = channel_info["profile_image_url"]
        channel.subscriber_count = channel_info["subscriber_count"]
        channel.total_views = channel_info["total_views"]
        channel.video_count = channel_info["video_count"]
        channel.last_synced_at = datetime.utcnow()

        # Sync analytics
        analytics = await self.get_channel_analytics(channel, start_date, end_date)
        for data in analytics:
            existing = await self.db.execute(
                select(ChannelAnalytics).where(
                    ChannelAnalytics.channel_id == channel.id,
                    ChannelAnalytics.date == data["date"]
                )
            )
            record = existing.scalar_one_or_none()

            if record:
                record.views = data["views"]
                record.watch_time_minutes = data["watch_time_minutes"]
                record.avg_view_duration_seconds = data["avg_view_duration"]
                record.subscribers_gained = data["subscribers_gained"]
                record.subscribers_lost = data["subscribers_lost"]
                record.net_subscribers = data["subscribers_gained"] - data["subscribers_lost"]
                record.likes = data["likes"]
                record.comments = data["comments"]
                record.shares = data["shares"]
            else:
                record = ChannelAnalytics(
                    channel_id=channel.id,
                    date=data["date"],
                    views=data["views"],
                    watch_time_minutes=data["watch_time_minutes"],
                    avg_view_duration_seconds=data["avg_view_duration"],
                    subscribers_gained=data["subscribers_gained"],
                    subscribers_lost=data["subscribers_lost"],
                    net_subscribers=data["subscribers_gained"] - data["subscribers_lost"],
                    likes=data["likes"],
                    comments=data["comments"],
                    shares=data["shares"]
                )
                self.db.add(record)

        # Sync videos
        videos = await self.get_video_list(channel)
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
                video_data["comment_count"]
            )

            if content:
                content.view_count = video_data["view_count"]
                content.like_count = video_data["like_count"]
                content.comment_count = video_data["comment_count"]
                content.engagement_rate = engagement_rate
            else:
                content = Content(
                    channel_id=channel.id,
                    platform_content_id=video_data["video_id"],
                    content_type=ContentType.VIDEO,
                    title=video_data["title"],
                    description=video_data["description"],
                    thumbnail_url=video_data["thumbnail_url"],
                    content_url=f"https://youtube.com/watch?v={video_data['video_id']}",
                    duration_seconds=video_data["duration_seconds"],
                    published_at=video_data["published_at"],
                    view_count=video_data["view_count"],
                    like_count=video_data["like_count"],
                    comment_count=video_data["comment_count"],
                    engagement_rate=engagement_rate,
                    tags=json.dumps(video_data.get("tags", []))
                )
                self.db.add(content)

        # Sync demographics
        demographics = await self.get_demographics(channel, start_date, end_date)
        demo_record = AudienceDemographics(
            channel_id=channel.id,
            date=end_date,
            age_groups=json.dumps(demographics["age_gender"].get("age_groups", {})),
            gender_distribution=json.dumps(demographics["age_gender"].get("gender", {})),
            geography=json.dumps(demographics["geography"]),
            device_types=json.dumps(demographics["device_types"])
        )
        self.db.add(demo_record)

        await self.db.commit()

    def _parse_duration(self, duration_str: str) -> int:
        """Parse ISO 8601 duration to seconds"""
        import re
        match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration_str)
        if not match:
            return 0

        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)

        return hours * 3600 + minutes * 60 + seconds

    def _calculate_engagement_rate(
        self,
        views: int,
        likes: int,
        comments: int,
        shares: int = 0
    ) -> float:
        """Calculate engagement rate"""
        if views == 0:
            return 0.0
        return ((likes + comments + shares) / views) * 100

    def _process_age_gender(self, rows: List) -> Dict[str, Any]:
        """Process age and gender data"""
        age_groups = {}
        gender = {"male": 0, "female": 0}

        for row in rows:
            age_group, gender_val, percentage = row
            if age_group not in age_groups:
                age_groups[age_group] = 0
            age_groups[age_group] += percentage

            if gender_val.lower() == "male":
                gender["male"] += percentage
            else:
                gender["female"] += percentage

        return {"age_groups": age_groups, "gender": gender}

    def _process_geography(self, rows: List) -> Dict[str, int]:
        """Process geography data"""
        total = sum(row[1] for row in rows)
        return {
            row[0]: round((row[1] / total) * 100, 2) if total > 0 else 0
            for row in rows
        }

    def _process_device_types(self, rows: List) -> Dict[str, int]:
        """Process device type data"""
        total = sum(row[1] for row in rows)
        return {
            row[0]: round((row[1] / total) * 100, 2) if total > 0 else 0
            for row in rows
        }
