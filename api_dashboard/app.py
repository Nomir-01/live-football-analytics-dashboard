"""
Football Analytics Dashboard - Main Application
Built with Streamlit and API-Football v3
"""
import streamlit as st
from datetime import datetime
import time

# Import configuration
from config.settings import (
    PAGE_TITLE,
    PAGE_ICON,
    LAYOUT,
    POPULAR_LEAGUES,
    LIVE_REFRESH_INTERVAL,
)

# Import API client
from api.client import APIFootballClient
from api.endpoints import get_current_season

# Import data processors
from data.processor import (
    process_standings_data,
    process_top_scorers_data,
    process_fixtures_data,
    calculate_kpis_from_live_matches,
)

# Import UI components
from components.kpi_cards import render_kpi_cards
from components.live_matches import render_live_matches_with_events
from components.standings import render_standings
from components.top_scorers import render_top_scorers, render_top_scorers_chart
from components.fixtures import render_upcoming_fixtures


# Configure page
st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout=LAYOUT,
    initial_sidebar_state="expanded",
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main {
        padding: 0rem 1rem;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 5px;
    }
    h1 {
        color: #1E88E5;
        padding-bottom: 1rem;
    }
    h2 {
        color: #424242;
        padding-top: 1rem;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        padding-left: 24px;
        padding-right: 24px;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize session state variables"""
    if "selected_league_id" not in st.session_state:
        st.session_state.selected_league_id = 39  # Premier League default
    if "selected_fixture_id" not in st.session_state:
        st.session_state.selected_fixture_id = None
    if "last_refresh" not in st.session_state:
        st.session_state.last_refresh = time.time()


def main():
    """Main application function"""
    
    # Initialize session state
    initialize_session_state()
    
    # Initialize API client
    api_client = APIFootballClient()
    
    # Get current season
    current_season = get_current_season()
    
    # Header
    st.title(PAGE_TITLE)
    st.markdown(f"*Real-time football analytics powered by API-Football | Season {current_season}*")
    
    # Sidebar - League Selector
    with st.sidebar:
        st.header("⚙️ Settings")
        
        # League selection
        league_names = list(POPULAR_LEAGUES.values())
        league_ids = list(POPULAR_LEAGUES.keys())
        
        # Get current index
        current_index = (league_names.index(POPULAR_LEAGUES[st.session_state.selected_league_id])
                        if st.session_state.selected_league_id in POPULAR_LEAGUES
                        else 0)
        
        selected_league_name = st.selectbox(
            "Select League",
            options=league_names,
            index=current_index,
            key="league_selector"
        )
        
        # Update selected league ID and trigger rerun if changed
        new_league_id = league_ids[league_names.index(selected_league_name)]
        if new_league_id != st.session_state.selected_league_id:
            st.session_state.selected_league_id = new_league_id
            st.cache_data.clear()  # Clear cache when league changes
            st.rerun()
        
        st.divider()
        
        # Refresh controls
        st.markdown("### 🔄 Auto-Refresh")
        auto_refresh = st.checkbox("Enable auto-refresh", value=True)
        
        if auto_refresh:
            st.caption(f"Refreshes every {LIVE_REFRESH_INTERVAL}s")
            
            # Auto-refresh logic
            if time.time() - st.session_state.last_refresh > LIVE_REFRESH_INTERVAL:
                st.session_state.last_refresh = time.time()
                st.rerun()
        
        if st.button("🔄 Refresh Now", use_container_width=True):
            st.cache_data.clear()
            st.session_state.last_refresh = time.time()
            st.rerun()
        
        st.divider()
        
        # About section
        st.markdown("### ℹ️ About")
        st.caption(
            "This dashboard provides real-time football analytics "
            "using data from API-Football v3."
        )
        st.caption(f"Last updated: {datetime.now().strftime('%H:%M:%S')}")
    
    # Display API status in sidebar (outside the with st.sidebar block)
    api_client.display_api_status()
    
    # Fetch live matches for KPIs
    with st.spinner("Loading live matches..."):
        live_fixtures = api_client.get_live_fixtures()
    
    # Calculate and display KPIs
    kpis = calculate_kpis_from_live_matches(live_fixtures)
    render_kpi_cards(kpis)
    
    st.divider()
    
    # Main content area with tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🔴 Live Matches",
        "📊 Standings",
        "⚽ Top Scorers",
        "📅 Fixtures",
        "📈 Statistics"
    ])
    
    # Tab 1: Live Matches
    with tab1:
        render_live_matches_with_events(live_fixtures, api_client)
    
    # Tab 2: Standings
    with tab2:
        with st.spinner("Loading standings..."):
            standings_response = api_client.get_standings(
                league_id=st.session_state.selected_league_id,
                season=current_season
            )
            standings_df = process_standings_data(standings_response)
        
        render_standings(standings_df)
    
    # Tab 3: Top Scorers
    with tab3:
        with st.spinner("Loading top scorers..."):
            scorers_response = api_client.get_top_scorers(
                league_id=st.session_state.selected_league_id,
                season=current_season
            )
            scorers_df = process_top_scorers_data(scorers_response)
        
        # Display table and chart in full width with proper spacing
        render_top_scorers(scorers_df, POPULAR_LEAGUES.get(st.session_state.selected_league_id, "League"))
        
        st.divider()
        
        render_top_scorers_chart(scorers_df)
    
    # Tab 4: Fixtures
    with tab4:
        with st.spinner("Loading upcoming fixtures..."):
            fixtures_response = api_client.get_fixtures_by_league(
                league_id=st.session_state.selected_league_id,
                season=current_season,
                limit=15
            )
            fixtures = process_fixtures_data(fixtures_response)
        
        render_upcoming_fixtures(fixtures)
    
    # Tab 5: Statistics
    with tab5:
        st.subheader("📈 League Statistics")
        st.info("Advanced statistics and visualizations coming soon!")
        
        # Placeholder for future features
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### Upcoming Features")
            st.markdown("""
            - Team performance trends
            - Head-to-head comparisons
            - Player statistics and rankings
            - Match predictions
            - Historical data analysis
            """)
        
        with col2:
            st.markdown("### Current Coverage")
            st.markdown(f"""
            - **Leagues**: {len(POPULAR_LEAGUES)} major leagues
            - **Live Updates**: Every {LIVE_REFRESH_INTERVAL} seconds
            - **Season**: {current_season}/{current_season + 1}
            - **Data Source**: API-Football v3
            """)
    
    # Footer
    st.divider()
    st.markdown(
        "<div style='text-align: center; color: #666; padding: 1rem;'>"
        "Built with ❤️ using Streamlit | Data from API-Football"
        "</div>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
