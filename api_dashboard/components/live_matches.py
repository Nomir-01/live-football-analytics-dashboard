"""
Live Matches component for displaying currently ongoing matches
"""
import streamlit as st
from typing import List, Dict, Any
from api.endpoints import format_match_time, get_event_icon


def render_live_matches_with_events(live_fixtures: List[Dict[str, Any]], api_client):
    """
    Render live matches section with expandable events
    
    Args:
        live_fixtures: List of live fixture data
        api_client: API client instance for fetching events
    """
    st.subheader("🔴 Live Matches")
    
    if not live_fixtures:
        st.info("No live matches at the moment. Check back during match hours!")
        return
    
    # Display live matches in expandable cards
    for idx, fixture in enumerate(live_fixtures):
        fixture_data = fixture.get("fixture", {})
        teams = fixture.get("teams", {})
        goals = fixture.get("goals", {})
        league = fixture.get("league", {})
        status = fixture_data.get("status", {})
        
        home_team = teams.get("home", {}).get("name", "Unknown")
        away_team = teams.get("away", {}).get("name", "Unknown")
        home_score = goals.get("home", 0) if goals.get("home") is not None else 0
        away_score = goals.get("away", 0) if goals.get("away") is not None else 0
        league_name = league.get("name", "")
        fixture_id = fixture_data.get("id")
        
        elapsed = status.get("elapsed")
        status_short = status.get("short", "")
        time_display = format_match_time(elapsed, status_short)
        
        # Create expandable match card
        with st.expander(
            f"⚽ {home_team} {home_score} - {away_score} {away_team} | {time_display}",
            expanded=(idx == 0)  # First match expanded by default
        ):
            # Match header with more details
            col1, col2, col3 = st.columns([2, 1, 2])
            
            with col1:
                st.markdown(f"### {home_team}")
                st.caption(f"Home")
            
            with col2:
                st.markdown(f"<div style='text-align: center'><h1>{home_score} - {away_score}</h1></div>", unsafe_allow_html=True)
                st.markdown(f"<div style='text-align: center; color: #FF5252; font-weight: bold;'>{time_display}</div>", unsafe_allow_html=True)
            
            with col3:
                st.markdown(f"### {away_team}")
                st.caption(f"Away")
            
            st.markdown(f"**🏆 League:** {league_name}")
            
            st.divider()
            
            # Fetch and display events
            with st.spinner("Loading match events..."):
                from data.processor import process_match_events
                events_data = api_client.get_fixture_events(fixture_id)
                events = process_match_events(events_data)
            
            if events:
                st.markdown("### 📋 Match Events")
                
                # Display events in a more visual way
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
                        event_color = "#4CAF50"
                    elif event_type == "Card":
                        card_color = "Yellow" if detail == "Yellow Card" else "Red"
                        event_text = f"**{player}** - {card_color} Card"
                        icon = "🟨" if card_color == "Yellow" else "🟥"
                        event_color = "#FFC107" if card_color == "Yellow" else "#F44336"
                    elif event_type == "subst":
                        event_text = f"**{player}** (substitution)"
                        event_color = "#2196F3"
                    else:
                        event_text = f"**{player}** - {detail}"
                        event_color = "#9E9E9E"
                    
                    # Display event with styling
                    st.markdown(
                        f"""
                        <div style='padding: 8px; margin: 4px 0; border-left: 4px solid {event_color}; background-color: rgba(0,0,0,0.02); border-radius: 4px;'>
                            <span style='font-weight: bold; color: {event_color};'>{minute_display}</span>
                            <span style='font-size: 1.2em; margin: 0 8px;'>{icon}</span>
                            <span>{event_text}</span>
                            <span style='color: #666; font-size: 0.9em;'> ({team})</span>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
            else:
                st.info("No events recorded yet for this match.")
            
            st.divider()
