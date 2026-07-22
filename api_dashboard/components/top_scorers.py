"""
Top Scorers component for displaying leading goal scorers
"""
import streamlit as st
import pandas as pd
from typing import List, Dict, Any


def render_top_scorers(scorers_df: pd.DataFrame, league_name: str):
    """
    Render top scorers table with interactive features
    
    Args:
        scorers_df: DataFrame with top scorers data
        league_name: Name of the league
    """
    st.subheader(f"⚽ Top Scorers - {league_name}")
    
    if scorers_df.empty:
        st.warning("No top scorers data available for the selected league.")
        return
    
    # Add filter controls
    col1, col2 = st.columns([2, 1])
    with col1:
        max_scorers = st.slider("Number of players to display", 5, 50, 20, 5)
    with col2:
        sort_by = st.selectbox("Sort by", ["Goals", "Assists", "Appearances"])
    
    # Sort and limit
    display_df = scorers_df.sort_values(by=sort_by, ascending=False).head(max_scorers)
    
    # Display as interactive table
    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        height=500,
        column_config={
            "Player": st.column_config.TextColumn("Player", width="medium"),
            "Team": st.column_config.TextColumn("Team", width="medium"),
            "Goals": st.column_config.NumberColumn("Goals", format="%d ⚽"),
            "Assists": st.column_config.NumberColumn("Assists", format="%d 🎯"),
            "Appearances": st.column_config.NumberColumn("Apps", format="%d"),
            "Position": st.column_config.TextColumn("Position", width="small"),
        }
    )


def render_top_scorers_chart(scorers_df: pd.DataFrame):
    """
    Render interactive bar chart of top scorers using Plotly
    
    Args:
        scorers_df: DataFrame with top scorers data
    """
    if scorers_df.empty:
        st.info("No data available for chart.")
        return
    
    st.markdown("### 📊 Top Scorers Visualization")
    
    # Chart type selector
    chart_type = st.radio(
        "Chart Type",
        ["Bar Chart", "Goals vs Assists"],
        horizontal=True,
        label_visibility="collapsed"
    )
    
    if chart_type == "Bar Chart":
        # Get top 15 for better visibility
        top_n = min(15, len(scorers_df))
        top_scorers = scorers_df.head(top_n).copy()
        
        # Create horizontal bar chart data
        chart_data = pd.DataFrame({
            'Goals': top_scorers['Goals'].values,
            'Assists': top_scorers['Assists'].values,
        }, index=top_scorers['Player'].values)
        
        # Display interactive bar chart
        st.bar_chart(chart_data, use_container_width=True, height=500)
        
    else:  # Goals vs Assists scatter
        # Prepare data for scatter chart
        if len(scorers_df) > 0 and 'Assists' in scorers_df.columns:
            import plotly.express as px
            
            # Get top 20 for scatter
            top_20 = scorers_df.head(20).copy()
            
            # Create scatter plot
            fig = px.scatter(
                top_20,
                x='Assists',
                y='Goals',
                text='Player',
                size='Goals',
                color='Goals',
                hover_data=['Team', 'Appearances'],
                title='Goals vs Assists Analysis',
                color_continuous_scale='Blues',
                height=500
            )
            
            fig.update_traces(textposition='top center', textfont_size=9)
            fig.update_layout(
                xaxis_title='Assists',
                yaxis_title='Goals',
                showlegend=False,
                hovermode='closest'
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Insufficient data for scatter plot.")


def render_top_scorers_comparison(scorers_data: Dict[str, pd.DataFrame]):
    """
    Render comparison of top scorers across multiple leagues
    
    Args:
        scorers_data: Dictionary mapping league name to scorers DataFrame
    """
    st.subheader("🔀 Top Scorers Comparison")
    
    if not scorers_data:
        st.info("Select multiple leagues to compare top scorers.")
        return
    
    # Combine data from multiple leagues
    combined_data = []
    for league_name, df in scorers_data.items():
        if not df.empty:
            top_5 = df.head(5).copy()
            top_5['League'] = league_name
            combined_data.append(top_5)
    
    if combined_data:
        import plotly.express as px
        combined_df = pd.concat(combined_data, ignore_index=True)
        
        fig = px.bar(
            combined_df,
            x='Player',
            y='Goals',
            color='League',
            barmode='group',
            title='Top Scorers by League',
            height=500
        )
        
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
