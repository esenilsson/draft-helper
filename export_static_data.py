#!/usr/bin/env python3
"""
Export player data and recommendation logic to static JSON files for standalone website
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

try:
    from data_loader import CSVDataLoader
    from player import Position, InjuryStatus, ExpertStrategy, ADPStrategy, create_vor_strategy
    from injury_tracker import injury_tracker
except ImportError as e:
    logger.error(f"Failed to import modules: {e}")
    logger.error("Make sure you're running from the correct directory and dependencies are installed")
    sys.exit(1)

def export_player_data():
    """Export all player data with injury information to JSON"""
    
    logger.info("Starting static data export...")
    
    # Load player data
    logger.info("Loading CSV data...")
    data_dir = "data"
    if not os.path.exists(data_dir):
        logger.error(f"Data directory '{data_dir}' not found")
        return None
        
    loader = CSVDataLoader(data_dir)
    all_data = loader.load_all_csv_files()
    
    if not all_data:
        logger.error("No CSV data loaded")
        return None
        
    players_data = loader.merge_player_data(all_data)
    logger.info(f"Loaded {len(players_data)} players")
    
    # Convert ranks to projected points
    for player in players_data:
        if player.rankings.get('rank'):
            player.projected_points = max(0, 300 - player.rankings['rank'])
    
    # Update injury data
    logger.info("Fetching injury data...")
    try:
        injury_tracker.update_player_injuries(players_data)
        injured_count = sum(1 for p in players_data if p.injury_status.value != 'healthy')
        logger.info(f"Updated injury data for {injured_count} players")
    except Exception as e:
        logger.warning(f"Failed to update injury data: {e}")
        logger.info("Continuing with existing injury data...")
    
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
    logger.info(f"Created static directory: {static_dir}")
    
    # Export players data with build metadata
    export_data = {
        'build_info': {
            'timestamp': datetime.now().isoformat(),
            'total_players': len(players_json),
            'injured_players': sum(1 for p in players_json if p['injury_status'] != 'healthy'),
            'git_workflow': os.getenv('GITHUB_WORKFLOW') is not None
        },
        'players': players_json
    }
    
    with open(static_dir / 'players_data.json', 'w') as f:
        json.dump(export_data, f, indent=2)
    logger.info(f"Exported {len(players_json)} players to players_data.json")
    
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
    logger.info("Exported strategy configurations")
    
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
    logger.info("Exported injury configurations")
    
    injured_count = sum(1 for p in players_json if p['injury_status'] != 'healthy')
    logger.info(f"✅ Export completed successfully!")
    logger.info(f"   - Total players: {len(players_json)}")
    logger.info(f"   - Injured players: {injured_count}")
    logger.info(f"   - Output directory: {static_dir.absolute()}")
    
    return static_dir

if __name__ == "__main__":
    export_player_data()