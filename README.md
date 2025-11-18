# Cross-Platform Analytics Dashboard

A unified analytics dashboard for YouTube and TikTok with AI-generated insights, engagement rate calculations, audience overlap analysis, competitor tracking, and exportable reports.

## Features

### Core Analytics
- **Data Aggregation** - Unified view of YouTube Analytics API and TikTok Business API data
- **Engagement Metrics** - Comprehensive engagement rate calculations (likes, comments, shares)
- **Audience Demographics** - Age, gender, geography, and device breakdowns
- **Audience Overlap** - Cross-platform audience similarity analysis

### AI-Powered Insights
- **Performance Insights** - AI-generated analysis of your content performance
- **Content Recommendations** - Smart suggestions for content strategy
- **Trend Detection** - Automated identification of performance trends
- **Growth Predictions** - ML-based forecasting of subscribers and views

### Optimal Posting
- **Best Times Analysis** - Data-driven posting time recommendations
- **Day/Hour Heatmaps** - Visual representation of optimal posting windows
- **Platform-Specific Suggestions** - Tailored timing for YouTube vs TikTok

### Competitor Intelligence
- **Competitor Tracking** - Monitor multiple competitors per platform
- **Benchmark Comparisons** - Side-by-side performance metrics
- **Market Position Analysis** - Understand your competitive standing

### Reporting
- **PDF Reports** - Professional, branded reports for clients
- **Excel Exports** - Detailed data for further analysis
- **Scheduled Generation** - Automated report creation

## Tech Stack

### Backend
- **FastAPI** - High-performance async Python framework
- **PostgreSQL** - Primary database with async support
- **Redis** - Caching and session storage
- **SQLAlchemy** - ORM with async support
- **APScheduler** - Background job scheduling
- **OpenAI** - AI insights generation

### Frontend
- **React 18** - Modern React with hooks
- **TypeScript** - Type-safe development
- **Recharts** - Beautiful, responsive charts
- **Tailwind CSS** - Utility-first styling
- **Vite** - Fast development and building

### Infrastructure
- **Docker** - Containerized deployment
- **Nginx** - Production web server

## Getting Started

### Prerequisites
- Docker and Docker Compose
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)

### Quick Start with Docker

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Cross-Platform-Analytics-Dashboard
   ```

2. **Set up environment variables**
   ```bash
   cp backend/.env.example .env
   ```

   Edit `.env` and add your API keys:
   - `YOUTUBE_API_KEY` - From Google Cloud Console
   - `YOUTUBE_CLIENT_ID` / `YOUTUBE_CLIENT_SECRET` - OAuth credentials
   - `TIKTOK_CLIENT_KEY` / `TIKTOK_CLIENT_SECRET` - TikTok Developer Portal
   - `OPENAI_API_KEY` - For AI insights (optional)
   - `SECRET_KEY` - Random string for JWT tokens

3. **Start the application**
   ```bash
   docker-compose up --build
   ```

4. **Access the dashboard**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Local Development

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your settings

# Run database migrations
# First ensure PostgreSQL is running

# Start the server
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

## API Documentation

Once running, visit http://localhost:8000/docs for interactive API documentation.

### Key Endpoints

#### Authentication
- `POST /api/v1/auth/register` - Create new account
- `POST /api/v1/auth/login` - Get access token

#### Channels
- `GET /api/v1/channels` - List connected channels
- `POST /api/v1/channels` - Connect new channel
- `POST /api/v1/channels/{id}/sync` - Trigger data sync

#### Analytics
- `GET /api/v1/analytics/overview` - Performance overview
- `GET /api/v1/analytics/engagement` - Engagement metrics
- `GET /api/v1/analytics/demographics` - Audience data
- `GET /api/v1/analytics/optimal-times` - Best posting times
- `GET /api/v1/analytics/platform-comparison` - Cross-platform compare

#### Content
- `GET /api/v1/content` - List all content
- `GET /api/v1/content/top` - Top performing content
- `GET /api/v1/content/performance` - Performance summary

#### Competitors
- `GET /api/v1/competitors` - List tracked competitors
- `POST /api/v1/competitors` - Add competitor
- `GET /api/v1/competitors/benchmark` - Benchmark comparison
- `GET /api/v1/competitors/analysis` - Competitive analysis

#### Reports
- `GET /api/v1/reports` - List reports
- `POST /api/v1/reports` - Generate new report
- `GET /api/v1/reports/{id}/download/pdf` - Download PDF
- `GET /api/v1/reports/{id}/download/excel` - Download Excel

#### Insights
- `GET /api/v1/insights` - List AI insights
- `POST /api/v1/insights/generate` - Generate new insights
- `GET /api/v1/insights/predictions` - Growth predictions

## Connecting Your Channels

### YouTube

1. Create a project in [Google Cloud Console](https://console.cloud.google.com/)
2. Enable YouTube Data API v3 and YouTube Analytics API
3. Create OAuth 2.0 credentials
4. Add credentials to your `.env` file
5. Connect your channel in the Settings page

### TikTok

1. Create an app in [TikTok Developer Portal](https://developers.tiktok.com/)
2. Request access to the Business API
3. Get your client key and secret
4. Add credentials to your `.env` file
5. Connect your account in the Settings page

## Scheduled Tasks

The application runs background tasks for:
- **Channel Sync** - Every 6 hours (configurable)
- **Daily Insights** - 6:00 AM daily
- **Competitor Sync** - Weekly on Mondays

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/           # API routes
│   │   ├── core/          # Config, database, security
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic
│   │   └── main.py        # Application entry
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── pages/         # Page components
│   │   ├── hooks/         # Custom hooks
│   │   ├── services/      # API client
│   │   └── styles/        # CSS
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

MIT License - see LICENSE file for details
