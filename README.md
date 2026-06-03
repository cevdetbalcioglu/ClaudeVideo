# 🌙 AI Bedtime Stories - YouTube Automation Pipeline

**Production-grade AI video automation sistemi 0-6 yaş çocuklar için.**

Tek komutla:
- 📖 Hikaye generate
- 🎨 Sahnelere böl
- 🖼️ Görseller oluştur
- 🎙️ Seslendir (ElevenLabs)
- 🎬 Video render (FFmpeg)
- 📝 Altyazı oluştur
- 🎞️ Thumbnail oluştur
- ✅ YouTube upload-ready export

## 🚀 Quick Start

```bash
# 1. Repo clone ve setup
git clone <repo>
cd bedtime-stories

# 2. Environment setup
python setup.py

# 3. API keys ekle
nano .env

# 4. Tek komutla video üret
python main.py --title "Uzaydaki Küçük Yıldız" --duration 5

# 5. Çıktı
output/
├── videos/
│   └── 20240615_uzaydaki_kucuk_yildiz/
│       ├── final_video.mp4
│       ├── final_video.srt
│       ├── thumbnail.png
│       └── metadata.json
```

## 📁 Klasör Yapısı

```
bedtime-stories/
├── config/
│   ├── settings.yaml          # Global configuration
│   └── story_templates.json   # Story generation templates
├── src/
│   ├── __init__.py
│   ├── story_generator.py     # OpenAI + creative prompts
│   ├── scene_processor.py     # Scene breakdown & structuring
│   ├── image_generator.py     # DALL-E image prompts
│   ├── tts_processor.py       # ElevenLabs text-to-speech
│   ├── video_renderer.py      # FFmpeg orchestration
│   ├── subtitle_generator.py  # SRT generation
│   ├── thumbnail_generator.py # PIL-based thumbnail
│   ├── utils.py              # Helpers (logging, paths, etc)
│   └── pipeline.py           # Main orchestrator
├── templates/
│   ├── story_prompt.txt
│   └── ffmpeg_filter.txt
├── output/
│   ├── videos/               # Final videos
│   ├── assets/               # Generated images & audio
│   ├── temp/                 # Working files (cleanup after)
│   └── logs/                 # Execution logs
├── requirements.txt
├── .env.example
├── setup.py
├── main.py                   # CLI entry point
└── README.md
```

## 🔑 API Keys Required

```
OPENAI_API_KEY=sk-...
ELEVEN_LABS_API_KEY=...
OPENAI_MODEL=gpt-4-turbo
ELEVEN_LABS_VOICE_ID=21m00Tcm4TlvDq8ikWAM  # Rachel (soft voice for kids)
```

## 🎯 Usage Examples

```bash
# Default (Turkish, 5 min story)
python main.py

# Custom title
python main.py --title "Ayın Arkadaşı"

# Custom duration
python main.py --duration 7 --title "Büyük Ormanda Macera"

# Skip generation, use existing story
python main.py --story story.json

# Debug mode (keep temp files)
python main.py --debug

# Dry run (no API calls)
python main.py --dry-run
```

## 📊 Pipeline Flow

```
[Story Generation] 
    ↓
[Scene Breakdown] 
    ↓
[Image Prompts] → [DALL-E/Unsplash]
    ↓
[Scene Structuring] → [Text + Image + Duration]
    ↓
[TTS Generation] → [ElevenLabs API] → [Audio Files]
    ↓
[Video Rendering] → [FFmpeg] → [Scene Videos]
    ↓
[Subtitle Generation] → [SRT Files]
    ↓
[Thumbnail Generation] → [PNG]
    ↓
[Final Assembly] → [MP4 + SRT + Metadata]
    ↓
[Output Directory] → Ready for YouTube
```

## 🛠️ Architecture

- **Modular**: Her adım bağımsız
- **Resumable**: Pipeline fail ise kaldığı yerden devam et
- **Cacheable**: Generated assets cache'lenir
- **Loggable**: Detailed execution logs
- **Testable**: Unit test friendly

## ⚙️ Requirements

- Python 3.9+
- FFmpeg 4.4+
- 8GB RAM minimum
- API keys (OpenAI + ElevenLabs)
- ~2-3 dakika/video işlem süresi

## 📝 License

MIT
# ClaudeVideo
