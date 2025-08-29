# NFL Fantasy Draft Helper - Static Version

This is a standalone static version of the NFL Fantasy Draft Helper that runs entirely in the browser without needing a backend server.

## Features

✅ **All original functionality**:
- Player recommendations with 3 strategies (Expert, VOR, ADP)
- Player drafting and team tracking
- Search and filter players
- Injury status integration

✅ **Injury tracking included**:
- Players marked as OUT/IR are excluded from recommendations
- Questionable players have reduced recommendation scores
- Injury status badges and descriptions shown

✅ **Current as of export date**:
- 661 players with current injury data
- 12 players with injury concerns tracked

## Files Required

- `index.html` - Main application file
- `players_data.json` - Player data with injury information
- `strategies.json` - Recommendation strategy configurations  
- `injury_config.json` - Injury severity mappings

## How to Host

### Option 1: Simple Local Server
```bash
# Navigate to static_version directory
cd static_version

# Start simple HTTP server
python3 -m http.server 8080

# Open http://localhost:8080 in browser
```

### Option 2: Static Hosting Services
Upload all files to any static hosting service:
- **GitHub Pages**: Create repo, upload files, enable Pages
- **Netlify**: Drag folder to netlify.com/drop
- **Vercel**: Connect to GitHub repo or drag folder
- **AWS S3**: Upload to S3 bucket with static hosting enabled

### Option 3: CDN/Cloud Storage
- Upload to Google Cloud Storage, Azure Blob, etc.
- Make bucket/container publicly readable
- Access via the provided URL

## Limitations

❌ **No live updates**: Data is frozen at export time
❌ **No real-time injury updates**: Must re-export to get fresh injury data
❌ **No persistence**: Draft resets when page refreshes
❌ **Local storage only**: Draft data not shared between devices

## Updating Data

To get fresh data with updated injuries:
1. Go back to the main project
2. Run `python export_static_data.py` 
3. Copy new JSON files to your hosted static version
4. Refresh the page

## Browser Compatibility

Works in all modern browsers. No special requirements beyond JavaScript enabled.

## Size

Total size: ~200KB (mostly player data)
- Loads quickly on any connection
- Works offline after first load