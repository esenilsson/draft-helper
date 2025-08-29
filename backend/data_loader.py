import pandas as pd
import os
from typing import List, Dict, Optional
from player import Player, Position
import re


class CSVDataLoader:
    """Load player data from CSV files"""
    
    def __init__(self, data_directory: str = "../data"):
        self.data_directory = data_directory
    
    def load_players_from_csv(self, csv_file: str) -> List[Player]:
        """Load players from a specific CSV file"""
        file_path = os.path.join(self.data_directory, csv_file)
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"CSV file not found: {file_path}")
        
        df = pd.read_csv(file_path)
        players = []
        
        for _, row in df.iterrows():
            try:
                player = self._create_player_from_row(row, csv_file)
                if player:
                    players.append(player)
            except Exception as e:
                print(f"Error processing row {row}: {e}")
                continue
        
        return players
    
    def _create_player_from_row(self, row: pd.Series, source_file: str) -> Optional[Player]:
        """Create a Player object from a CSV row"""
        
        # Handle different CSV formats
        name = self._extract_name(row)
        position = self._extract_position(row)
        team = self._extract_team(row)
        
        if not name or not position:
            return None
        
        # Extract numerical data
        projected_points = self._extract_projected_points(row)
        adp = self._extract_adp(row)
        
        # Create rankings dict from source
        rankings = {
            'source': source_file,
            'rank': self._extract_rank(row),
            'tier': self._extract_tier(row)
        }
        
        return Player(
            name=name,
            position=position,
            team=team,
            projected_points=projected_points,
            adp=adp,
            rankings=rankings
        )
    
    def _extract_name(self, row: pd.Series) -> Optional[str]:
        """Extract player name from row"""
        name_columns = ['PLAYER NAME', 'Player Name', 'Name', 'name', 'player']
        
        for col in name_columns:
            if col in row.index and pd.notna(row[col]):
                return str(row[col]).strip()
        
        return None
    
    def _extract_position(self, row: pd.Series) -> Optional[Position]:
        """Extract and normalize position from row"""
        pos_columns = ['POS', 'Position', 'Pos', 'position']
        
        for col in pos_columns:
            if col in row.index and pd.notna(row[col]):
                pos_str = str(row[col]).strip().upper()
                
                # Handle position with number suffix (e.g., "WR1", "RB2")
                pos_clean = re.sub(r'\d+$', '', pos_str)
                
                try:
                    return Position(pos_clean)
                except ValueError:
                    # Handle special cases
                    if pos_clean in ['D/ST', 'DEF']:
                        return Position.DST
                    continue
        
        return None
    
    def _extract_team(self, row: pd.Series) -> str:
        """Extract team from row"""
        team_columns = ['TEAM', 'Team', 'team', 'TM']
        
        for col in team_columns:
            if col in row.index and pd.notna(row[col]):
                return str(row[col]).strip().upper()
        
        return ""
    
    def _extract_projected_points(self, row: pd.Series) -> float:
        """Extract projected points from row"""
        point_columns = ['Projected Points', 'Points', 'FPTS', 'Pts', 'projected_points']
        
        for col in point_columns:
            if col in row.index and pd.notna(row[col]):
                try:
                    return float(row[col])
                except (ValueError, TypeError):
                    continue
        
        return 0.0
    
    def _extract_adp(self, row: pd.Series) -> float:
        """Extract ADP from row"""
        adp_columns = ['ADP', 'Adp', 'adp', 'AVG PICK', 'Average Pick']
        
        for col in adp_columns:
            if col in row.index and pd.notna(row[col]):
                try:
                    return float(row[col])
                except (ValueError, TypeError):
                    continue
        
        return 0.0
    
    def _extract_rank(self, row: pd.Series) -> Optional[int]:
        """Extract ranking from row"""
        rank_columns = ['RK', 'Rank', 'rank', 'Overall', 'overall']
        
        for col in rank_columns:
            if col in row.index and pd.notna(row[col]):
                try:
                    return int(row[col])
                except (ValueError, TypeError):
                    continue
        
        return None
    
    def _extract_tier(self, row: pd.Series) -> Optional[int]:
        """Extract tier from row"""
        tier_columns = ['TIERS', 'Tier', 'tier', 'Tiers']
        
        for col in tier_columns:
            if col in row.index and pd.notna(row[col]):
                try:
                    return int(row[col])
                except (ValueError, TypeError):
                    continue
        
        return None
    
    def load_all_csv_files(self) -> Dict[str, List[Player]]:
        """Load players from all CSV files in the data directory"""
        if not os.path.exists(self.data_directory):
            return {}
        
        csv_files = [f for f in os.listdir(self.data_directory) if f.endswith('.csv')]
        all_data = {}
        
        for csv_file in csv_files:
            try:
                players = self.load_players_from_csv(csv_file)
                all_data[csv_file] = players
                print(f"Loaded {len(players)} players from {csv_file}")
            except Exception as e:
                print(f"Error loading {csv_file}: {e}")
        
        return all_data
    
    def merge_player_data(self, data_dict: Dict[str, List[Player]]) -> List[Player]:
        """Merge player data from multiple sources"""
        merged_players = {}
        
        for source, players in data_dict.items():
            for player in players:
                player_key = self._normalize_name(player.name)
                
                if player_key in merged_players:
                    # Merge data for existing player
                    existing = merged_players[player_key]
                    existing.rankings.update(player.rankings)
                    
                    # Use non-zero values when available
                    if player.projected_points > 0 and existing.projected_points == 0:
                        existing.projected_points = player.projected_points
                    if player.adp > 0 and existing.adp == 0:
                        existing.adp = player.adp
                else:
                    merged_players[player_key] = player
        
        return list(merged_players.values())
    
    def _normalize_name(self, name: str) -> str:
        """Normalize player name for matching"""
        # Remove special characters and extra spaces
        normalized = re.sub(r'[^\w\s]', '', name.lower())
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        return normalized


# Utility function to copy CSV files to draft-helper
def copy_csv_files():
    """Copy CSV files from main data directory to draft-helper"""
    import shutil
    
    source_dir = "/Users/emil/projects/nfl-fantasy/data"
    target_dir = "/Users/emil/projects/nfl-fantasy/draft-helper/data"
    
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)
    
    if os.path.exists(source_dir):
        for file in os.listdir(source_dir):
            if file.endswith('.csv'):
                shutil.copy2(
                    os.path.join(source_dir, file),
                    os.path.join(target_dir, file)
                )
                print(f"Copied {file}")


if __name__ == "__main__":
    # Copy CSV files first
    copy_csv_files()
    
    # Test the loader
    loader = CSVDataLoader("../data")
    all_data = loader.load_all_csv_files()
    merged_players = loader.merge_player_data(all_data)
    
    print(f"Total merged players: {len(merged_players)}")
    
    # Show some examples
    for i, player in enumerate(merged_players[:5]):
        print(f"{i+1}. {player.name} ({player.position}) - {player.team}")
        print(f"   Projected: {player.projected_points}, ADP: {player.adp}")
        print(f"   Rankings: {player.rankings}")
        print()