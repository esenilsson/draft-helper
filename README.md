# NFL Fantasy Draft Helper

A simplified fantasy football draft assistant with player recommendations and team tracking.

## Features

- **Player Recommendations**: Smart recommendations based on Expert Strategy (2025), Value Over Replacement (VOR), or Average Draft Position (ADP)
- **Player Selection**: Draft players and track your team composition
- **Player Exclusion**: Exclude players taken by other teams or personal preferences
- **Team Overview**: Track roster needs and current team composition
- **CSV Data Loading**: Load player data from CSV files
- **File Upload**: Upload new CSV files with updated player data
- **Strategy Selection**: Switch between different recommendation strategies

## Quick Start

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd draft-helper/backend
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the Flask server:
   ```bash
   python app.py
   ```

### Frontend Access

1. Open your web browser and go to:
   ```
   http://localhost:5001
   ```

## Usage

### Basic Draft Flow

1. **Select Strategy**: Choose between Expert Strategy (default), VOR, or ADP recommendation strategies
2. **Review Recommendations**: Top recommended players appear in the left column
3. **Draft Players**: Click "Draft" to add players to your team
4. **Exclude Players**: Click "Exclude" to remove players from consideration
5. **Track Progress**: Monitor roster needs in the right sidebar

### CSV File Management

1. **Upload New Data**: Click "Upload CSV File" to add new player data
2. **Manage Files**: Click "Manage Files" to view and delete existing CSV files
3. **Automatic Reload**: Player data refreshes automatically when files are updated

### CSV File Format

CSV files should contain player data with these possible column headers:
- Player Name: `PLAYER NAME`, `Player Name`, `Name`, `name`, `player`
- Position: `POS`, `Position`, `Pos`, `position`
- Team: `TEAM`, `Team`, `team`, `TM`
- Rankings: `RK`, `Rank`, `rank`, `Overall`
- Tiers: `TIERS`, `Tier`, `tier`
- Projected Points: `Projected Points`, `Points`, `FPTS`, `Pts`
- ADP: `ADP`, `Adp`, `adp`, `AVG PICK`

## Project Structure

```
draft-helper/
├── backend/
│   ├── app.py              # Flask API server
│   ├── player.py           # Player models and recommendation engine
│   ├── data_loader.py      # CSV data loading functionality
│   └── requirements.txt    # Python dependencies
├── frontend/
│   └── index.html         # Single-page web application
├── data/                  # CSV files directory
└── README.md             # This file
```

## Recommendation Strategies

### Expert Strategy (2025) - Default
- Incorporates insights from PFF, ESPN, and CBS Sports experts
- Emphasizes elite WRs and RBs in early rounds
- Values premium tight ends (Rounds 2-3)
- Waits on QB unless elite dual-threat available
- Includes sleeper bonuses for breakout candidates
- Factors in team offensive strength and player tiers

### Value Over Replacement (VOR)
- Calculates player value compared to replacement-level players at each position
- Factors in positional scarcity and roster needs
- Better for identifying undervalued players

### Average Draft Position (ADP)  
- Based on where players are typically drafted
- Simple and reliable for following consensus
- Good for avoiding major reaches

## Customization

### Adding New Strategies
1. Create a new strategy class inheriting from `RecommendationStrategy` in `player.py`
2. Implement the `calculate_score` method
3. Add the strategy to the API endpoint in `app.py`
4. Update the frontend dropdown

### Modifying Roster Requirements
Update the `_get_need_multiplier` method in the strategy classes to change position requirements.

## Troubleshooting

### CSV Upload Issues
- Ensure CSV files have proper column headers
- Check file size (max 16MB)
- Verify CSV format and encoding

### Recommendation Problems
- Confirm player data loaded correctly
- Check console for JavaScript errors
- Restart the Flask server

### Performance Issues
- Large CSV files may take time to process
- Consider filtering data before upload
- Monitor browser memory usage with many players# draft-helper
