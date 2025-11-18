from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
import logging

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.channel import Channel, Platform
from app.services.youtube_service import YouTubeService
from app.services.tiktok_service import TikTokService
from app.services.ai_insights_service import AIInsightsService

logger = logging.getLogger(__name__)


class SchedulerService:
    """Service for managing scheduled data sync tasks"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()

    def start(self):
        """Start the scheduler"""
        # Schedule channel data sync
        self.scheduler.add_job(
            self.sync_all_channels,
            IntervalTrigger(hours=settings.SYNC_SCHEDULE_HOURS),
            id="sync_channels",
            name="Sync all channel data",
            replace_existing=True
        )

        # Schedule daily insights generation
        self.scheduler.add_job(
            self.generate_daily_insights,
            CronTrigger(hour=6, minute=0),  # 6 AM daily
            id="daily_insights",
            name="Generate daily AI insights",
            replace_existing=True
        )

        # Schedule weekly competitor sync
        self.scheduler.add_job(
            self.sync_competitors,
            CronTrigger(day_of_week='mon', hour=7, minute=0),
            id="weekly_competitor_sync",
            name="Sync competitor data",
            replace_existing=True
        )

        self.scheduler.start()
        logger.info("Scheduler started successfully")

    def stop(self):
        """Stop the scheduler"""
        self.scheduler.shutdown()
        logger.info("Scheduler stopped")

    async def sync_all_channels(self):
        """Sync data for all active channels"""
        logger.info("Starting channel data sync...")

        async with AsyncSessionLocal() as db:
            try:
                # Get all active channels
                result = await db.execute(
                    select(Channel).where(Channel.is_active == True)
                )
                channels = result.scalars().all()

                youtube_service = YouTubeService(db)
                tiktok_service = TikTokService(db)

                for channel in channels:
                    try:
                        if channel.platform == Platform.YOUTUBE:
                            await youtube_service.sync_channel_data(channel)
                            logger.info(f"Synced YouTube channel: {channel.channel_name}")
                        elif channel.platform == Platform.TIKTOK:
                            await tiktok_service.sync_channel_data(channel)
                            logger.info(f"Synced TikTok channel: {channel.channel_name}")

                    except Exception as e:
                        logger.error(f"Error syncing channel {channel.id}: {str(e)}")
                        continue

                logger.info(f"Completed sync for {len(channels)} channels")

            except Exception as e:
                logger.error(f"Channel sync failed: {str(e)}")

    async def generate_daily_insights(self):
        """Generate AI insights for all channels"""
        logger.info("Starting daily insights generation...")

        async with AsyncSessionLocal() as db:
            try:
                # Get all active channels
                result = await db.execute(
                    select(Channel).where(Channel.is_active == True)
                )
                channels = result.scalars().all()

                ai_service = AIInsightsService(db)

                for channel in channels:
                    try:
                        from datetime import date, timedelta
                        end_date = date.today()
                        start_date = end_date - timedelta(days=30)

                        insights = await ai_service.generate_performance_insights(
                            [channel.id],
                            start_date,
                            end_date
                        )

                        if insights:
                            await ai_service.save_insights(channel.id, insights)
                            logger.info(
                                f"Generated {len(insights)} insights for channel: {channel.channel_name}"
                            )

                    except Exception as e:
                        logger.error(f"Error generating insights for channel {channel.id}: {str(e)}")
                        continue

                logger.info("Completed daily insights generation")

            except Exception as e:
                logger.error(f"Daily insights generation failed: {str(e)}")

    async def sync_competitors(self):
        """Sync competitor data"""
        logger.info("Starting competitor sync...")

        async with AsyncSessionLocal() as db:
            try:
                from app.models.competitor import Competitor

                # Get all active competitors
                result = await db.execute(
                    select(Competitor).where(Competitor.is_active == True)
                )
                competitors = result.scalars().all()

                youtube_service = YouTubeService(db)
                tiktok_service = TikTokService(db)

                for competitor in competitors:
                    try:
                        if competitor.platform == Platform.YOUTUBE:
                            # Fetch public channel data
                            channel_info = await youtube_service.get_channel_info(
                                competitor.platform_channel_id,
                                ""  # Public data doesn't need auth
                            )
                            competitor.channel_name = channel_info["channel_name"]
                            competitor.subscriber_count = channel_info["subscriber_count"]
                            competitor.total_views = channel_info["total_views"]
                            competitor.video_count = channel_info["video_count"]
                            competitor.last_synced_at = datetime.utcnow()

                        # TikTok public data would require different approach

                        logger.info(f"Synced competitor: {competitor.channel_name}")

                    except Exception as e:
                        logger.error(f"Error syncing competitor {competitor.id}: {str(e)}")
                        continue

                await db.commit()
                logger.info(f"Completed sync for {len(competitors)} competitors")

            except Exception as e:
                logger.error(f"Competitor sync failed: {str(e)}")

    async def trigger_channel_sync(self, channel_id: int):
        """Manually trigger sync for a specific channel"""
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Channel).where(Channel.id == channel_id)
            )
            channel = result.scalar_one_or_none()

            if not channel:
                logger.error(f"Channel {channel_id} not found")
                return False

            try:
                if channel.platform == Platform.YOUTUBE:
                    service = YouTubeService(db)
                else:
                    service = TikTokService(db)

                await service.sync_channel_data(channel)
                logger.info(f"Manual sync completed for channel: {channel.channel_name}")
                return True

            except Exception as e:
                logger.error(f"Manual sync failed for channel {channel_id}: {str(e)}")
                return False


# Singleton instance
scheduler_service = SchedulerService()
