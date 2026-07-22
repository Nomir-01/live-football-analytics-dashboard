"""
Match Events component for displaying goals, cards, and substitutions
"""
import streamlit as st
from typing import List, Dict, Any
from api.endpoints import get_event_icon


def render_match_events(events: List[Dict[str, Any]], home_team: str, away_team: str):
    """
    Render match events (goals, cards, substitutions)
    
    Args:
        events: List of event dictionaries
        home_team: Home team name
        away_team: Away team name
    """
    st.subheader(f"📋 Match Events: {home_team} vs {away_team}")
    
    if not events:
        st.info("No events recorded yet for this match.")
        return
    
    # Display events in chronological order
    for event in events:
        minute = event.get("minute", 0)
        extra = event.get("extra")
        team = event.get("team", "")
        player = event.get("player", "Unknown")
        assist = event.get("assist")
        event_type = event.get("type", "")
        detail = event.get("detail", "")
        
        # Format minute display
        minute_display = f"{minute}'"
        if extra:
            minute_display = f"{minute}+{extra}'"
        
        # Get event icon
        icon = get_event_icon(event_type)
        
        # Determine event detail
        if event_type == "Goal":
            if assist:
                event_text = f"**{player}** (assist: {assist})"
            else:
                event_text = f"**{player}**"
        elif event_type == "Card":
            card_color = "Yellow" if detail == "Yellow Card" else "Red"
            event_text = f"**{player}** - {card_color} Card"
            icon = "🟨" if card_color == "Yellow" else "🟥"
        elif event_type == "subst":
            event_text = f"**{player}** (substitution)"
        else:
            event_text = f"**{player}** - {detail}"
        
        # Display event
        col1, col2, col3 = st.columns([1, 1, 8])
        
        with col1:
            st.markdown(f"**{minute_display}**")
        
        with col2:
            st.markdown(icon)
        
        with col3:
            st.markdown(f"{event_text} ({team})")
        
        st.divider()


def render_match_events_sidebar(fixture_id: int, api_client):
    """
    Render match events in the sidebar for a selected fixture
    
    Args:
        fixture_id: Selected fixture ID
        api_client: API client instance
    """
    with st.sidebar:
        st.header("Match Details")
        
        with st.spinner("Loading match events..."):
            events_data = api_client.get_fixture_events(fixture_id)
        
        if not events_data:
            st.info("No detailed events available for this match.")
            return
        
        # Process events
        from data.processor import process_match_events
        events = process_match_events(events_data)
        
        if not events:
            st.info("No events recorded yet.")
            return
        
        # Display events
        for event in events:
            minute = event.get("minute", 0)
            extra = event.get("extra")
            team = event.get("team", "")
            player = event.get("player", "Unknown")
            event_type = event.get("type", "")
            detail = event.get("detail", "")
            
            minute_display = f"{minute}'"
            if extra:
                minute_display = f"{minute}+{extra}'"
            
            icon = get_event_icon(event_type)
            
            st.markdown(f"{icon} **{minute_display}** - {player} ({team})")
            st.caption(detail)
            st.divider()
