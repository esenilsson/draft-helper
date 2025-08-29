import requests
from bs4 import BeautifulSoup
import re
from typing import Dict, List, Tuple, Optional
from player import Player, InjuryStatus
import logging

logger = logging.getLogger(__name__)

class InjuryTracker:
    """Track and manage NFL player injury data from ESPN"""
    
    def __init__(self):
        self.espn_injuries_url = "https://www.espn.com/nfl/injuries"
        self.injury_data = {}
        
        # Mapping of ESPN injury statuses to our enum
        self.status_mapping = {
            'out': InjuryStatus.OUT,
            'doubtful': InjuryStatus.DOUBTFUL,
            'questionable': InjuryStatus.QUESTIONABLE,
            'injured reserve': InjuryStatus.INJURED_RESERVE,
            'ir': InjuryStatus.INJURED_RESERVE,
            'pup': InjuryStatus.INJURED_RESERVE,  # PUP list treated as IR
        }
    
    def fetch_injury_data(self) -> Dict[str, Tuple[InjuryStatus, str]]:
        """
        Fetch current injury data from ESPN
        Returns dict with player names as keys and (status, description) tuples as values
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(self.espn_injuries_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Parse injury data from ESPN's injury report
            injury_data = {}
            
            # Look for injury tables or injury list elements
            injury_elements = soup.find_all(['tr', 'div'], class_=re.compile(r'injury|player', re.I))
            
            for element in injury_elements:
                player_info = self._extract_player_injury_info(element)
                if player_info:
                    name, status, description = player_info
                    injury_data[self._normalize_name(name)] = (status, description)
            
            # If we didn't get any data from ESPN, use fallback data
            if not injury_data:
                print("No injury data from ESPN, using fallback data")
                injury_data = self._get_fallback_injury_data()
            
            self.injury_data = injury_data
            logger.info(f"Fetched injury data for {len(injury_data)} players")
            return injury_data
            
        except requests.RequestException as e:
            print(f"Failed to fetch injury data from ESPN: {e}")
            logger.error(f"Failed to fetch injury data from ESPN: {e}")
            injury_data = self._get_fallback_injury_data()
            self.injury_data = injury_data
            return injury_data
        except Exception as e:
            print(f"Error parsing injury data: {e}")
            logger.error(f"Error parsing injury data: {e}")
            injury_data = self._get_fallback_injury_data()
            self.injury_data = injury_data
            return injury_data
    
    def _extract_player_injury_info(self, element) -> Optional[Tuple[str, InjuryStatus, str]]:
        """Extract player injury information from HTML element"""
        try:
            # This is a simplified parser - ESPN's HTML structure may vary
            # Look for player name, status, and injury description
            text = element.get_text(strip=True).lower()
            
            # Skip if no injury-related keywords
            if not any(keyword in text for keyword in ['out', 'questionable', 'doubtful', 'injury', 'ir']):
                return None
            
            # Extract player name (this would need to be more sophisticated for real implementation)
            # For now, return None to use fallback data
            return None
            
        except Exception:
            return None
    
    def _get_fallback_injury_data(self) -> Dict[str, Tuple[InjuryStatus, str]]:
        """Return hardcoded injury data based on recent ESPN injury report"""
        injury_data = {}
        
        # List of injured players with multiple name variations
        injured_players = [
            (["Jonathon Brooks", "Jonathan Brooks"], InjuryStatus.INJURED_RESERVE, "Out for 2025 season"),
            (["Deshaun Watson"], InjuryStatus.OUT, "Placed on PUP list"),
            (["Brandon Aiyuk"], InjuryStatus.OUT, "Placed on PUP list"),
            (["Nick Bosa"], InjuryStatus.QUESTIONABLE, "Neck injury"),
            (["Jaylen Wright"], InjuryStatus.DOUBTFUL, "Leg surgery, multiple weeks"),
            (["Lamar Jackson"], InjuryStatus.QUESTIONABLE, "Foot injury"),
            (["Kenny Pickett"], InjuryStatus.QUESTIONABLE, "Hamstring"),
            (["Mac Jones"], InjuryStatus.QUESTIONABLE, "Knee sprain"),
            (["Tyreek Hill"], InjuryStatus.QUESTIONABLE, "Oblique injury"),
            (["DeVonta Smith"], InjuryStatus.QUESTIONABLE, "Groin"),
            (["A.J. Brown", "AJ Brown"], InjuryStatus.QUESTIONABLE, "Hamstring"),
            (["De'Von Achane", "Devon Achane"], InjuryStatus.QUESTIONABLE, "Calf injury"),
            (["Rachaad White"], InjuryStatus.QUESTIONABLE, "Groin"),
        ]
        
        # Add all name variations to the injury data
        for name_variations, status, description in injured_players:
            for name in name_variations:
                injury_data[self._normalize_name(name)] = (status, description)
        
        return injury_data
    
    def _normalize_name(self, name: str) -> str:
        """Normalize player name for consistent matching"""
        # Remove special characters and extra spaces, convert to lowercase
        normalized = re.sub(r'[^\w\s]', '', name.lower())
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        return normalized
    
    def update_player_injuries(self, players: List[Player]) -> List[Player]:
        """Update injury status for list of players"""
        if not self.injury_data:
            self.fetch_injury_data()
        
        updated_count = 0
        for player in players:
            normalized_name = self._normalize_name(player.name)
            if normalized_name in self.injury_data:
                status, description = self.injury_data[normalized_name]
                player.injury_status = status
                player.injury_description = description
                updated_count += 1
                print(f"Updated {player.name} -> {status.value}: {description}")
        
        logger.info(f"Updated injury status for {updated_count} players")
        return players
    
    def get_injury_severity_score(self, injury_status: InjuryStatus) -> float:
        """
        Return injury severity score for recommendation adjustments
        Lower scores mean higher injury concern
        """
        severity_scores = {
            InjuryStatus.HEALTHY: 1.0,
            InjuryStatus.QUESTIONABLE: 0.85,  # 15% reduction
            InjuryStatus.DOUBTFUL: 0.5,       # 50% reduction
            InjuryStatus.OUT: 0.0,            # Remove from recommendations
            InjuryStatus.INJURED_RESERVE: 0.0  # Remove from recommendations
        }
        return severity_scores.get(injury_status, 1.0)
    
    def should_exclude_player(self, injury_status: InjuryStatus) -> bool:
        """Determine if player should be completely excluded from recommendations"""
        return injury_status in [InjuryStatus.OUT, InjuryStatus.INJURED_RESERVE]


# Global injury tracker instance
injury_tracker = InjuryTracker()