# 🌙 Bedtime Stories - Complete Usage Guide

## Installation

### Prerequisites
- Python 3.9+
- FFmpeg 4.4+
- 8GB RAM minimum
- ~2-3 hours for first run (API initialization)

### Setup

```bash
# 1. Clone and navigate
git clone <repo>
cd bedtime-stories

# 2. Run setup
python setup.py

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure API keys
nano .env
# Add:
# OPENAI_API_KEY=sk-...
# ELEVEN_LABS_API_KEY=...
```

## Quick Start

### Basic Command
```bash
python main.py generate
```
This starts an **interactive wizard** asking for story details.

### With Custom Title
```bash
python main.py generate --title "Uzaydaki Küçük Yıldız"
```

### Full Options
```bash
python main.py generate \
  --title "Story Title" \
  --duration 5 \
  --template fantasy \
  --language tr \
  --output ./my_videos
```

## Command Options

### `generate` Command

| Option | Short | Default | Values |
|--------|-------|---------|--------|
| `--title` | `-t` | Auto | Any string |
| `--duration` | `-d` | 5 | 2-15 minutes |
| `--template` | | fantasy | fantasy, adventure, nature, educational |
| `--language` | `-l` | tr | tr, en |
| `--story-file` | | None | Path to story.json |
| `--output` | `-o` | ./output | Directory path |
| `--dry-run` | | False | Flag (no API calls) |
| `--debug` | | False | Flag (keep temp files) |

### Other Commands

```bash
# Interactive setup wizard
python main.py setup

# Interactive story generation
python main.py interactive

# View configuration
python main.py config

# Clean up old files
python main.py cleanup --days 7
```

## Usage Examples

### Example 1: Turkish 5-Minute Story
```bash
python main.py generate \
  --title "Ayın Arkadaşı" \
  --duration 5 \
  --template adventure \
  --language tr
```

### Example 2: English Fantasy
```bash
python main.py generate \
  --title "The Sleepy Forest" \
  --duration 7 \
  --template fantasy \
  --language en
```

### Example 3: Reuse Existing Story
```bash
# First generate story
python main.py generate --title "My Story"

# Later, reuse without regenerating
python main.py generate \
  --story-file output/videos/20240615_my_story/story.json \
  --duration 6
```

### Example 4: Batch Generation
```bash
#!/bin/bash
# Create 3 stories
python main.py generate --title "Story 1" --duration 5
python main.py generate --title "Story 2" --duration 5
python main.py generate --title "Story 3" --duration 5
```

## Output Structure

Each video generates:

```
output/videos/
└── 20240615_story_title/
    ├── story.json              # Original story
    ├── scenes.json             # Scene breakdown
    ├── image_manifest.json     # Image metadata
    ├── metadata.json           # YouTube metadata
    ├── subtitles.srt           # SRT subtitle file
    ├── thumbnail.png           # YouTube thumbnail (1280x720)
    ├── images/
    │   ├── scene_01.png
    │   ├── scene_02.png
    │   └── ...
    ├── audio/
    │   ├── scene_01_audio.mp3
    │   ├── scene_02_audio.mp3
    │   └── ...
    └── video/
        └── final_video.mp4     # 🎬 FINAL VIDEO
```

## File Descriptions

| File | Purpose | Format |
|------|---------|--------|
| `story.json` | Full story text + metadata | JSON |
| `scenes.json` | Scene breakdown with timings | JSON |
| `final_video.mp4` | **Ready for YouTube** | MP4 |
| `thumbnail.png` | YouTube thumbnail | PNG (1280x720) |
| `subtitles.srt` | Hardcoded + soft subtitles | SRT |
| `metadata.json` | YouTube upload metadata | JSON |

## Upload to YouTube

### Step 1: Prepare
1. Go to https://www.youtube.com/studio
2. Click "CREATE" → "Upload video"
3. Drag `final_video.mp4` to upload area

### Step 2: Fill Details

Copy from `metadata.json`:

```json
{
  "youtube": {
    "title": "🌙 Story Title | Bedtime Story for Kids",
    "description": "...",
    "tags": ["bedtime stories", "kids stories", ...],
    "category": "22",
    "made_for_kids": true
  }
}
```

### Step 3: Subtitles

1. In YouTube Studio: "Subtitles" → "Auto-generated"
2. Or upload `subtitles.srt` for manual/hard-coded captions

### Step 4: Thumbnail

1. Click "Upload thumbnail"
2. Select `thumbnail.png`

### Step 5: Publish

- Set to "Unlisted" or "Public"
- Schedule if needed
- Click "Publish"

## Customization

### Change Default Voice

Edit `.env`:
```env
# Available voices:
# 21m00Tcm4TlvDq8ikWAM - Rachel (warm, recommended for kids)
# AZnzlk1XvdvUBKukXrFf - Bella (bright)
# EXAVITQu4vr4xnSDxMaL - Premam (deep male)

ELEVEN_LABS_VOICE_ID=21m00Tcm4TlvDq8ikWAM
ELEVEN_LABS_VOICE_STABILITY=0.5      # 0=variable, 1=consistent
ELEVEN_LABS_VOICE_SIMILARITY=0.75    # 0-1, higher=more similar
```

### Change Video Resolution

Edit `config/settings.yaml`:
```yaml
video_rendering:
  resolution: "1280x720"    # YouTube standard
  fps: 30
  bitrate: "5000k"
```

### Change Image Provider

Edit `.env`:
```env
IMAGE_PROVIDER=unsplash    # unsplash, dalle, or local
```

Options:
- **unsplash**: Free, fast (recommended)
- **dalle**: High quality but expensive ($0.04 per image)
- **local**: Placeholder gradients (fallback)

### Adjust Story Duration

```bash
# Longer stories
python main.py generate --duration 10

# Short bedtime stories
python main.py generate --duration 3
```

## Troubleshooting

### "OPENAI_API_KEY not set"
```bash
# Check .env file
cat .env | grep OPENAI_API_KEY

# If empty:
nano .env
# Add: OPENAI_API_KEY=sk-...
```

### FFmpeg Error
```bash
# Install FFmpeg
sudo apt-get install ffmpeg     # Ubuntu/Debian
brew install ffmpeg             # macOS
choco install ffmpeg            # Windows (with Chocolatey)

# Verify
ffmpeg -version
```

### Out of Memory
- Use shorter duration: `--duration 3`
- Close other applications
- Increase system swap

### Slow Processing
- First run includes API initialization (~15 min)
- Subsequent runs should be ~5-10 min
- Check internet connection
- Parallel processing uses 3 workers (configurable in settings.yaml)

### Audio Issues
- Check ELEVEN_LABS_API_KEY is valid
- Verify account has credits
- Check internet connection

### Image Generation Failed
- Fallback uses Unsplash (requires internet)
- Unsplash may rate-limit free tier
- Try again later or use --debug to keep temp files

## Performance Tips

### Speed Up Processing
1. Use `--template nature` (simpler images)
2. Reduce `--duration 3`
3. Enable caching: Set `CACHE_ENABLED=true` in .env

### Save on API Costs
- DALL-E is expensive (~$0.04/image)
- Use Unsplash provider (free, included)
- Reuse stories: `--story-file <path>`

### Better Quality
- Use longer duration (more scenes, better pacing)
- Select fantasy template (more detailed)
- Set voice stability higher: `ELEVEN_LABS_VOICE_STABILITY=0.8`

## Advanced: Batch Processing

Create `batch.py`:
```python
from pathlib import Path
import subprocess

stories = [
    ("Uzaydaki Yıldız", "fantasy", 5),
    ("Ormanda Macera", "adventure", 5),
    ("Doğanın Sırrı", "nature", 4),
]

for title, template, duration in stories:
    cmd = [
        "python", "main.py", "generate",
        "--title", title,
        "--template", template,
        "--duration", str(duration),
        "--language", "tr"
    ]
    print(f"Generating: {title}...")
    subprocess.run(cmd)

print("All stories generated!")
```

Run:
```bash
python batch.py
```

## Advanced: Custom Prompts

Edit `src/story_generator.py` to customize:
- Story tone and style
- Content guidelines
- Character types
- Moral lessons

Example modification:
```python
def _build_prompt(self, title, duration_minutes, ...):
    # Add your custom guidelines here
    guidelines = """
    Additional rule: Always include Turkish cultural elements
    Include: Turkish folklore, nature, family values
    """
```

## Logging & Debugging

### View Logs
```bash
ls -la output/logs/
tail -f output/logs/bedtime-stories_*.log
```

### Debug Mode
```bash
python main.py generate --debug
# Keeps temporary files in output/temp/
```

### View Detailed Logs
```bash
# In .env:
LOG_LEVEL=DEBUG
LOG_FORMAT=json

# Then view
python main.py generate --title "Test"
```

## API Costs Estimate

| Component | Cost | Per Story |
|-----------|------|-----------|
| GPT-4 Story | $0.10 | 1 |
| Scene Analysis | $0.05 | 1 |
| DALL-E Images | $0.04 | × 4-6 scenes |
| ElevenLabs TTS | $0.001 | × pages |
| **Total** | | ~$0.50 |

💡 **Save Money**: Use Unsplash (free) instead of DALL-E

## Support & Issues

- GitHub Issues: Report bugs
- API Documentation:
  - OpenAI: https://platform.openai.com/docs
  - ElevenLabs: https://docs.elevenlabs.io
  - FFmpeg: https://ffmpeg.org/documentation.html

## License

MIT License - See LICENSE file

---

**🌙 Happy storytelling! Sleep tight!** 💤
