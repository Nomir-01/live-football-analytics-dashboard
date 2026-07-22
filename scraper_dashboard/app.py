import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import numpy as np
import importlib
import sys

# Reload scraper module to get latest changes
if 'scraper' in sys.modules:
    import scraper
    importlib.reload(scraper)
    from scraper import ESPNScraper
else:
    from scraper import ESPNScraper

# Page configuration
st.set_page_config(
    page_title="Football Dashboard",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Initialize scraper
@st.cache_resource
def get_scraper():
    return ESPNScraper()

scraper = get_scraper()

# Sidebar
st.sidebar.title("⚽ Football Dashboard")
st.sidebar.markdown("---")

# League selection
selected_league = st.sidebar.selectbox(
    "Select League",
    options=list(scraper.LEAGUES.keys()),
    index=0
)

league_code = scraper.LEAGUES[selected_league]

# Date selection for fixtures
st.sidebar.markdown("### Fixtures Date")
selected_date = st.sidebar.date_input(
    "Select Date",
    value=datetime.now().date(),
    min_value=datetime.now().date() - timedelta(days=730),  # 2 years back
    max_value=datetime.now().date() + timedelta(days=365),  # 1 year forward
)

date_str = selected_date.strftime("%Y%m%d")

# Auto-refresh option
st.sidebar.markdown("---")
auto_refresh = st.sidebar.checkbox("Auto-refresh (30s)", value=False)
if auto_refresh:
    st.sidebar.info("Page will refresh every 30 seconds")

# Refresh button
if st.sidebar.button("🔄 Refresh Data", use_container_width=True):
    st.cache_data.clear()
    st.cache_resource.clear()
    st.rerun()

# Main content
st.title(f"{selected_league} Dashboard")
st.markdown(f"**Date:** {selected_date.strftime('%A, %B %d, %Y')}")

# Create tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs(["🔴 Live Matches", "📅 Fixtures", "🏆 Standings", "⚽ Top Scorers", "📋 Match Details"])

# Tab 1: Live Matches
with tab1:
    st.header("Live Matches")
    
    @st.cache_data(ttl=30)
    def get_live_matches(league, date):
        fixtures = scraper.get_fixtures(league, date)
        return [match for match in fixtures if match['is_live']]
    
    live_matches = get_live_matches(league_code, date_str)
    
    if live_matches:
        for match in live_matches:
            col1, col2, col3 = st.columns([2, 1, 2])
            
            with col1:
                st.markdown(f"### {match['home_team']}")
            
            with col2:
                st.markdown(f"<div class='live-indicator'>● LIVE</div>", unsafe_allow_html=True)
                st.markdown(f"## {match['home_score']} - {match['away_score']}")
                st.caption(match['status'])
            
            with col3:
                st.markdown(f"### {match['away_team']}")
            
            st.markdown("---")
    else:
        st.info("No live matches at the moment. Check the Fixtures tab for upcoming games.")

# Tab 2: Fixtures
with tab2:
    st.header(f"Fixtures - {selected_date.strftime('%B %d, %Y')}")
    
    @st.cache_data(ttl=300)
    def get_all_fixtures(league, date):
        return scraper.get_fixtures(league, date)
    
    fixtures = get_all_fixtures(league_code, date_str)
    
    if fixtures:
        # Check if selected date is in the past
        is_past_date = selected_date < datetime.now().date()
        
        # Separate live, finished, and upcoming matches
        live = [m for m in fixtures if m.get('is_live', False)]
        finished = [m for m in fixtures if 'FT' in m['status'] or 'Full Time' in m['status']]
        upcoming = [m for m in fixtures if not m.get('is_live', False) and 'FT' not in m['status'] and 'Full Time' not in m['status']]
        
        # Display stats
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Matches", len(fixtures))
        
        if is_past_date:
            # For past dates, only show finished matches count
            col2.metric("Results", len(finished))
            col3.metric("", "")
            col4.metric("", "")
        else:
            col2.metric("Live", len(live))
            col3.metric("Finished", len(finished))
            col4.metric("Upcoming", len(upcoming))
        
        st.markdown("---")
        
        # Add session state for selected match
        if 'selected_match_id' not in st.session_state:
            st.session_state.selected_match_id = None
        
        # Display all fixtures in ESPN-style cards
        for idx, match in enumerate(fixtures):
            # Create a card-like container
            with st.container():
                # Match status badge
                if match.get('is_live', False) and not is_past_date:
                    status_html = f"<span class='live-indicator'>● LIVE</span>"
                elif 'FT' in match['status']:
                    status_html = f"<span style='color: #666; font-weight: bold;'>FT</span>"
                else:
                    status_html = f"<span style='color: #666;'>{match['status']}</span>"
                
                st.markdown(status_html, unsafe_allow_html=True)
                
                # Teams and scores in horizontal layout
                col1, col2, col3, col4, col5 = st.columns([4, 1, 1, 1, 4])
                
                with col1:
                    st.markdown(f"<div style='text-align: right;'><span style='font-size: 1.5em; font-weight: bold;'>{match['home_team']}</span></div>", unsafe_allow_html=True)
                
                with col2:
                    st.markdown(f"<div style='text-align: center; font-size: 2em; font-weight: bold;'>{match['home_score']}</div>", unsafe_allow_html=True)
                
                with col3:
                    st.markdown(f"<div style='text-align: center; font-size: 1.5em; color: #666;'>-</div>", unsafe_allow_html=True)
                
                with col4:
                    st.markdown(f"<div style='text-align: center; font-size: 2em; font-weight: bold;'>{match['away_score']}</div>", unsafe_allow_html=True)
                
                with col5:
                    st.markdown(f"<div style='text-align: left;'><span style='font-size: 1.5em; font-weight: bold;'>{match['away_team']}</span></div>", unsafe_allow_html=True)
                
                # Venue information
                st.caption(f"📍 {match['venue']}")
                
                # View match details button
                if match.get('game_id'):
                    if st.button(f"📋 View Match Details", key=f"view_{idx}", use_container_width=True):
                        st.session_state.selected_match_id = match.get('game_id')
                        # Store match data for quick access
                        st.session_state.selected_match_data = {
                            'game_id': match.get('game_id'),
                            'home_team': match.get('home_team'),
                            'away_team': match.get('away_team'),
                            'home_score': match.get('home_score'),
                            'away_score': match.get('away_score'),
                            'status': match.get('status'),
                            'venue': match.get('venue'),
                            'home_scorers': match.get('home_scorers', []),
                            'away_scorers': match.get('away_scorers', []),
                            'competition': selected_league,
                            'date': selected_date.strftime('%B %d, %Y')
                        }
                        st.rerun()
                
                # Show goal scorers for completed matches
                if 'FT' in match['status']:
                    st.markdown("") # spacing
                    scorer_col1, scorer_col2 = st.columns(2)
                    
                    with scorer_col1:
                        st.markdown(f"**{match['home_team']}**")
                        home_scorers = match.get('home_scorers', [])
                        if home_scorers and len(home_scorers) > 0:
                            for scorer in home_scorers:
                                st.markdown(f"⚽ {scorer}")
                        else:
                            # Only show "No Goals" if score is actually 0
                            if match.get('home_score') == '0':
                                st.caption("No Goals")
                            else:
                                st.caption(f"{match.get('home_score', '-')} goal(s)")
                    
                    with scorer_col2:
                        st.markdown(f"**{match['away_team']}**")
                        away_scorers = match.get('away_scorers', [])
                        if away_scorers and len(away_scorers) > 0:
                            for scorer in away_scorers:
                                st.markdown(f"⚽ {scorer}")
                        else:
                            # Only show "No Goals" if score is actually 0
                            if match.get('away_score') == '0':
                                st.caption("No Goals")
                            else:
                                st.caption(f"{match.get('away_score', '-')} goal(s)")
                
                st.markdown("---")
        
        # Show summary message
        if is_past_date and finished:
            st.success(f"✓ {len(finished)} match(es) completed on this date")
        elif not fixtures:
            st.info(f"No matches scheduled for {selected_date.strftime('%B %d, %Y')}")
    else:
        st.info(f"No fixtures found for {selected_date.strftime('%B %d, %Y')}")
        st.caption("Try selecting a different date or league. Some dates may not have scheduled matches.")

# Tab 3: Standings
with tab3:
    st.header("League Standings")
    
    @st.cache_data(ttl=3600)
    def get_league_standings(league):
        df = scraper.get_standings(league)
        if not df.empty:
            df = scraper.get_team_form(df)
        return df
    
    standings_df = get_league_standings(league_code)
    
    if not standings_df.empty:
        # Display key stats
        col1, col2, col3, col4 = st.columns(4)
        
        leader = standings_df.iloc[0]
        col1.metric("🥇 Leader", leader['Team'], f"{leader['P']} pts")
        col2.metric("Most Goals", standings_df.loc[standings_df['F'].idxmax(), 'Team'], 
                   int(standings_df['F'].max()))
        col3.metric("Best Defense", standings_df.loc[standings_df['A'].idxmin(), 'Team'], 
                   f"{int(standings_df['A'].min())} conceded")
        col4.metric("Best GD", standings_df.loc[standings_df['GD'].idxmax(), 'Team'], 
                   f"+{int(standings_df['GD'].max())}")
        
        st.markdown("---")
        
        # Standings table
        st.subheader("Table")
        
        # Style the dataframe
        display_df = standings_df[['Position', 'Team', 'GP', 'W', 'D', 'L', 'F', 'A', 'GD', 'P', 'Win%', 'PPG']].copy()
        
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            height=600
        )
        
        # Visualizations
        st.markdown("---")
        st.subheader("Analytics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Points distribution
            fig_points = px.bar(
                standings_df.head(10),
                x='Team',
                y='P',
                title='Top 10 Teams - Points',
                labels={'P': 'Points', 'Team': ''},
                color='P',
                color_continuous_scale='Blues'
            )
            fig_points.update_layout(showlegend=False, xaxis_tickangle=-45)
            st.plotly_chart(fig_points, use_container_width=True)
        
        with col2:
            # Goals For vs Against
            fig_goals = go.Figure()
            fig_goals.add_trace(go.Bar(
                x=standings_df['Team'].head(10),
                y=standings_df['F'].head(10),
                name='Goals For',
                marker_color='lightgreen'
            ))
            fig_goals.add_trace(go.Bar(
                x=standings_df['Team'].head(10),
                y=standings_df['A'].head(10),
                name='Goals Against',
                marker_color='lightcoral'
            ))
            fig_goals.update_layout(
                title='Goals For vs Against (Top 10)',
                xaxis_tickangle=-45,
                barmode='group',
                xaxis_title='',
                yaxis_title='Goals'
            )
            st.plotly_chart(fig_goals, use_container_width=True)
        
        col3, col4 = st.columns(2)
        
        with col3:
            # Win percentage
            fig_winrate = px.bar(
                standings_df.head(10),
                x='Team',
                y='Win%',
                title='Win Percentage (Top 10)',
                labels={'Win%': 'Win %', 'Team': ''},
                color='Win%',
                color_continuous_scale='Greens'
            )
            fig_winrate.update_layout(showlegend=False, xaxis_tickangle=-45)
            st.plotly_chart(fig_winrate, use_container_width=True)
        
        with col4:
            # Form score using numpy calculations
            fig_form = px.scatter(
                standings_df,
                x='P',
                y='GD',
                size='Form_Score',
                color='Form_Score',
                hover_data=['Team'],
                title='Team Performance Matrix',
                labels={'P': 'Points', 'GD': 'Goal Difference', 'Form_Score': 'Form'},
                color_continuous_scale='RdYlGn'
            )
            st.plotly_chart(fig_form, use_container_width=True)
        
        # Statistical insights using numpy
        st.markdown("---")
        st.subheader("📈 Statistical Insights")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**Average Points per Game**")
            avg_ppg = np.mean(standings_df['PPG'])
            st.metric("League Average", f"{avg_ppg:.2f}")
            
            st.markdown("**Standard Deviation**")
            std_ppg = np.std(standings_df['PPG'])
            st.metric("Points Spread", f"{std_ppg:.2f}")
        
        with col2:
            st.markdown("**Total Goals Scored**")
            total_goals = np.sum(standings_df['F'])
            st.metric("League Total", int(total_goals))
            
            st.markdown("**Average Goals per Match**")
            avg_goals = total_goals / np.sum(standings_df['GP'])
            st.metric("Per Match", f"{avg_goals:.2f}")
        
        with col3:
            st.markdown("**Competition Tightness**")
            points_range = standings_df['P'].max() - standings_df['P'].min()
            st.metric("Points Range", int(points_range))
            
            st.markdown("**Top 4 Average Points**")
            top4_avg = np.mean(standings_df.head(4)['P'])
            st.metric("Top 4 Avg", f"{top4_avg:.1f}")
    
    else:
        st.error("Unable to load standings data. Please try again later.")

# Tab 4: Top Scorers
with tab4:
    st.header("League Top Scorers")
    
    @st.cache_data(ttl=3600)
    def fetch_top_scorers(league):
        return scraper.get_top_scorers(league)
    
    scorers_df = fetch_top_scorers(league_code)
    
    if not scorers_df.empty:
        # Display key stats
        col1, col2, col3, col4 = st.columns(4)
        
        top_scorer = scorers_df.iloc[0]
        col1.metric("🥇 Top Scorer", top_scorer['Name'], f"{int(top_scorer['G'])} goals")
        col2.metric("Team", top_scorer['Team'], f"{int(top_scorer['P'])} games")
        col3.metric("Top 3 Total", "", f"{int(scorers_df.head(3)['G'].sum())} goals")
        col4.metric("Players Listed", "", len(scorers_df))
        
        st.markdown("---")
        
        # Top scorers table
        st.subheader("Scoring Table")
        
        display_scorers = scorers_df[['RK', 'Name', 'Team', 'P', 'G']].copy()
        display_scorers.columns = ['Rank', 'Player', 'Team', 'GP', 'Goals']
        
        st.dataframe(
            display_scorers,
            use_container_width=True,
            hide_index=True,
            height=500
        )
        
        # Visualizations
        st.markdown("---")
        st.subheader("Analytics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig_scorers = px.bar(
                scorers_df.head(15),
                x='Name',
                y='G',
                title='Top 15 Scorers',
                labels={'G': 'Goals', 'Name': 'Player'},
                color='G',
                color_continuous_scale='Oranges'
            )
            fig_scorers.update_layout(showlegend=False, xaxis_tickangle=-45)
            st.plotly_chart(fig_scorers, use_container_width=True)
        
        with col2:
            # Goals by team (top scorers' teams)
            team_goals = scorers_df.groupby('Team')['G'].sum().reset_index()
            team_goals = team_goals.sort_values('G', ascending=False).head(10)
            fig_teams = px.bar(
                team_goals,
                x='Team',
                y='G',
                title='Goals by Team (from top scorers)',
                labels={'G': 'Goals', 'Team': ''},
                color='G',
                color_continuous_scale='Blues'
            )
            fig_teams.update_layout(showlegend=False, xaxis_tickangle=-45)
            st.plotly_chart(fig_teams, use_container_width=True)
        
        # ESPN source link
        st.caption(f"Data source: [ESPN {selected_league} Stats](https://www.espn.co.uk/football/stats/_/league/{league_code})")
    else:
        st.error("Unable to load top scorers data. Please try again later.")

# Tab 5: Match Details
with tab5:
    st.header("Match Details")
    
    # Check if a match has been selected
    if st.session_state.get('selected_match_id'):
        game_id = st.session_state.selected_match_id
        
        # Try to find match in fixtures first
        match_info = None
        if st.session_state.get('selected_match_data'):
            match_info = st.session_state.selected_match_data
            st.success("✓ Match loaded from fixtures")
        else:
            # Try to scrape match details
            with st.spinner(f'Loading match details...'):
                try:
                    match_info = scraper.get_match_details(game_id)
                    if match_info and match_info.get('error'):
                        st.warning(f"Partial data loaded: {match_info.get('error')}")
                except Exception as e:
                    st.error(f"Error loading match: {e}")
                    match_info = None
        
        if match_info and match_info.get('home_team') and match_info.get('away_team'):
            # Match Header
            col1, col2, col3 = st.columns([2, 1, 2])
            
            with col1:
                st.markdown(f"## {match_info.get('home_team', 'Home Team')}")
                if match_info.get('home_record'):
                    st.caption(match_info['home_record'])
            
            with col2:
                if match_info.get('home_score') and match_info.get('home_score') != '-':
                    st.markdown(f"<div style='text-align: center; font-size: 3em; font-weight: bold;'>{match_info['home_score']} - {match_info['away_score']}</div>", unsafe_allow_html=True)
                    if match_info.get('status'):
                        st.markdown(f"<div style='text-align: center; color: #666;'>{match_info['status']}</div>", unsafe_allow_html=True)
                else:
                    st.markdown("<div style='text-align: center; font-size: 2em;'>VS</div>", unsafe_allow_html=True)
            
            with col3:
                st.markdown(f"## {match_info.get('away_team', 'Away Team')}")
                if match_info.get('away_record'):
                    st.caption(match_info['away_record'])
            
            # Match info
            info_col1, info_col2 = st.columns(2)
            with info_col1:
                if match_info.get('competition'):
                    st.markdown(f"**Competition:** {match_info['competition']}")
            with info_col2:
                if match_info.get('date'):
                    st.markdown(f"**Date:** {match_info['date']}")
            
            if match_info.get('venue'):
                st.markdown(f"📍 **Venue:** {match_info['venue']}")
            
            st.markdown("---")
            
            # Goal Scorers Section
            if match_info.get('home_scorers') or match_info.get('away_scorers'):
                st.subheader("⚽ Goal Scorers")
                
                scorer_col1, scorer_col2 = st.columns(2)
                
                with scorer_col1:
                    st.markdown(f"### {match_info.get('home_team')}")
                    home_scorers = match_info.get('home_scorers', [])
                    if home_scorers:
                        for scorer in home_scorers:
                            st.markdown(f"⚽ {scorer}")
                    else:
                        if match_info.get('home_score') == '0':
                            st.caption("No Goals")
                
                with scorer_col2:
                    st.markdown(f"### {match_info.get('away_team')}")
                    away_scorers = match_info.get('away_scorers', [])
                    if away_scorers:
                        for scorer in away_scorers:
                            st.markdown(f"⚽ {scorer}")
                    else:
                        if match_info.get('away_score') == '0':
                            st.caption("No Goals")
                
                st.markdown("---")
            
            # Key Players Section (only if available)
            if match_info.get('key_players'):
                st.subheader("⭐ Key Players")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown(f"### {match_info.get('home_team')}")
                    if match_info['key_players'].get('home'):
                        for player in match_info['key_players']['home']:
                            with st.expander(f"👤 {player.get('name')} - {player.get('position')}", expanded=False):
                                if player.get('matches'):
                                    st.write(f"**Matches:** {player['matches']}")
                                if player.get('stat'):
                                    st.write(f"**Stats:** {player['stat']}")
                    else:
                        st.caption("No key player data available")
                
                with col2:
                    st.markdown(f"### {match_info.get('away_team')}")
                    if match_info['key_players'].get('away'):
                        for player in match_info['key_players']['away']:
                            with st.expander(f"👤 {player.get('name')} - {player.get('position')}", expanded=False):
                                if player.get('matches'):
                                    st.write(f"**Matches:** {player['matches']}")
                                if player.get('stat'):
                                    st.write(f"**Stats:** {player['stat']}")
                    else:
                        st.caption("No key player data available")
                
                st.markdown("---")
            
            # Head-to-Head History (only if available)
            if match_info.get('head_to_head'):
                st.subheader("📊 Head-to-Head History")
                
                if match_info['head_to_head']:
                    st.markdown("**Last 5 Meetings:**")
                    for i, h2h in enumerate(match_info['head_to_head'], 1):
                        st.markdown(f"{i}. {h2h.get('text', 'N/A')}")
                        if h2h.get('url'):
                            st.caption(f"🔗 {h2h['url']}")
                else:
                    st.info("No head-to-head data available")
                
                st.markdown("---")
            
            # Team Stats Section (ESPN Style)
            st.subheader("📊 Team Stats")
            
            if match_info.get('home_score') and match_info.get('home_score') != '-':
                home_score = int(match_info['home_score'])
                away_score = int(match_info['away_score'])
                
                # Team Stats Comparison
                st.markdown("### Match Statistics")
                
                # Total Goals
                stat_col1, stat_col2, stat_col3 = st.columns([2, 3, 2])
                with stat_col1:
                    st.markdown(f"<div style='text-align: right; font-size: 1.5em; font-weight: bold;'>{home_score}</div>", unsafe_allow_html=True)
                with stat_col2:
                    st.markdown("<div style='text-align: center; color: #666;'>Total Goals</div>", unsafe_allow_html=True)
                    # Progress bar
                    total = home_score + away_score
                    if total > 0:
                        home_pct = home_score / total
                        st.progress(home_pct)
                with stat_col3:
                    st.markdown(f"<div style='text-align: left; font-size: 1.5em; font-weight: bold;'>{away_score}</div>", unsafe_allow_html=True)
                
                st.markdown("---")
                
                # Goal Difference
                stat_col1, stat_col2, stat_col3 = st.columns([2, 3, 2])
                home_gd = home_score - away_score
                away_gd = away_score - home_score
                with stat_col1:
                    st.markdown(f"<div style='text-align: right; font-size: 1.5em; font-weight: bold;'>{home_gd:+d}</div>", unsafe_allow_html=True)
                with stat_col2:
                    st.markdown("<div style='text-align: center; color: #666;'>Goal Difference</div>", unsafe_allow_html=True)
                with stat_col3:
                    st.markdown(f"<div style='text-align: left; font-size: 1.5em; font-weight: bold;'>{away_gd:+d}</div>", unsafe_allow_html=True)
                
                st.markdown("---")
                
                # Assists (based on scorers count)
                home_scorers = match_info.get('home_scorers', [])
                away_scorers = match_info.get('away_scorers', [])
                stat_col1, stat_col2, stat_col3 = st.columns([2, 3, 2])
                with stat_col1:
                    st.markdown(f"<div style='text-align: right; font-size: 1.5em; font-weight: bold;'>{len(home_scorers)}</div>", unsafe_allow_html=True)
                with stat_col2:
                    st.markdown("<div style='text-align: center; color: #666;'>Goal Events</div>", unsafe_allow_html=True)
                    if len(home_scorers) + len(away_scorers) > 0:
                        home_pct = len(home_scorers) / (len(home_scorers) + len(away_scorers))
                        st.progress(home_pct)
                with stat_col3:
                    st.markdown(f"<div style='text-align: left; font-size: 1.5em; font-weight: bold;'>{len(away_scorers)}</div>", unsafe_allow_html=True)
                
                st.markdown("---")
                
                # Goals Against
                stat_col1, stat_col2, stat_col3 = st.columns([2, 3, 2])
                with stat_col1:
                    st.markdown(f"<div style='text-align: right; font-size: 1.5em; font-weight: bold;'>{away_score}</div>", unsafe_allow_html=True)
                with stat_col2:
                    st.markdown("<div style='text-align: center; color: #666;'>Goals Against</div>", unsafe_allow_html=True)
                    if total > 0:
                        away_pct = away_score / total
                        st.progress(away_pct)
                with stat_col3:
                    st.markdown(f"<div style='text-align: left; font-size: 1.5em; font-weight: bold;'>{home_score}</div>", unsafe_allow_html=True)
            
            st.markdown("---")
            
            # Match Analytics
            st.subheader("📈 Match Analytics")
            
            # Calculate match statistics using numpy
            if match_info.get('home_score') and match_info.get('home_score') != '-':
                home_score = int(match_info['home_score'])
                away_score = int(match_info['away_score'])
                total_goals = home_score + away_score
                
                # Basic stats
                stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
                
                with stat_col1:
                    st.metric("Total Goals", total_goals)
                
                with stat_col2:
                    goal_diff = abs(home_score - away_score)
                    st.metric("Goal Difference", goal_diff)
                
                with stat_col3:
                    home_pct = (home_score / total_goals * 100) if total_goals > 0 else 0
                    st.metric("Home Goal %", f"{home_pct:.1f}%")
                
                with stat_col4:
                    away_pct = (away_score / total_goals * 100) if total_goals > 0 else 0
                    st.metric("Away Goal %", f"{away_pct:.1f}%")
                
                # Goals visualization
                col1, col2 = st.columns(2)
                
                with col1:
                    # Score comparison bar chart
                    fig_scores = go.Figure()
                    fig_scores.add_trace(go.Bar(
                        x=[match_info['home_team'], match_info['away_team']],
                        y=[home_score, away_score],
                        marker_color=['#4CAF50', '#FF5252'],
                        text=[home_score, away_score],
                        textposition='auto',
                    ))
                    fig_scores.update_layout(
                        title='Goals Scored',
                        yaxis_title='Goals',
                        showlegend=False,
                        height=300
                    )
                    st.plotly_chart(fig_scores, use_container_width=True)
                
                with col2:
                    # Goal distribution pie chart
                    if total_goals > 0:
                        fig_pie = go.Figure(data=[go.Pie(
                            labels=[match_info['home_team'], match_info['away_team']],
                            values=[home_score, away_score],
                            marker_colors=['#4CAF50', '#FF5252'],
                            hole=0.3
                        )])
                        fig_pie.update_layout(
                            title='Goal Distribution',
                            height=300
                        )
                        st.plotly_chart(fig_pie, use_container_width=True)
                
                # Top Scorers Section (ESPN Style)
                if match_info.get('home_scorers') or match_info.get('away_scorers'):
                    st.markdown("---")
                    st.subheader("⚽ Top Scorers")
                    
                    scorer_col1, scorer_col2 = st.columns(2)
                    
                    with scorer_col1:
                        st.markdown(f"<div style='text-align: center; font-weight: bold; font-size: 1.2em;'>{match_info['home_team']}</div>", unsafe_allow_html=True)
                        home_scorers = match_info.get('home_scorers', [])
                        if home_scorers:
                            # Group by player and count goals
                            player_goals = {}
                            for scorer in home_scorers:
                                parts = scorer.split(' - ')
                                player_name = parts[0].strip()
                                goal_time = parts[1] if len(parts) > 1 else ''
                                
                                if player_name not in player_goals:
                                    player_goals[player_name] = []
                                player_goals[player_name].append(goal_time)
                            
                            # Display each player
                            for player, times in player_goals.items():
                                with st.container():
                                    st.markdown(f"**{player}**")
                                    st.caption(f"Goals: {len(times)}")
                                    st.caption(f"Times: {', '.join(times)}")
                                    st.markdown("")
                        else:
                            st.info("No goals scored")
                    
                    with scorer_col2:
                        st.markdown(f"<div style='text-align: center; font-weight: bold; font-size: 1.2em;'>{match_info['away_team']}</div>", unsafe_allow_html=True)
                        away_scorers = match_info.get('away_scorers', [])
                        if away_scorers:
                            # Group by player and count goals
                            player_goals = {}
                            for scorer in away_scorers:
                                parts = scorer.split(' - ')
                                player_name = parts[0].strip()
                                goal_time = parts[1] if len(parts) > 1 else ''
                                
                                if player_name not in player_goals:
                                    player_goals[player_name] = []
                                player_goals[player_name].append(goal_time)
                            
                            # Display each player
                            for player, times in player_goals.items():
                                with st.container():
                                    st.markdown(f"**{player}**")
                                    st.caption(f"Goals: {len(times)}")
                                    st.caption(f"Times: {', '.join(times)}")
                                    st.markdown("")
                        else:
                            st.info("No goals scored")
                    
                    st.markdown("---")
                    st.subheader("🎯 Scoring Analysis")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown(f"**{match_info['home_team']} Scorers**")
                        home_scorers = match_info.get('home_scorers', [])
                        if home_scorers:
                            # Count goals per player
                            scorer_names = []
                            scorer_goals = []
                            for scorer in home_scorers:
                                name = scorer.split(' - ')[0] if ' - ' in scorer else scorer
                                if name in scorer_names:
                                    idx = scorer_names.index(name)
                                    scorer_goals[idx] += 1
                                else:
                                    scorer_names.append(name)
                                    scorer_goals.append(1)
                            
                            st.metric(f"Total Scorers", len(scorer_names))
                            st.metric(f"Total Goals", len(home_scorers))
                            
                            # Show top scorer
                            if scorer_names:
                                max_goals = max(scorer_goals)
                                top_scorer_idx = scorer_goals.index(max_goals)
                                st.success(f"🔥 Top Scorer: {scorer_names[top_scorer_idx]} ({max_goals} goal{'s' if max_goals > 1 else ''})")
                        else:
                            st.info("No goals scored")
                    
                    with col2:
                        st.markdown(f"**{match_info['away_team']} Scorers**")
                        away_scorers = match_info.get('away_scorers', [])
                        if away_scorers:
                            # Count goals per player
                            scorer_names = []
                            scorer_goals = []
                            for scorer in away_scorers:
                                name = scorer.split(' - ')[0] if ' - ' in scorer else scorer
                                if name in scorer_names:
                                    idx = scorer_names.index(name)
                                    scorer_goals[idx] += 1
                                else:
                                    scorer_names.append(name)
                                    scorer_goals.append(1)
                            
                            st.metric(f"Total Scorers", len(scorer_names))
                            st.metric(f"Total Goals", len(away_scorers))
                            
                            # Show top scorer
                            if scorer_names:
                                max_goals = max(scorer_goals)
                                top_scorer_idx = scorer_goals.index(max_goals)
                                st.success(f"🔥 Top Scorer: {scorer_names[top_scorer_idx]} ({max_goals} goal{'s' if max_goals > 1 else ''})")
                        else:
                            st.info("No goals scored")
                
                # Match insights using numpy
                st.markdown("---")
                st.subheader("💡 Match Insights")
                
                insights = []
                
                if total_goals == 0:
                    insights.append("⚪ **Goalless Draw** - Both teams failed to score")
                elif total_goals >= 5:
                    insights.append("🔥 **High-Scoring Thriller** - Exciting match with lots of goals!")
                elif total_goals == 1:
                    insights.append("🎯 **Tight Contest** - Decided by a single goal")
                
                if home_score > 0 and away_score > 0:
                    insights.append("⚽ **Both Teams Scored** - Goals at both ends")
                
                if home_score == away_score:
                    insights.append("🤝 **Draw** - Points shared between both teams")
                elif home_score > away_score:
                    margin = home_score - away_score
                    if margin >= 3:
                        insights.append(f"💪 **Dominant Home Win** - {match_info['home_team']} won by {margin} goals")
                    else:
                        insights.append(f"🏠 **Home Victory** - {match_info['home_team']} takes all 3 points")
                else:
                    margin = away_score - home_score
                    if margin >= 3:
                        insights.append(f"💪 **Dominant Away Win** - {match_info['away_team']} won by {margin} goals")
                    else:
                        insights.append(f"✈️ **Away Victory** - {match_info['away_team']} takes all 3 points")
                
                for insight in insights:
                    st.markdown(insight)
            
            else:
                st.info("📊 Match statistics will be available after the match is completed")
            
            # Match URL
            st.markdown("---")
            if match_info.get('game_id'):
                match_url = f"https://www.espn.co.uk/football/match/_/gameId/{match_info['game_id']}"
                st.markdown(f"🔗 **View full match details on ESPN:** [{match_url}]({match_url})")
            
            # Clear selection button
            st.markdown("---")
            if st.button("← Back to Fixtures", type="primary"):
                st.session_state.selected_match_id = None
                st.session_state.selected_match_data = None
                st.rerun()
        
        else:
            st.error("Unable to load match details.")
            if match_info and match_info.get('error'):
                st.error(f"Error details: {match_info['error']}")
            
            st.info("This could be because:")
            st.markdown("- The match URL is incorrect")
            st.markdown("- ESPN's page structure has changed")
            st.markdown("- Network connection issue")
            
            if st.button("← Back to Fixtures"):
                st.session_state.selected_match_id = None
                st.rerun()
    
    else:
        st.info("👈 Select a match from the **Fixtures** tab to view detailed information")
        
        st.markdown("---")
        
        # Direct match URL input
        st.markdown("### Or enter a match URL directly:")
        
        match_url = st.text_input(
            "ESPN Match URL",
            placeholder="https://www.espn.co.uk/football/match/_/gameId/744965/...",
            help="Paste an ESPN match URL to view its details"
        )
        
        if match_url and '/gameId/' in match_url:
            # Extract game ID from URL
            import re
            match_id = re.search(r'/gameId/(\d+)', match_url)
            if match_id:
                if st.button("Load Match Details", type="primary"):
                    st.session_state.selected_match_id = match_id.group(1)
                    st.rerun()
        
        st.markdown("---")
        
        # Show how to use
        st.markdown("### How to use:")
        st.markdown("**Method 1: From Fixtures**")
        st.markdown("1. Go to the **📅 Fixtures** tab")
        st.markdown("2. Select a date with matches")
        st.markdown("3. Click on **📋 View Match Details** button for any match")
        
        st.markdown("**Method 2: Direct URL**")
        st.markdown("1. Copy an ESPN match URL")
        st.markdown("2. Paste it in the input box above")
        st.markdown("3. Click **Load Match Details**")
        
        st.markdown("### What you'll see:")
        st.markdown("- ⚽ Match scores and team records")
        st.markdown("- ⭐ Key players and their statistics")
        st.markdown("- 📊 Head-to-head history")
        st.markdown("- 📈 Team form and performance")

# Footer
st.markdown("---")
st.caption("Data source: ESPN | Updates every 30 seconds for live matches")

# Auto-refresh logic
if auto_refresh:
    import time
    time.sleep(30)
    st.rerun()
