from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import os
from data_loader import CSVDataLoader
from player import RecommendationEngine, create_vor_strategy, ADPStrategy, ExpertStrategy, Position, InjuryStatus
from injury_tracker import injury_tracker

app = Flask(__name__)
CORS(app)

# Global data
players_data = []
drafted_players = []
current_roster = {position: [] for position in Position}
recommendation_engine = None

def initialize_data():
    """Initialize player data and recommendation engine"""
    global players_data, recommendation_engine
    
    loader = CSVDataLoader("../data")
    all_data = loader.load_all_csv_files()
    players_data = loader.merge_player_data(all_data)
    
    # Use rankings as pseudo-projected points for demonstration
    for player in players_data:
        if player.rankings.get('rank'):
            # Convert rank to pseudo points (higher rank = more points)
            player.projected_points = max(0, 300 - player.rankings['rank'])
    
    # Update injury data for all players
    injury_tracker.update_player_injuries(players_data)
    
    # Initialize recommendation engine with Expert strategy
    expert_strategy = ExpertStrategy()
    recommendation_engine = RecommendationEngine(expert_strategy)
    
    print(f"Initialized with {len(players_data)} players")
    injured_count = sum(1 for p in players_data if p.injury_status != InjuryStatus.HEALTHY)
    print(f"Found {injured_count} players with injury concerns")

@app.route('/')
def serve_frontend():
    return send_from_directory('../frontend', 'index.html')

@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('../frontend', filename)

@app.route('/api/players')
def get_players():
    """Get all available players"""
    available_players = [p for p in players_data if p not in drafted_players and not p.excluded]
    
    return jsonify([{
        'name': p.name,
        'position': p.position.value,
        'team': p.team,
        'projected_points': p.projected_points,
        'adp': p.adp,
        'rankings': p.rankings,
        'excluded': p.excluded,
        'injury_status': p.injury_status.value,
        'injury_description': p.injury_description
    } for p in available_players])

@app.route('/api/recommendations')
def get_recommendations():
    """Get player recommendations"""
    if not recommendation_engine:
        return jsonify({'error': 'Recommendation engine not initialized'}), 500
    
    available_players = [p for p in players_data if p not in drafted_players]
    recommendations = recommendation_engine.get_recommendations(
        available_players, drafted_players, current_roster
    )
    
    return jsonify([{
        'player': {
            'name': rec['player'].name,
            'position': rec['player'].position.value,
            'team': rec['player'].team,
            'projected_points': rec['player'].projected_points,
            'rankings': rec['player'].rankings,
            'injury_status': rec['player'].injury_status.value,
            'injury_description': rec['player'].injury_description
        },
        'score': rec['score'],
        'reasoning': rec['reasoning']
    } for rec in recommendations])

@app.route('/api/draft-player', methods=['POST'])
def draft_player():
    """Draft a player"""
    data = request.get_json()
    player_name = data.get('name')
    
    # Find the player
    player = next((p for p in players_data if p.name == player_name), None)
    if not player:
        return jsonify({'error': 'Player not found'}), 404
    
    # Check if player is already drafted
    if player in drafted_players:
        return jsonify({'error': f'{player_name} is already drafted'}), 400
    
    # Add to drafted players and current roster
    drafted_players.append(player)
    if player.position not in current_roster:
        current_roster[player.position] = []
    current_roster[player.position].append(player)
    
    return jsonify({'success': True})

@app.route('/api/exclude-player', methods=['POST'])
def exclude_player():
    """Exclude a player from recommendations"""
    data = request.get_json()
    player_name = data.get('name')
    excluded = data.get('excluded', True)
    
    # Find the player
    player = next((p for p in players_data if p.name == player_name), None)
    if not player:
        return jsonify({'error': 'Player not found'}), 404
    
    player.excluded = excluded
    return jsonify({'success': True})

@app.route('/api/roster')
def get_roster():
    """Get current roster"""
    roster_data = {}
    for position, players in current_roster.items():
        roster_data[position.value] = [{
            'name': p.name,
            'position': p.position.value,
            'team': p.team,
            'projected_points': p.projected_points
        } for p in players]
    
    return jsonify(roster_data)

@app.route('/api/roster-needs')
def get_roster_needs():
    """Get roster needs summary"""
    needs = {
        'QB': max(0, 1 - len(current_roster.get(Position.QB, []))),
        'RB': max(0, 2 - len(current_roster.get(Position.RB, []))),
        'WR': max(0, 2 - len(current_roster.get(Position.WR, []))),
        'TE': max(0, 1 - len(current_roster.get(Position.TE, []))),
        'K': max(0, 1 - len(current_roster.get(Position.K, []))),
        'DST': max(0, 1 - len(current_roster.get(Position.DST, [])))
    }
    
    return jsonify(needs)

@app.route('/api/change-strategy', methods=['POST'])
def change_strategy():
    """Change recommendation strategy"""
    global recommendation_engine
    
    data = request.get_json()
    strategy_type = data.get('strategy', 'vor')
    
    if strategy_type == 'vor':
        strategy = create_vor_strategy(players_data)
    elif strategy_type == 'adp':
        strategy = ADPStrategy()
    elif strategy_type == 'expert':
        strategy = ExpertStrategy()
    else:
        return jsonify({'error': 'Invalid strategy'}), 400
    
    recommendation_engine = RecommendationEngine(strategy)
    return jsonify({'success': True})

@app.route('/api/reset')
def reset_draft():
    """Reset draft state"""
    global drafted_players, current_roster
    
    drafted_players = []
    current_roster = {position: [] for position in Position}
    
    # Reset exclusions
    for player in players_data:
        player.excluded = False
    
    return jsonify({'success': True})

@app.route('/api/refresh-injuries', methods=['POST'])
def refresh_injuries():
    """Refresh injury data from ESPN"""
    try:
        injury_tracker.fetch_injury_data()
        injury_tracker.update_player_injuries(players_data)
        
        injured_count = sum(1 for p in players_data if p.injury_status != InjuryStatus.HEALTHY)
        
        return jsonify({
            'success': True, 
            'injured_players': injured_count,
            'message': f'Updated injury data for {injured_count} players'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    initialize_data()
    app.run(debug=True, port=5001, host='127.0.0.1')