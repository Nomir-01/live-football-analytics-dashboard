import requests
from bs4 import BeautifulSoup
from datetime import datetime
import pandas as pd
import numpy as np
import re


class ESPNScraper:
    """Scraper for ESPN football data"""
    
    BASE_URL = "https://www.espn.co.uk/football"
    
    LEAGUES = {
        "La Liga": "esp.1",
        "Premier League": "eng.1",
        "Serie A": "ita.1",
        "Bundesliga": "ger.1",
        "Ligue 1": "fra.1",
    }
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
    
    def get_fixtures(self, league_code, date=None):
        """
        Scrape fixtures for a specific league and date
        
        Args:
            league_code: League code (e.g., 'esp.1' for La Liga)
            date: Date in format YYYYMMDD (default: today)
        
        Returns:
            List of match dictionaries
        """
        if date is None:
            date = datetime.now().strftime("%Y%m%d")
        
        url = f"{self.BASE_URL}/scoreboard/_/date/{date}/league/{league_code}"

        
        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            # Parse date to check if it's in the past
            try:
                match_date = datetime.strptime(date, "%Y%m%d")
                is_past_date = match_date.date() < datetime.now().date()
            except:
                is_past_date = False
            
            soup = BeautifulSoup(response.content, 'html.parser')

            
            # Extract match data from the page
            matches = self._extract_matches_from_page(soup, is_past_date)
            
            return matches
        
        except Exception as e:
            print(f"Error fetching fixtures: {e}")
            return []
    
    def _extract_matches_from_page(self, soup, is_past_date=False):
        """Extract all matches from the page using multiple strategies"""
        matches = []
        
        # Strategy 1: Find all team links and build matches from them
        team_links = soup.find_all('a', href=lambda x: x and '/football/club/_/id/' in x)
        
        teams_data = []
        for link in team_links:
            team_name = link.get_text(strip=True)
            if team_name and len(team_name) > 1:
                teams_data.append({
                    'name': team_name,
                    'link': link
                })
        
        # Strategy 2: Find match containers by looking for game IDs
        game_ids = set()
        all_links = soup.find_all('a', href=True)
        for link in all_links:
            href = link.get('href', '')
            if any(x in href for x in ['/football/match/_/gameId/', '/football/matchstats/_/gameId/', '/football/report/_/gameId/']):
                match = re.search(r'/gameId/(\d+)', href)
                if match:
                    game_ids.add(match.group(1))
        
        # For each game ID, extract complete match information
        for game_id in game_ids:
            try:
                match_data = self._extract_match_by_game_id(soup, game_id, is_past_date)
                if match_data:
                    matches.append(match_data)
            except Exception as e:
                continue
        
        # If no matches found, try alternative method
        if not matches:
            matches = self._extract_matches_alternative(soup, is_past_date)
        
        return matches
    
    def _extract_match_by_game_id(self, soup, game_id, is_past_date):
        """Extract a single match by its game ID"""
        # Find any link with this game ID
        game_link = soup.find('a', href=lambda x: x and f'/gameId/{game_id}' in x)
        if not game_link:
            return None
        
        # Find the parent container that holds all match info
        # Must contain: game link + at least 2 team (club) links
        container = game_link.find_parent('section')
        if not container:
            container = game_link.find_parent('article')
        if not container:
            # Fallback: find smallest parent with game link AND exactly 2 club links (single match)
            for parent in game_link.parents:
                if parent is soup or parent.name in ('html', 'body'):
                    continue
                club_links = parent.find_all('a', href=lambda x: x and '/football/club/_/id/' in x)
                unique_teams = set(link.get_text(strip=True) for link in club_links if link.get_text(strip=True) and len(link.get_text(strip=True)) > 2)
                if len(unique_teams) == 2:
                    container = parent
                    break
            if not container:
                # Last resort: any parent with 2+ teams
                for parent in game_link.parents:
                    if parent is soup or parent.name in ('html', 'body'):
                        continue
                    club_links = parent.find_all('a', href=lambda x: x and '/football/club/_/id/' in x)
                    unique_teams = set(link.get_text(strip=True) for link in club_links if link.get_text(strip=True) and len(link.get_text(strip=True)) > 2)
                    if len(unique_teams) >= 2:
                        container = parent
                        break
        
        if not container:
            return None
        
        # Extract team names
        team_links = container.find_all('a', href=lambda x: x and '/football/club/_/id/' in x)
        teams = []
        seen_teams = set()
        for link in team_links:
            team_name = link.get_text(strip=True)
            if team_name and team_name not in seen_teams and len(team_name) > 1:
                teams.append(team_name)
                seen_teams.add(team_name)
                if len(teams) == 2:
                    break
        
        if len(teams) < 2:
            return None
        
        home_team = teams[0]
        away_team = teams[1]
        
        # Extract scores - look for standalone numbers
        text_content = container.get_text('\n', strip=True)
        lines = [line.strip() for line in text_content.split('\n') if line.strip()]
        
        scores = []
        for line in lines:
            # Skip team records like (7-4-12)
            if line.startswith('(') and line.endswith(')'):
                continue
            # Look for standalone numbers (scores)
            if line.isdigit() and len(line) <= 2:
                scores.append(line)
            # Also check for score with special character (like 4◀)
            elif re.match(r'^\d+\s*[◀◁]?\s*$', line):
                score_num = re.findall(r'\d+', line)
                if score_num:
                    scores.append(score_num[0])
        
        # First two scores are usually home and away
        home_score = scores[0] if len(scores) > 0 else '-'
        away_score = scores[1] if len(scores) > 1 else '-'
        
        # Extract venue
        venue = 'N/A'
        for line in lines:
            # Look for location patterns
            if any(keyword in line for keyword in ['Stadium', 'Estadio', 'Arena', 'San ', 'Mestalla', ', Spain', ', England']):
                # Check if it's not a team name
                if line not in teams:
                    venue = line
                    break
        
        # Determine status
        status = 'FT' if is_past_date and home_score != '-' else 'Scheduled'
        
        # Check for FT explicitly
        if 'FT' in text_content or 'Full Time' in text_content:
            status = 'FT'
        
        # Determine if live
        is_live = False
        if not is_past_date and home_score != '-' and status != 'FT':
            is_live = True
        
        # Extract goal scorers - try v2 first (simpler), fallback to v1
        home_scorers, away_scorers = self._extract_goal_scorers_v2(container, home_team, away_team)
        
        if not home_scorers and not away_scorers:
            home_scorers, away_scorers = self._extract_goal_scorers(container, home_team, away_team)
        
        return {
            'home_team': home_team,
            'away_team': away_team,
            'home_score': home_score,
            'away_score': away_score,
            'status': status,
            'venue': venue,
            'is_live': is_live,
            'is_past': is_past_date,
            'game_id': game_id,
            'home_scorers': home_scorers,
            'away_scorers': away_scorers
        }
    
    def _extract_matches_alternative(self, soup, is_past_date):
        """Alternative extraction method when primary strategy fails"""
        matches = []
        # Find match containers via report links (each match has a report link with gameId)
        report_links = soup.find_all('a', href=lambda x: x and '/football/report/_/gameId/' in (x or ''))
        for link in report_links:
            m = re.search(r'/gameId/(\d+)', link.get('href', ''))
            if m:
                match_data = self._extract_match_by_game_id(soup, m.group(1), is_past_date)
                if match_data and not any(x['game_id'] == match_data['game_id'] for x in matches):
                    matches.append(match_data)
        return matches
    
    def _extract_goal_scorers_v2(self, container, home_team, away_team):
        """Extract goal scorers - simplified robust version using exact ESPN structure"""
        home_scorers = []
        away_scorers = []
        
        try:
            # ESPN uses specific class for goal scorer lists
            # Find all goal lists: <ul class="SoccerPerformers__Competitor__Info__GoalsList">
            goal_lists = container.find_all('ul', class_=lambda x: x and 'GoalsList' in x)
            
            if not goal_lists:
                # Fallback: find any ul with goal-related list items
                all_uls = container.find_all('ul')
                goal_lists = []
                for ul in all_uls:
                    # Check if ul contains player links
                    if ul.find('a', href=lambda x: x and '/football/player/' in x):
                        goal_lists.append(ul)
            
            # We should have 2 lists - one for home, one for away
            # Determine which is which by position in HTML
            container_html = str(container)
            
            for goal_list in goal_lists:
                # Find all list items in this goal list
                list_items = goal_list.find_all('li')
                
                # Determine if this is home or away team by checking position
                list_html = str(goal_list)
                list_pos = container_html.find(list_html)
                
                # Find last occurrence of team names before this list
                home_pos = container_html.rfind(home_team, 0, list_pos)
                away_pos = container_html.rfind(away_team, 0, list_pos)
                
                is_home_team = home_pos > away_pos
                
                for li in list_items:
                    # Find player link
                    player_link = li.find('a', href=lambda x: x and '/football/player/' in x)
                    
                    if player_link:
                        player_name = player_link.get_text(strip=True)
                        
                        # Find goal time - look for span with time class or just extract from text
                        time_span = li.find('span', class_=lambda x: x and 'Time' in x if x else False)
                        
                        if time_span:
                            time_text = time_span.get_text(strip=True)
                            # Remove the dash and clean up
                            time_text = time_text.replace('-', '').strip()
                        else:
                            # Extract from full text
                            li_text = li.get_text(strip=True)
                            time_match = re.search(r'-\s*(\d+\'(?:\+\d+\')?)', li_text)
                            time_text = time_match.group(1) if time_match else ''
                        
                        if time_text:
                            # Check for penalty or own goal
                            li_text = li.get_text()
                            extra = ''
                            if 'Pen' in li_text:
                                extra = ' (Pen)'
                            elif 'OG' in li_text:
                                extra = ' (OG)'
                            
                            scorer_entry = f"{player_name} - {time_text}{extra}"
                            
                            if is_home_team:
                                if scorer_entry not in home_scorers:
                                    home_scorers.append(scorer_entry)
                            else:
                                if scorer_entry not in away_scorers:
                                    away_scorers.append(scorer_entry)
        
        except Exception as e:
            print(f"Error in _extract_goal_scorers_v2: {e}")
            import traceback
            traceback.print_exc()
        
        return home_scorers, away_scorers
    
    def _extract_goal_scorers(self, container, home_team, away_team):
        """Extract goal scorers for both teams"""
        home_scorers = []
        away_scorers = []
        
        try:
            # Strategy: Find all list items or bullet points with player links
            # ESPN uses bullet lists for goal scorers
            
            # Get all text content to find team sections
            text_content = container.get_text('\n', strip=True)
            
            # Find all list items (li tags) or any container with player links
            all_elements = container.find_all(['li', 'div', 'span', 'p'])
            
            current_section = None
            
            for elem in all_elements:
                elem_text = elem.get_text(strip=True)
                
                # Check if this element indicates a team section
                if elem_text == home_team:
                    current_section = 'home'
                    continue
                elif elem_text == away_team:
                    current_section = 'away'
                    continue
                elif elem_text == 'No Goals':
                    continue
                
                # Check if element contains a player link and goal time
                player_link = elem.find('a', href=lambda x: x and '/football/player/_/id/' in x)
                
                if player_link and current_section:
                    player_name = player_link.get_text(strip=True)
                    
                    # Get all text from this element
                    full_text = elem.get_text(strip=True)
                    
                    # Look for time pattern after player name
                    # Pattern: Player Name-53', Player Name-90'+2'
                    time_pattern = re.search(r'-\s*(\d+(?:\'|\')(?:\+\d+(?:\'|\'))?)', full_text)
                    
                    if time_pattern:
                        time_str = time_pattern.group(1).replace("'", "'")
                        
                        # Check for penalty or other info
                        extra_info = ''
                        if 'Pen' in full_text:
                            extra_info = ' (Pen)'
                        elif 'OG' in full_text or 'Own Goal' in full_text:
                            extra_info = ' (OG)'
                        
                        scorer_entry = f"{player_name} - {time_str}{extra_info}"
                        
                        if current_section == 'home':
                            if scorer_entry not in home_scorers:
                                home_scorers.append(scorer_entry)
                        elif current_section == 'away':
                            if scorer_entry not in away_scorers:
                                away_scorers.append(scorer_entry)
            
            # Alternative: Use a more direct approach by finding consecutive elements
            # Find all player links in the container
            all_links = container.find_all('a', href=lambda x: x and '/football/player/_/id/' in x)
            
            for link in all_links:
                player_name = link.get_text(strip=True)
                
                # Get parent element's full text
                parent = link.parent
                if parent:
                    parent_text = parent.get_text(strip=True)
                    
                    # Check if it contains a goal time
                    time_match = re.search(r'-\s*(\d+(?:\'|\')(?:\+\d+(?:\'|\'))?)', parent_text)
                    
                    if time_match:
                        time_str = time_match.group(1).replace("'", "'")
                        
                        extra_info = ''
                        if 'Pen' in parent_text:
                            extra_info = ' (Pen)'
                        
                        scorer_entry = f"{player_name} - {time_str}{extra_info}"
                        
                        # Determine team by checking which appears first in text before this link
                        container_text = container.get_text()
                        link_position = container_text.find(player_name)
                        
                        home_last_pos = container_text.rfind(home_team, 0, link_position)
                        away_last_pos = container_text.rfind(away_team, 0, link_position)
                        
                        if home_last_pos > away_last_pos and scorer_entry not in home_scorers:
                            home_scorers.append(scorer_entry)
                        elif away_last_pos > home_last_pos and scorer_entry not in away_scorers:
                            away_scorers.append(scorer_entry)
        
        except Exception as e:
            print(f"Error extracting scorers: {e}")
            import traceback
            traceback.print_exc()
        
        return home_scorers, away_scorers
    
    def get_standings(self, league_code):
        """
        Scrape league standings
        
        Args:
            league_code: League code (e.g., 'esp.1' for La Liga)
        
        Returns:
            DataFrame with standings data
        """
        url = f"{self.BASE_URL}/table/_/league/{league_code}"
        
        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            standings_data = []
            
            # ESPN uses separate tables: one for teams, one for stats
            # Find all table rows
            tbody = soup.find('tbody', class_='Table__TBODY')
            if not tbody:
                return pd.DataFrame()
            
            all_rows = tbody.find_all('tr')
            
            # Separate team rows and stat rows
            # Team rows have team links, stat rows have numeric data
            for row in all_rows:
                try:
                    # Check if this row has a team link
                    team_link = row.find('a', href=lambda x: x and '/football/club/_/id/' in x)
                    
                    if team_link:
                        # This is a team info row
                        # Extract position and team name
                        row_text = row.get_text(strip=True)
                        
                        # Position is usually first digit(s)
                        position_match = re.match(r'^(\d+)', row_text)
                        if not position_match:
                            continue
                        
                        position = int(position_match.group(1))
                        
                        # Get team name from the link
                        team_name = team_link.get('title') or team_link.get_text(strip=True)
                        # If empty, look for full team name
                        if not team_name or len(team_name) <= 3:
                            # Find the longest text in the row (usually the full team name)
                            texts = [t.strip() for t in row.stripped_strings if len(t.strip()) > 3]
                            if texts:
                                team_name = max(texts, key=len)
                        
                        # Now find the corresponding stats row
                        # Stats are usually in the next sibling or same index in stats table
                        next_row = row.find_next_sibling('tr')
                        if next_row:
                            # Check if this row has stats
                            stats_cells = next_row.find_all('td')
                            if not stats_cells:
                                # Try to find stats in current row
                                stats_cells = row.find_all('td')
                            
                            if len(stats_cells) >= 8:
                                stats = [cell.get_text(strip=True) for cell in stats_cells]
                                
                                # Extract numeric values
                                try:
                                    standings_data.append({
                                        'Position': position,
                                        'Team': team_name,
                                        'GP': int(stats[0]) if stats[0].isdigit() else 0,
                                        'W': int(stats[1]) if stats[1].isdigit() else 0,
                                        'D': int(stats[2]) if stats[2].isdigit() else 0,
                                        'L': int(stats[3]) if stats[3].isdigit() else 0,
                                        'F': int(stats[4]) if stats[4].isdigit() else 0,
                                        'A': int(stats[5]) if stats[5].isdigit() else 0,
                                        'GD': int(stats[6].replace('+', '')) if stats[6].replace('+', '').replace('-', '').isdigit() else 0,
                                        'P': int(stats[7]) if stats[7].isdigit() else 0
                                    })
                                except (ValueError, IndexError) as e:
                                    continue
                
                except Exception as e:
                    continue
            
            # Alternative method: Parse the WebFetch-style output
            if not standings_data:
                # Find team links
                team_links = soup.find_all('a', href=lambda x: x and '/football/club/_/id/' in x)
                
                # Get unique teams (full names only)
                teams = []
                seen = set()
                for link in team_links:
                    title = link.get('title', link.get_text(strip=True))
                    if title and len(title) > 4 and title not in seen:
                        seen.add(title)
                        teams.append(title)
                
                # Find stats table
                stat_rows = soup.find_all('tr', class_=lambda x: x and 'Table__TR' in x)
                stat_data = []
                for row in stat_rows:
                    cells = row.find_all('td', class_='Table__TD')
                    if len(cells) >= 8:
                        try:
                            row_stats = [cell.get_text(strip=True) for cell in cells]
                            if row_stats[0].isdigit():  # Check if first cell is GP
                                stat_data.append(row_stats)
                        except:
                            continue
                
                # Match teams with stats
                for i, (team, stats) in enumerate(zip(teams[:20], stat_data[:20])):
                    try:
                        standings_data.append({
                            'Position': i + 1,
                            'Team': team,
                            'GP': int(stats[0]),
                            'W': int(stats[1]),
                            'D': int(stats[2]),
                            'L': int(stats[3]),
                            'F': int(stats[4]),
                            'A': int(stats[5]),
                            'GD': int(stats[6].replace('+', '')),
                            'P': int(stats[7])
                        })
                    except (ValueError, IndexError):
                        continue
            
            df = pd.DataFrame(standings_data)
            
            # Calculate additional stats using numpy
            if not df.empty:
                df['Win%'] = np.round((df['W'] / df['GP']) * 100, 1)
                df['PPG'] = np.round(df['P'] / df['GP'], 2)
            
            return df
        
        except Exception as e:
            print(f"Error fetching standings: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()
    
    def get_match_stats(self, game_id):
        """
        Scrape match statistics from ESPN
        
        Args:
            game_id: ESPN game ID
        
        Returns:
            Dictionary with match stats
        """
        url = f"{self.BASE_URL}/football/matchstats/_/gameId/{game_id}"
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            stats = {
                'team_stats': {},
                'top_scorers': {'home': [], 'away': []},
                'top_assisters': {'home': [], 'away': []}
            }
            
            # Parse team stats (Total Goals, Goal Difference, Assists, etc.)
            stat_rows = soup.find_all('div', class_=lambda x: x and 'Stat' in x if x else False)
            
            return stats
        
        except Exception as e:
            print(f"Error fetching match stats: {e}")
            return None
    
    def get_match_details(self, game_id):
        """
        Scrape detailed match information
        
        Args:
            game_id: ESPN game ID
        
        Returns:
            Dictionary with match details
        """
        url = f"{self.BASE_URL}/match/_/gameId/{game_id}"
        
        print(f"Fetching match details from: {url}")
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            print(f"Response status: {response.status_code}")
            soup = BeautifulSoup(response.content, 'html.parser')
            
            match_details = {
                'game_id': game_id,
                'home_team': '',
                'away_team': '',
                'home_score': '-',
                'away_score': '-',
                'status': '',
                'venue': '',
                'date': '',
                'competition': '',
                'home_record': '',
                'away_record': '',
                'key_players': {'home': [], 'away': []},
                'head_to_head': []
            }
            
            # Get team names and records
            team_links = soup.find_all('a', href=lambda x: x and '/football/club/_/id/' in x)
            teams_found = []
            for link in team_links[:2]:
                team_name = link.get_text(strip=True)
                if team_name and len(team_name) > 2:
                    teams_found.append(team_name)
            
            if len(teams_found) >= 2:
                match_details['home_team'] = teams_found[0]
                match_details['away_team'] = teams_found[1]
            
            print(f"Teams found: {teams_found}")
            
            # Get scores if available
            score_elems = soup.find_all('div', class_=lambda x: x and 'score' in x.lower() if x else False)
            for elem in score_elems:
                text = elem.get_text(strip=True)
                if text.isdigit():
                    if match_details['home_score'] == '-':
                        match_details['home_score'] = text
                    else:
                        match_details['away_score'] = text
                        break
            
            # Get team records
            text_content = soup.get_text()
            record_pattern = re.findall(r'(\d+-\d+-\d+,\s*\d+\s*PTS)', text_content)
            if len(record_pattern) >= 2:
                match_details['home_record'] = record_pattern[0]
                match_details['away_record'] = record_pattern[1]
            
            # Get competition info
            comp_elem = soup.find('div', class_=lambda x: x and 'GameInfo' in x if x else False)
            if comp_elem:
                match_details['competition'] = comp_elem.get_text(strip=True)
            
            # Get key players
            player_sections = soup.find_all('div', class_=lambda x: x and 'PlayerCard' in x if x else False)
            for section in player_sections[:12]:  # Top scorers and assisters
                player_link = section.find('a', href=lambda x: x and '/football/player/' in x)
                if player_link:
                    player_name = player_link.get_text(strip=True)
                    # Get player stats
                    stats_text = section.get_text()
                    
                    # Extract position, matches, goals/assists
                    position = ''
                    matches = ''
                    stat_value = ''
                    
                    if 'Forward' in stats_text:
                        position = 'Forward'
                    elif 'Midfielder' in stats_text:
                        position = 'Midfielder'
                    elif 'Defender' in stats_text:
                        position = 'Defender'
                    
                    matches_match = re.search(r'Matches:\s*(\d+)', stats_text)
                    if matches_match:
                        matches = matches_match.group(1)
                    
                    goals_match = re.search(r'Goals:\s*(\d+)', stats_text)
                    assists_match = re.search(r'Assists:\s*(\d+)', stats_text)
                    
                    if goals_match:
                        stat_value = f"{goals_match.group(1)} goals"
                    elif assists_match:
                        stat_value = f"{assists_match.group(1)} assists"
                    
                    player_info = {
                        'name': player_name,
                        'position': position,
                        'matches': matches,
                        'stat': stat_value
                    }
                    
                    # Determine team (first 6 are usually home, next 6 away)
                    if len(match_details['key_players']['home']) < 6:
                        match_details['key_players']['home'].append(player_info)
                    else:
                        match_details['key_players']['away'].append(player_info)
            
            # Get head-to-head history
            h2h_table = soup.find('table', class_=lambda x: x and 'Table' in x if x else False)
            if not h2h_table:
                # Look for match result links
                result_links = soup.find_all('a', href=lambda x: x and '/football/match/_/gameId/' in x and x != f'/football/match/_/gameId/{game_id}')
                
                for link in result_links[:5]:
                    # Get parent container
                    parent = link.find_parent('tr') or link.find_parent('div')
                    if parent:
                        h2h_text = parent.get_text()
                        # Look for score pattern
                        score_match = re.search(r'(\d+)\s*-\s*(\d+)', h2h_text)
                        if score_match:
                            match_details['head_to_head'].append({
                                'text': h2h_text.strip(),
                                'url': f"{self.BASE_URL}{link.get('href')}"
                            })
            
            print(f"Match details scraped successfully: {match_details['home_team']} vs {match_details['away_team']}")
            return match_details
        
        except Exception as e:
            print(f"Error fetching match details: {e}")
            import traceback
            traceback.print_exc()
            # Return basic structure even on error
            return {
                'game_id': game_id,
                'home_team': 'Unknown',
                'away_team': 'Unknown',
                'home_score': '-',
                'away_score': '-',
                'status': 'Error loading',
                'venue': '',
                'date': '',
                'competition': '',
                'home_record': '',
                'away_record': '',
                'key_players': {'home': [], 'away': []},
                'head_to_head': [],
                'error': str(e)
            }
    
    def get_top_scorers(self, league_code):
        """
        Scrape league top scorers from ESPN stats page
        
        Args:
            league_code: League code (e.g., 'eng.1' for Premier League)
        
        Returns:
            DataFrame with top scorers (RK, Name, Team, P, G)
        """
        url = f"{self.BASE_URL}/stats/_/league/{league_code}"
        
        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            scorers_data = []
            
            # Find all table bodies - first one is Top Scorers, second is Top Assists
            all_tbodies = soup.find_all('tbody', class_='Table__TBODY')
            
            for tbody in all_tbodies:
                rows = tbody.find_all('tr')
                for row in rows:
                    player_link = row.find('a', href=lambda x: x and '/football/player/' in x)
                    team_link = row.find('a', href=lambda x: x and '/football/club/' in x)
                    
                    if not player_link or not team_link:
                        continue
                    
                    cells = row.find_all('td', class_='Table__TD') or row.find_all('td')
                    cell_texts = [c.get_text(strip=True) for c in cells]
                    nums = [int(t) for t in cell_texts if t.isdigit()]
                    
                    if len(nums) < 3:
                        continue
                    
                    # Format: RK, P, G (or RK, P, A for assists)
                    # Top Scorers table has G as last column; Top Assists has A
                    rk, games_played, stat = nums[0], nums[1], nums[2]
                    
                    # First table is Top Scorers (G column), second is Top Assists (A column)
                    # We only want Top Scorers - stop after first table with data
                    scorers_data.append({
                        'RK': rk,
                        'Name': player_link.get_text(strip=True),
                        'Team': team_link.get_text(strip=True).replace('&amp;', '&'),
                        'P': games_played,
                        'G': stat
                    })
                
                # First table = Top Scorers; second = Top Assists. Stop after first.
                break
            
            df = pd.DataFrame(scorers_data)
            if not df.empty:
                df = df.drop_duplicates(subset=['Name', 'Team', 'G'], keep='first')
                df = df.sort_values(['G', 'P'], ascending=[False, True]).reset_index(drop=True)
                df['RK'] = range(1, len(df) + 1)
            return df
        
        except Exception as e:
            print(f"Error fetching top scorers: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()
    
    def get_team_form(self, standings_df):
        """
        Calculate team form metrics using numpy
        
        Args:
            standings_df: DataFrame with standings data
        
        Returns:
            DataFrame with form metrics
        """
        if standings_df.empty:
            return standings_df
        
        # Calculate form score (weighted by recent performance)
        games_played = standings_df['GP'].replace(0, np.nan)
        win_rate = (standings_df['W'] / games_played).fillna(0)
        points_per_game = (standings_df['P'] / games_played).fillna(0)
        goal_diff_range = standings_df['GD'].max() - standings_df['GD'].min()
        if goal_diff_range == 0:
            goal_diff_norm = pd.Series(0.0, index=standings_df.index)
        else:
            goal_diff_norm = (
                standings_df['GD'] - standings_df['GD'].min()
            ) / goal_diff_range
        
        # Weighted form score using numpy
        weights = np.array([0.4, 0.4, 0.2])
        form_components = np.column_stack([win_rate, points_per_game / 3, goal_diff_norm])
        standings_df['Form_Score'] = np.round(np.dot(form_components, weights) * 100, 1)
        
        return standings_df
