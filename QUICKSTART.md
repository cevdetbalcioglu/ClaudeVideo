# 🚀 Quick Start - 5 Minutes

## Installation (2 min)

```bash
# 1. Clone
git clone <repo>
cd bedtime-stories

# 2. Setup
python setup.py

# 3. Install packages
pip install -r requirements.txt
```

## Configuration (1 min)

```bash
# 1. Edit .env
nano .env

# 2. Add your API keys:
# OPENAI_API_KEY=sk-...
# ELEVEN_LABS_API_KEY=...

# 3. Save (Ctrl+O, Enter, Ctrl+X in nano)
```

## Create Your First Video (2 min)

### Option A: Interactive (Easiest)
```bash
python main.py interactive
```
Just answer the questions!

### Option B: Command Line
```bash
python main.py generate --title "Uzaydaki Küçük Yıldız" --duration 5
```

### Option C: Even Simpler
```bash
python main.py generate
# Auto-generates title, duration 5 min, Turkish
```

## Done! 🎉

Your video is ready at:
```
output/videos/20240615_story_title/final_video.mp4
```

### Upload to YouTube
1. Go to https://www.youtube.com/studio
2. Click "Upload"
3. Drag the MP4 file
4. Fill in title & description (copy from metadata.json)
5. Upload thumbnail.png
6. Publish!

---

## Common Commands

```bash
# Generate specific story
python main.py generate --title "My Story" --duration 5

# Different language (English)
python main.py generate --language en

# Different style
python main.py generate --template adventure
python main.py generate --template nature

# Setup wizard
python main.py setup

# View configuration
python main.py config
```

## Troubleshooting

### "API key not set"
Edit `.env` and add your keys. Don't have keys?
- OpenAI: https://platform.openai.com/api-keys
- ElevenLabs: https://elevenlabs.io/sign-up

### "FFmpeg not found"
```bash
sudo apt-get install ffmpeg    # Ubuntu/Debian
brew install ffmpeg             # macOS
```

### "Out of memory"
Use shorter duration:
```bash
python main.py generate --duration 3
```

### "Generation taking too long"
First run: ~15-20 minutes (normal)
Subsequent: ~5-10 minutes

---

## Next Steps

📖 Full guide: See [USAGE.md](USAGE.md)
🎨 Customize: Edit `config/settings.yaml`
🎬 Batch mode: Create multiple videos
📊 Monitor: Check `output/logs/`

---

**Ready to create bedtime magic? 🌙✨**
