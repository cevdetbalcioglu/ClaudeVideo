# 🏗️ System Architecture

## Overview

```
┌─────────────────────────────────────────────────────┐
│         CLI Interface (main.py)                      │
│  Interactive, batch, and command-line entry points  │
└────────────────────┬────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────┐
│        Pipeline Orchestrator (pipeline.py)          │
│   Coordinates all modules and manages workflow      │
└────────┬───────────┬──────────┬──────────┬──────────┘
         │           │          │          │
    ┌────▼──┐  ┌────▼──┐  ┌───▼───┐  ┌──▼──┐
    │ Story │  │ Scene │  │ Image │  │ TTS │
    │ Gen   │  │ Proc  │  │ Gen   │  │     │
    └────┬──┘  └────┬──┘  └───┬───┘  └──┬──┘
         │           │          │        │
    ┌────▼─────────────────────▼────────▼──┐
    │     Video Renderer (FFmpeg)           │
    └────┬───────────────────────────────┬──┘
         │                               │
    ┌────▼──┐              ┌────────────▼──┐
    │Subtitles           │Thumbnail Gen   │
    │Generator            │                │
    └────────┘            └────────────────┘
         │                       │
         └───────────┬───────────┘
                     │
         ┌───────────▼─────────┐
         │  Final Video + Assets │
         │  Ready for YouTube    │
         └───────────────────────┘
```

## Module Architecture

### 1. **Story Generator** (`story_generator.py`)

**Purpose**: Create age-appropriate bedtime stories using GPT-4

**Components**:
- OpenAI API integration
- Turkish + English support
- Template system (fantasy, adventure, nature, educational)
- Moral extraction

**Process**:
1. Build creative prompt with guidelines
2. Call GPT-4-turbo
3. Extract story moral
4. Save to JSON

**Input**: Title, duration, template, language
**Output**: Story object with content, metadata

**Cost**: ~$0.10 per story

---

### 2. **Scene Processor** (`scene_processor.py`)

**Purpose**: Break stories into visual scenes with timing

**Features**:
- Intelligent scene extraction using GPT-4
- Automatic timing distribution
- Image prompt generation
- Fallback paragraph-based extraction

**Process**:
1. Send story to GPT-4 for scene identification
2. Parse JSON response
3. Distribute timing based on dialog length
4. Generate image prompts for each scene

**Scene Object**:
```json
{
  "number": 1,
  "title": "Scene Title",
  "dialog": "Narration text",
  "visual_description": "What to show",
  "duration_seconds": 5.5,
  "characters": ["Char1"],
  "mood": "gentle",
  "image_prompts": ["..."]
}
```

**Cost**: ~$0.05 per story

---

### 3. **Image Generator** (`image_generator.py`)

**Purpose**: Create visual assets for each scene

**Providers**:
1. **Unsplash** (Free) - Recommended
   - Fast, no cost
   - Curated free stock images
   - Rate limits: ~50 requests/hour

2. **DALL-E** (Paid) - High quality
   - AI-generated images
   - Cost: $0.04 per image
   - Better quality, slower

3. **Local** (Free) - Fallback
   - Gradient backgrounds
   - Text overlays
   - Used if APIs fail

**Process**:
1. Convert scene description to search query
2. Call selected provider
3. Resize to 1280x720
4. Save as PNG

**Cost**: Free (Unsplash) or $0.24-0.36 per story (DALL-E)

---

### 4. **Text-to-Speech** (`tts_processor.py`)

**Purpose**: Convert dialog to natural speech using ElevenLabs

**Voice Settings**:
- Voice: Rachel (default, warm for kids)
- Stability: 0.5 (balanced)
- Similarity: 0.75 (natural)

**Process**:
1. Split dialog into chunks (max 500 chars)
2. Call ElevenLabs API for each chunk
3. Combine with small pauses
4. Get audio duration

**Settings**:
- Format: MP3, 128 kbps
- Language: Turkish/English
- Speech rate: 0.9x (slower for kids)

**Cost**: ~$0.001 per story (very cheap)

---

### 5. **Subtitle Generator** (`subtitle_generator.py`)

**Purpose**: Create SRT subtitle files

**Process**:
1. Extract dialog from scenes
2. Split into lines (max 42 chars/line)
3. Calculate timing from audio duration
4. Generate SRT format

**Output**:
```
1
00:00:00,000 --> 00:00:05,500
First subtitle line here

2
00:00:05,500 --> 00:00:10,000
Second subtitle line here
```

**Cost**: Free (local processing)

---

### 6. **Thumbnail Generator** (`thumbnail_generator.py`)

**Purpose**: Create YouTube-optimized thumbnails

**Specs**:
- Size: 1280x720 (standard)
- Format: PNG
- Quality: Optimized for YouTube

**Features**:
- Base image enhancement
- Text overlay with shadow
- Border effects
- Color gradients

**Process**:
1. Load scene image
2. Enhance (brightness, saturation)
3. Add overlay for text readability
4. Draw title with shadow
5. Save as PNG

**Cost**: Free (local processing)

---

### 7. **Video Renderer** (`video_renderer.py`)

**Purpose**: Combine images and audio into MP4 video using FFmpeg

**Process**:
1. Create video from each image + corresponding audio
2. Merge all scene videos
3. Add subtitles (hardcoded)
4. Add metadata

**FFmpeg Settings**:
- Codec: H.264
- Resolution: 1280x720
- FPS: 30
- Bitrate: 5000k
- Audio: AAC, 128k

**Effects**:
- Ken Burns effect (subtle zoom)
- Smooth transitions
- Audio synchronization

**Cost**: Free (FFmpeg is open-source)

---

## Data Flow

```
Story
  │
  ├─→ Story Generator
  │   └─→ story.json
  │
  ├─→ Scene Processor
  │   ├─→ scenes.json
  │   └─→ Generate Image Prompts
  │
  ├─→ Image Generator
  │   ├─→ scene_01.png, scene_02.png, ...
  │   └─→ image_manifest.json
  │
  ├─→ TTS Processor
  │   ├─→ scene_01_audio.mp3, scene_02_audio.mp3, ...
  │   └─→ Audio timing data
  │
  ├─→ Subtitle Generator
  │   └─→ subtitles.srt
  │
  ├─→ Video Renderer
  │   └─→ final_video.mp4
  │
  ├─→ Thumbnail Generator
  │   └─→ thumbnail.png
  │
  └─→ Metadata Generator
      └─→ metadata.json
```

## Caching Strategy

**Caching Levels**:
1. Story (24 hours) - Reuse story.json if not changed
2. Images (24 hours) - Reuse generated images
3. Audio (24 hours) - Reuse generated audio
4. Responses - API responses cached

**Benefits**:
- Reduce API costs
- Speed up development
- Offline support

## Error Handling

**Retry Logic**:
- API calls: 3 retries with exponential backoff
- Initial delay: 1-2 seconds
- Backoff factor: 2x

**Fallbacks**:
- DALL-E → Unsplash → Local gradients
- Missing image → Placeholder created
- TTS failure → Use cached version
- Missing scene → Skip gracefully

## Performance

**Timeline** (5-minute story):
- Story generation: 2-3 min
- Scene processing: 1 min
- Image generation: 3-5 min (depends on provider)
- TTS: 3-5 min (API calls)
- Video rendering: 5-10 min (FFmpeg)
- **Total**: 15-30 min (first run), 5-10 min (cached)

**Optimization**:
- Parallel TTS for multiple scenes
- Async image downloads
- FFmpeg hardware acceleration (GPU optional)
- Caching enabled by default

## Scalability

### Single Machine
- Processes videos sequentially
- Max ~2-3 videos per hour
- Configurable worker pool

### Batch Processing
```python
# Process 10 stories overnight
for story_title in stories:
    create_video(story_title)  # ~20 min each
```

### Distributed (Future)
- Queue system (Celery/RQ)
- Worker instances for TTS/rendering
- Shared storage for assets

## Cost Analysis

**Per Video (~5 minutes)**:
- Story generation: $0.10
- Scene analysis: $0.05
- Images (Unsplash): $0.00 (Free)
- Images (DALL-E): $0.24-0.36
- TTS: $0.001
- Video rendering: $0.00
- **Total (Unsplash)**: ~$0.15
- **Total (DALL-E)**: ~$0.39

**Monthly (25 videos)**:
- Unsplash: ~$3.75
- DALL-E: ~$10

## Security Considerations

**API Keys**:
- Stored in `.env` (not in git)
- Passed as environment variables
- Never logged

**Data Privacy**:
- Stories stored locally
- Option to delete after processing
- No cloud backup by default

## Extensibility

**Add New Templates**:
```yaml
# config/settings.yaml
story_generation:
  templates:
    custom:
      prefix: "Your prefix..."
      elements: ["element1", "element2"]
```

**Add New Image Provider**:
```python
# image_generator.py
class ImageGenerator:
    def _generate_custom_provider(self, prompt, ...):
        # Implement your provider
        pass
```

**Add New Voice**:
```env
ELEVEN_LABS_VOICE_ID=new_voice_id
ELEVEN_LABS_VOICE_STABILITY=0.6
```

## Monitoring & Debugging

**Logging**:
- Structured logging to files
- Log levels: DEBUG, INFO, WARNING, ERROR
- Rotation: 500 MB per file

**Metrics**:
- Duration per step
- API call counts
- Cache hit rate
- Error rates

**Debug Mode**:
- `--debug` flag keeps temp files
- Detailed FFmpeg output
- JSON response logging

---

**Next**: See [USAGE.md](USAGE.md) for operation guide
