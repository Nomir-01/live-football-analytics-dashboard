"""
League Standings component for displaying league tables
"""
import streamlit as st
import pandas as pd
from typing import Optional


def render_standings(standings_df: pd.DataFrame):
    """
    Render league standings table
    
    Args:
        standings_df: DataFrame with standings data
    """
    st.subheader("📊 League Standings")
    
    if standings_df.empty:
        st.warning("No standings data available for the selected league.")
        return
    
    # Format the DataFrame for better display
    display_df = standings_df.copy()
    
    # Style function for highlighting positions
    def highlight_positions(row):
        """Highlight top positions (Champions League, Europa, Relegation)"""
        rank = row['Rank']
        if rank <= 4:
            return ['background-color: #E8F5E9'] * len(row)  # Light green for CL
        elif rank <= 6:
            return ['background-color: #FFF9C4'] * len(row)  # Light yellow for Europa
        elif rank >= len(standings_df) - 2:
            return ['background-color: #FFEBEE'] * len(row)  # Light red for relegation
        return [''] * len(row)
    
    # Apply styling and display
    styled_df = display_df.style.apply(highlight_positions, axis=1)
    
    # Display the table
    st.dataframe(
        styled_df,
        use_container_width=True,
        hide_index=True,
        height=600
    )
    
    # Legend
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("🟢 Champions League")
    with col2:
        st.markdown("🟡 Europa League")
    with col3:
        st.markdown("🔴 Relegation Zone")


def render_form_guide(form: str) -> str:
    """
    Render form guide with colored indicators
    
    Args:
        form: Form string (e.g., "WWDLW")
        
    Returns:
        HTML string with colored form indicators
    """
    if not form:
        return ""
    
    form_html = ""
    for result in form:
        if result == "W":
            form_html += '<span style="color: green; font-weight: bold;">●</span> '
        elif result == "D":
            form_html += '<span style="color: orange; font-weight: bold;">●</span> '
        elif result == "L":
            form_html += '<span style="color: red; font-weight: bold;">●</span> '
    
    return form_html
