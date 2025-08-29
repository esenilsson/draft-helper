# GitHub Actions Automated Deployment Setup

This guide explains how to set up automated building and deployment of your static Fantasy Draft Helper using GitHub Actions.

## What It Does

The GitHub Action will:
- ✅ **Auto-build** when you push CSV data updates
- ✅ **Fetch fresh injury data** from ESPN daily 
- ✅ **Deploy to GitHub Pages** automatically
- ✅ **Run on schedule** (daily at noon UTC) for injury updates

## Setup Steps

### 1. Push to GitHub

```bash
# Initialize git repo if not already done
git init
git add .
git commit -m "Initial commit with GitHub Actions setup"

# Create GitHub repo and push
git remote add origin https://github.com/yourusername/draft-helper.git
git branch -M main
git push -u origin main
```

### 2. Enable GitHub Pages

1. Go to your repo on GitHub
2. Click **Settings** → **Pages**
3. Under **Source**, select **GitHub Actions**
4. Click **Save**

### 3. Trigger First Build

The workflow will trigger automatically when you:
- Push changes to CSV files in `/data/`
- Push changes to backend code
- Manually trigger via GitHub Actions tab

Or trigger manually:
1. Go to **Actions** tab in your repo
2. Click **Build and Deploy Static Fantasy Draft Helper**
3. Click **Run workflow** → **Run workflow**

### 4. Access Your Site

Once the action completes:
- Your site will be available at: `https://yourusername.github.io/draft-helper/`
- Check the Actions tab for build logs and status

## Workflow Features

### Automatic Triggers
- **Push to main**: When you update data or code
- **Daily schedule**: Runs at 12:00 UTC to get fresh injury data
- **Manual**: You can trigger anytime from GitHub

### Build Process
1. **Setup Python environment** with dependencies
2. **Load CSV data** from `/data/` directory  
3. **Fetch current injury data** from ESPN
4. **Export static JSON files** with all player data
5. **Deploy to GitHub Pages** automatically

### What Gets Built
- `index.html` - Complete standalone app
- `players_data.json` - All player data with injuries + build metadata
- `strategies.json` - Recommendation algorithms
- `injury_config.json` - Injury severity settings

## Customization

### Change Schedule
Edit `.github/workflows/build-static.yml`:
```yaml
schedule:
  - cron: '0 8 * * *'  # 8:00 UTC daily
```

### Add Custom Domain
1. Add `CNAME` file to `static_version/` with your domain
2. Configure DNS to point to GitHub Pages

### Environment Variables
The workflow automatically detects it's running in GitHub Actions and logs additional build info.

## Monitoring

- **Build status**: Check the Actions tab
- **Build logs**: Click on workflow run for detailed logs  
- **Site status**: Build info shows in the static site header
- **Injury updates**: Logs show how many players updated

## Local Testing

Test the export script locally before pushing:
```bash
cd /path/to/draft-helper
source .venv/bin/activate
python export_static_data.py
```

## Troubleshooting

### Build Fails
- Check Actions tab for error logs
- Ensure all CSV files are valid
- Verify dependencies in `requirements.txt`

### Site Not Updating
- Confirm GitHub Pages source is set to "GitHub Actions"
- Check if build completed successfully
- Clear browser cache

### Injury Data Issues  
- ESPN scraping may fail occasionally
- Fallback data ensures site still works
- Check logs for injury update status

## File Structure
```
draft-helper/
├── .github/workflows/build-static.yml  # GitHub Action
├── data/                               # CSV files
├── backend/                           # Python code  
├── export_static_data.py              # Build script
└── static_version/                    # Generated files
    ├── index.html
    ├── players_data.json
    ├── strategies.json  
    └── injury_config.json
```