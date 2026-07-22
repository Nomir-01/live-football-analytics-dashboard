"""
KPI Cards component for displaying key metrics
"""
import streamlit as st
from typing import Dict, Any


def render_kpi_cards(kpis: Dict[str, Any]):
    """
    Render KPI cards at the top of the dashboard
    
    Args:
        kpis: Dictionary containing KPI values
    """
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="🔴 Live Matches",
            value=kpis.get("total_live_matches", 0),
            help="Currently ongoing matches"
        )
    
    with col2:
        st.metric(
            label="⚽ Goals Today",
            value=kpis.get("total_goals_today", 0),
            help="Total goals scored in live matches"
        )
    
    with col3:
        st.metric(
            label="📅 Matches Today",
            value=kpis.get("total_matches_today", 0),
            help="Total matches scheduled today"
        )
    
    with col4:
        top_scorer = kpis.get("top_scorer_name", "N/A")
        top_goals = kpis.get("top_scorer_goals", 0)
        
        if top_goals > 0:
            st.metric(
                label="🏆 Top Scorer Today",
                value=f"{top_scorer}",
                delta=f"{top_goals} goals",
                help="Highest scorer in live matches"
            )
        else:
            st.metric(
                label="🏆 Top Scorer Today",
                value="N/A",
                help="No goals scored yet"
            )
