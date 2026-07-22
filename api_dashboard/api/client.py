"""
API-Football client wrapper for making requests to the API
"""
import requests
import streamlit as st
from typing import Dict, Optional, Any
from config.settings import API_KEY, API_BASE_URL


class APIFootballClient:
    """Client for interacting with API-Football v3"""
    
    def __init__(self):
        self.base_url = API_BASE_URL
        self.api_key = API_KEY
    
    def _get_headers(self) -> Dict[str, str]:
        """Get headers with current API key"""
        if not self.api_key:
            return {}
        return {"x-apisports-key": self.api_key}
    
    @st.cache_data(ttl=300, show_spinner=False)
    def _make_request(_self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict:
        """
        Make one cached GET request to the API.
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            
        Returns:
            JSON response as dictionary
        """
        if not _self.api_key:
            return {"response": [], "errors": ["API key not configured"]}
        
        try:
            url = f"{_self.base_url}{endpoint}"
            headers = _self._get_headers()
            
            response = requests.get(url, headers=headers, params=params, timeout=10)
            if response.status_code == 429:
                return {"response": [], "errors": ["Daily API quota reached"]}
            response.raise_for_status()
            
            data = response.json()
            
            # Check for API errors
            if "errors" in data and data["errors"]:
                error_msg = data['errors']
                
                # Never retry with another account when the quota is exhausted.
                if any("limit" in str(err).lower() for err in error_msg):
                    return {"response": [], "errors": ["Daily API quota reached"]}
                
            return data
            
        except requests.exceptions.RequestException as e:
            return {"response": [], "errors": [str(e)]}
        except Exception as e:
            return {"response": [], "errors": [str(e)]}
    
    def display_api_status(self):
        """
        Display non-sensitive API configuration status in the sidebar.
        """
        if not self.api_key:
            return
        st.sidebar.markdown("---")
        st.sidebar.success("API-Football key configured")
        st.sidebar.caption("Responses are cached for 5 minutes to conserve quota.")
    
    def _check_and_display_errors(self, data: Dict) -> bool:
        """
        Check response for errors and display them to user
        
        Args:
            data: API response dictionary
            
        Returns:
            True if there are errors, False otherwise
        """
        if "errors" in data and data["errors"]:
            errors = data["errors"]
            if isinstance(errors, dict) and not errors:
                # Empty error dict is not an error
                return False
            
            # Check specific error types
            if errors == ["API key not configured"]:
                st.error("API key not configured. Add API_FOOTBALL_KEY to a local .env file.")
                return True
            elif errors == ["Daily API quota reached"]:
                st.error("The daily API quota has been reached. Try again after the provider resets it.")
                return True
            else:
                st.warning(f"API warning: {errors}")
                return True
        return False
    
    def get_live_fixtures(self) -> list:
        """Get all currently live fixtures"""
        data = self._make_request("/fixtures", params={"live": "all"})
        self._check_and_display_errors(data)
        return data.get("response", [])
    
    def get_fixtures_by_date(self, date: str) -> list:
        """
        Get fixtures for a specific date
        
        Args:
            date: Date in YYYY-MM-DD format
        """
        data = self._make_request("/fixtures", params={"date": date})
        self._check_and_display_errors(data)
        return data.get("response", [])
    
    def get_fixture_events(self, fixture_id: int) -> list:
        """
        Get events for a specific fixture
        
        Args:
            fixture_id: Fixture ID
        """
        data = self._make_request("/fixtures/events", params={"fixture": fixture_id})
        self._check_and_display_errors(data)
        return data.get("response", [])
    
    def get_standings(self, league_id: int, season: int) -> list:
        """
        Get standings for a league
        
        Args:
            league_id: League ID
            season: Season year (e.g., 2024)
        """
        data = self._make_request("/standings", params={"league": league_id, "season": season})
        self._check_and_display_errors(data)
        return data.get("response", [])
    
    def get_top_scorers(self, league_id: int, season: int) -> list:
        """
        Get top scorers for a league
        
        Args:
            league_id: League ID
            season: Season year
        """
        data = self._make_request("/players/topscorers", params={"league": league_id, "season": season})
        self._check_and_display_errors(data)
        return data.get("response", [])
    
    def get_leagues(self, season: int) -> list:
        """
        Get available leagues for a season
        
        Args:
            season: Season year
        """
        data = self._make_request("/leagues", params={"season": season})
        self._check_and_display_errors(data)
        return data.get("response", [])
    
    def get_fixtures_by_league(self, league_id: int, season: int, limit: int = 15) -> list:
        """
        Get upcoming fixtures for a league
        
        Args:
            league_id: League ID
            season: Season year
            limit: Number of fixtures to return (applied after fetching)
        
        Note: Free plans don't support the 'next' parameter, so we fetch
        all fixtures for the league/season and filter client-side.
        """
        # Free plan: use league and season only (no 'next' parameter)
        data = self._make_request("/fixtures", params={
            "league": league_id,
            "season": season,
        })
        self._check_and_display_errors(data)
        
        # Filter to only upcoming fixtures and limit results
        fixtures = data.get("response", [])
        
        # Filter for upcoming matches (status NS = Not Started or TBD = To Be Determined)
        from datetime import datetime
        now = datetime.now().timestamp()
        
        upcoming = []
        for fixture in fixtures:
            fixture_timestamp = fixture.get("fixture", {}).get("timestamp", 0)
            status = fixture.get("fixture", {}).get("status", {}).get("short", "")
            
            # Include only future matches
            if fixture_timestamp > now and status in ["NS", "TBD"]:
                upcoming.append(fixture)
        
        # Sort by timestamp and limit
        upcoming.sort(key=lambda x: x.get("fixture", {}).get("timestamp", 0))
        return upcoming[:limit]
