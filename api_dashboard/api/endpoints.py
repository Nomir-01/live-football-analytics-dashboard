"""
Helper functions for working with API endpoints and data
"""
from datetime import datetime
from config.settings import DEFAULT_SEASON
from typing import Dict, Any


def get_current_season() -> int:
    """
    Get the current football season year
    
    Returns:
        Current season year (e.g., 2024)
    
    API_FOOTBALL_SEASON can be set when an account has access to a different
    season than the automatically selected one.
    """
    if DEFAULT_SEASON:
        return int(DEFAULT_SEASON)
    now = datetime.now()
    return now.year if now.month >= 7 else now.year - 1


def format_match_time(elapsed: int, status: str) -> str:
    """
    Format match time display
    
    Args:
        elapsed: Minutes elapsed
        status: Match status (e.g., '1H', '2H', 'HT')
        
    Returns:
        Formatted time string
    """
    status_map = {
        "1H": "1st Half",
        "HT": "Half Time",
        "2H": "2nd Half",
        "ET": "Extra Time",
        "P": "Penalties",
        "FT": "Full Time",
        "AET": "After Extra Time",
        "PEN": "Penalties"
    }
    
    status_display = status_map.get(status, status)
    
    if elapsed:
        return f"{elapsed}' - {status_display}"
    return status_display


def get_event_icon(event_type: str) -> str:
    """
    Get emoji icon for event type
    
    Args:
        event_type: Event type (e.g., 'Goal', 'Card', 'subst')
        
    Returns:
        Emoji icon
    """
    icons = {
        "Goal": "⚽",
        "Card": "🟨",
        "Red Card": "🟥",
        "Yellow Card": "🟨",
        "subst": "🔄",
        "Var": "📺",
    }
    return icons.get(event_type, "•")


def parse_fixture_status(fixture: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parse fixture status information
    
    Args:
        fixture: Fixture data from API
        
    Returns:
        Dictionary with parsed status information
    """
    fixture_data = fixture.get("fixture", {})
    status = fixture_data.get("status", {})
    
    return {
        "is_live": status.get("short") in ["1H", "2H", "HT", "ET", "P"],
        "is_finished": status.get("short") in ["FT", "AET", "PEN"],
        "is_scheduled": status.get("short") in ["NS", "TBD"],
        "status_short": status.get("short", ""),
        "status_long": status.get("long", ""),
        "elapsed": status.get("elapsed"),
    }


def format_team_name(team_name: str, max_length: int = 20) -> str:
    """
    Format team name with length limit
    
    Args:
        team_name: Full team name
        max_length: Maximum length
        
    Returns:
        Formatted team name
    """
    if len(team_name) <= max_length:
        return team_name
    return team_name[:max_length-3] + "..."
