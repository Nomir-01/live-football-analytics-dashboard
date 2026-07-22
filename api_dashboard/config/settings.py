"""
Configuration settings for the Football Analytics Dashboard
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API configuration. The application intentionally supports one key only.
# Rotating accounts to bypass provider quotas can violate provider terms.
API_KEY = os.getenv("API_FOOTBALL_KEY")

API_HOST = os.getenv("API_FOOTBALL_HOST", "v3.football.api-sports.io")
API_BASE_URL = f"https://{API_HOST}"

# API Endpoints
ENDPOINTS = {
    "fixtures": "/fixtures",
    "fixtures_live": "/fixtures?live=all",
    "standings": "/standings",
    "top_scorers": "/players/topscorers",
    "leagues": "/leagues",
    "fixtures_events": "/fixtures/events",
}

# Optional season override. When omitted, the dashboard selects the current
# European football season in api/endpoints.py.
DEFAULT_SEASON = os.getenv("API_FOOTBALL_SEASON")

# Popular Leagues (ID: Name)
POPULAR_LEAGUES = {
    39: "Premier League",
    140: "La Liga",
    78: "Bundesliga",
    135: "Serie A",
    61: "Ligue 1",
    94: "Primeira Liga",
    88: "Eredivisie",
    203: "Süper Lig",
    2: "UEFA Champions League",
}

# Auto-refresh interval for live matches (seconds)
LIVE_REFRESH_INTERVAL = 30

# UI Configuration
PAGE_TITLE = "⚽ Football Analytics Dashboard"
PAGE_ICON = "⚽"
LAYOUT = "wide"

# Colors for UI
COLORS = {
    "win": "#4CAF50",
    "draw": "#FFC107",
    "loss": "#F44336",
    "primary": "#1E88E5",
    "success": "#4CAF50",
    "warning": "#FF9800",
    "danger": "#F44336",
}
