"""
Data processing and transformation utilities
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any
from datetime import datetime


def process_standings_data(standings_response: list) -> pd.DataFrame:
    """
    Process standings data into a clean DataFrame
    
    Args:
        standings_response: Raw standings data from API
        
    Returns:
        Processed DataFrame with standings
    """
    if not standings_response:
        return pd.DataFrame()
    
    # Extract standings from response
    try:
        league_data = standings_response[0].get("league", {})
        standings = league_data.get("standings", [[]])[0]
        
        if not standings:
            return pd.DataFrame()
        
        # Build DataFrame
        data = []
        for team in standings:
            data.append({
                "Rank": team.get("rank"),
                "Team": team.get("team", {}).get("name"),
                "Played": team.get("all", {}).get("played", 0),
                "Won": team.get("all", {}).get("win", 0),
                "Drawn": team.get("all", {}).get("draw", 0),
                "Lost": team.get("all", {}).get("lose", 0),
                "GF": team.get("all", {}).get("goals", {}).get("for", 0),
                "GA": team.get("all", {}).get("goals", {}).get("against", 0),
                "GD": team.get("goalsDiff", 0),
                "Points": team.get("points", 0),
                "Form": team.get("form", ""),
            })
        
        df = pd.DataFrame(data)
        return df
        
    except Exception as e:
        print(f"Error processing standings: {e}")
        return pd.DataFrame()


def process_top_scorers_data(scorers_response: list) -> pd.DataFrame:
    """
    Process top scorers data into a clean DataFrame
    
    Args:
        scorers_response: Raw top scorers data from API
        
    Returns:
        Processed DataFrame with top scorers
    """
    if not scorers_response:
        return pd.DataFrame()
    
    try:
        data = []
        for player_data in scorers_response:
            player = player_data.get("player", {})
            statistics = player_data.get("statistics", [{}])[0]
            goals = statistics.get("goals", {})
            
            data.append({
                "Player": player.get("name"),
                "Team": statistics.get("team", {}).get("name"),
                "Goals": goals.get("total", 0),
                "Assists": statistics.get("goals", {}).get("assists", 0),
                "Appearances": statistics.get("games", {}).get("appearences", 0),
                "Position": statistics.get("games", {}).get("position", ""),
            })
        
        df = pd.DataFrame(data)
        return df
        
    except Exception as e:
        print(f"Error processing top scorers: {e}")
        return pd.DataFrame()


def process_fixtures_data(fixtures_response: list) -> List[Dict[str, Any]]:
    """
    Process fixtures data into a clean list of dictionaries
    
    Args:
        fixtures_response: Raw fixtures data from API
        
    Returns:
        Processed list of fixture dictionaries
    """
    if not fixtures_response:
        return []
    
    try:
        fixtures = []
        for fixture in fixtures_response:
            fixture_info = fixture.get("fixture", {})
            teams = fixture.get("teams", {})
            goals = fixture.get("goals", {})
            league = fixture.get("league", {})
            
            fixtures.append({
                "fixture_id": fixture_info.get("id"),
                "date": fixture_info.get("date"),
                "timestamp": fixture_info.get("timestamp"),
                "venue": fixture_info.get("venue", {}).get("name", "TBD"),
                "home_team": teams.get("home", {}).get("name"),
                "away_team": teams.get("away", {}).get("name"),
                "home_score": goals.get("home"),
                "away_score": goals.get("away"),
                "status": fixture_info.get("status", {}).get("short"),
                "elapsed": fixture_info.get("status", {}).get("elapsed"),
                "league": league.get("name"),
                "league_logo": league.get("logo"),
            })
        
        return fixtures
        
    except Exception as e:
        print(f"Error processing fixtures: {e}")
        return []


def process_match_events(events_response: list) -> List[Dict[str, Any]]:
    """
    Process match events into a clean list
    
    Args:
        events_response: Raw events data from API
        
    Returns:
        Processed list of event dictionaries
    """
    if not events_response:
        return []
    
    try:
        events = []
        for event in events_response:
            time = event.get("time", {})
            team = event.get("team", {})
            player = event.get("player", {})
            assist = event.get("assist", {})
            
            events.append({
                "minute": time.get("elapsed"),
                "extra": time.get("extra"),
                "team": team.get("name"),
                "player": player.get("name"),
                "assist": assist.get("name"),
                "type": event.get("type"),
                "detail": event.get("detail"),
                "comments": event.get("comments"),
            })
        
        # Sort by minute
        events.sort(key=lambda x: x["minute"] if x["minute"] else 0)
        
        return events
        
    except Exception as e:
        print(f"Error processing match events: {e}")
        return []


def calculate_kpis_from_live_matches(live_fixtures: list) -> Dict[str, Any]:
    """
    Calculate KPI metrics from live match data
    
    Args:
        live_fixtures: List of live fixture dictionaries
        
    Returns:
        Dictionary with KPI values
    """
    if not live_fixtures:
        return {
            "total_live_matches": 0,
            "total_goals_today": 0,
            "total_matches_today": 0,
            "top_scorer_name": "N/A",
            "top_scorer_goals": 0,
        }
    
    total_live = len(live_fixtures)
    total_goals = 0
    
    # Calculate total goals
    for fixture in live_fixtures:
        home_score = fixture.get("goals", {}).get("home", 0)
        away_score = fixture.get("goals", {}).get("away", 0)
        if home_score is not None and away_score is not None:
            total_goals += home_score + away_score
    
    return {
        "total_live_matches": total_live,
        "total_goals_today": total_goals,
        "total_matches_today": total_live,  # Can be enhanced with today's date filter
        "top_scorer_name": "N/A",  # Would need additional API call
        "top_scorer_goals": 0,
    }
