"""
Fixtures component for displaying upcoming matches
"""
import streamlit as st
from typing import List, Dict, Any
from datetime import datetime


def render_upcoming_fixtures(fixtures: List[Dict[str, Any]]):
    """
    Render upcoming fixtures section
    
    Args:
        fixtures: List of fixture dictionaries
    """
    st.subheader("📅 Upcoming Fixtures")
    
    if not fixtures:
        st.info("No upcoming fixtures available for the selected league.")
        return
    
    # Display fixtures
    for fixture in fixtures[:10]:  # Limit to 10 fixtures
        date = fixture.get("date")
        home_team = fixture.get("home_team", "Unknown")
        away_team = fixture.get("away_team", "Unknown")
        venue = fixture.get("venue", "TBD")
        
        # Format date
        if date:
            try:
                dt = datetime.fromisoformat(date.replace('Z', '+00:00'))
                date_display = dt.strftime("%b %d, %Y %H:%M")
            except:
                date_display = date
        else:
            date_display = "TBD"
        
        # Create fixture card
        with st.container():
            col1, col2, col3 = st.columns([3, 1, 3])
            
            with col1:
                st.markdown(f"**{home_team}**")
            
            with col2:
                st.markdown("<div style='text-align: center'>vs</div>", unsafe_allow_html=True)
            
            with col3:
                st.markdown(f"**{away_team}**")
            
            col_date, col_venue = st.columns(2)
            with col_date:
                st.caption(f"🕒 {date_display}")
            with col_venue:
                st.caption(f"🏟️ {venue}")
            
            st.divider()


def render_fixtures_calendar_view(fixtures: List[Dict[str, Any]]):
    """
    Render fixtures in a calendar-style view grouped by date
    
    Args:
        fixtures: List of fixture dictionaries
    """
    if not fixtures:
        return
    
    # Group fixtures by date
    from collections import defaultdict
    fixtures_by_date = defaultdict(list)
    
    for fixture in fixtures:
        date = fixture.get("date")
        if date:
            try:
                dt = datetime.fromisoformat(date.replace('Z', '+00:00'))
                date_key = dt.strftime("%Y-%m-%d")
                fixtures_by_date[date_key].append((dt, fixture))
            except:
                pass
    
    # Display grouped by date
    for date_key in sorted(fixtures_by_date.keys())[:7]:  # Show next 7 days
        fixtures_on_date = fixtures_by_date[date_key]
        
        # Format date header
        dt = fixtures_on_date[0][0]
        date_header = dt.strftime("%A, %B %d, %Y")
        
        st.markdown(f"### {date_header}")
        
        for _, fixture in sorted(fixtures_on_date, key=lambda x: x[0]):
            home_team = fixture.get("home_team", "Unknown")
            away_team = fixture.get("away_team", "Unknown")
            time = fixtures_on_date[0][0].strftime("%H:%M")
            
            col1, col2, col3 = st.columns([3, 1, 3])
            with col1:
                st.write(home_team)
            with col2:
                st.write(f"{time}")
            with col3:
                st.write(away_team)
        
        st.divider()
