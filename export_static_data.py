#!/usr/bin/env python3
"""
Export player data and recommendation logic to static JSON files for standalone website
"""

import json
import os
import sys
from pathlib import Path

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from data_loader import CSVDataLoader
from player import Position, InjuryStatus, ExpertStrategy, ADPStrategy, create_vor_strategy
from injury_tracker import injury_tracker

def export_player_data():
    """Export all player data with injury information to JSON"""
    
    # Load player data
    loader = CSVDataLoader("data")
    all_data = loader.load_all_csv_files()
    players_data = loader.merge_player_data(all_data)
    
    # Convert ranks to projected points
    for player in players_data:
        if player.rankings.get('rank'):
            player.projected_points = max(0, 300 - player.rankings['rank'])
    
    # Update injury data
    injury_tracker.update_player_injuries(players_data)
    
    # Convert players to JSON-serializable format
    players_json = []
    for player in players_data:
        players_json.append({
            'name': player.name,
            'position': player.position.value,
            'team': player.team,
            'projected_points': player.projected_points,
            'adp': player.adp,
            'rankings': player.rankings,
            'injury_status': player.injury_status.value,
            'injury_description': player.injury_description,
            'excluded': False  # Reset for static version
        })
    
    # Create static directory
    static_dir = Path('static_version')
    static_dir.mkdir(exist_ok=True)
    
    # Export players data
    with open(static_dir / 'players_data.json', 'w') as f:
        json.dump(players_json, f, indent=2)
    
    # Export strategy configurations
    strategies = {
        'expert': {
            'name': 'Expert Strategy (2025)',
            'description': 'Based on 2025 fantasy football expert insights',
            'position_priority': {
                'WR': 1.0,
                'RB': 1.0,
                'TE': 0.9,
                'QB': 0.7,
                'K': 0.3,
                'DST': 0.3
            },
            'sleepers': {
                'R.J. Harvey': 50,
                'Marvin Mims Jr.': 40,
                'TreVeyon Henderson': 45,
                'Ricky Pearsall': 35,
                'Jordan Mason': 30,
                'J.J. McCarthy': 25
            },
            'elite_offenses': {
                'DAL': 20, 'BUF': 20, 'KC': 20, 'MIA': 15, 
                'SF': 15, 'DET': 15, 'CIN': 10, 'PHI': 10
            }
        },
        'adp': {
            'name': 'Average Draft Position (ADP)',
            'description': 'Based on where players are typically drafted'
        },
        'vor': {
            'name': 'Value Over Replacement (VOR)',
            'description': 'Player value compared to replacement level'
        }
    }
    
    with open(static_dir / 'strategies.json', 'w') as f:
        json.dump(strategies, f, indent=2)
    
    # Export injury severity mappings
    injury_config = {
        'severity_scores': {
            'healthy': 1.0,
            'questionable': 0.85,
            'doubtful': 0.5,
            'out': 0.0,
            'ir': 0.0
        },
        'exclude_statuses': ['out', 'ir']
    }
    
    with open(static_dir / 'injury_config.json', 'w') as f:
        json.dump(injury_config, f, indent=2)
    
    print(f"Exported {len(players_json)} players to static JSON files")
    injured_count = sum(1 for p in players_json if p['injury_status'] != 'healthy')
    print(f"Including {injured_count} players with injury concerns")
    
    return static_dir

if __name__ == "__main__":
    export_player_data()