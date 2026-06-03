"""
Main pipeline orchestrator.
Coordinates story generation, scene processing, TTS, image generation, and video rendering.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

from utils import (
    get_logger, Paths, timer, save_json, load_json,
    slugify, get_timestamp, get_date_str
)

from story_generator import StoryGenerator, Story
from scene_processor import SceneProcessor, Scene
from image_generator import ImageGenerator
from tts_processor import ElevenLabsTTS
from video_renderer import VideoRenderer
from subtitle_generator import SubtitleGenerator
from thumbnail_generator import ThumbnailGenerator

logger = get_logger(__name__)

class VideoPipeline:
    """Main orchestrator for the complete pipeline."""
    
    def __init__(self):
        # Initialize all components
        self.story_generator = StoryGenerator()
        self.scene_processor = SceneProcessor()
        self.image_generator = ImageGenerator(provider="unsplash")
        self.tts_processor = ElevenLabsTTS()
        self.video_renderer = VideoRenderer()
        self.subtitle_generator = SubtitleGenerator()
        self.thumbnail_generator = ThumbnailGenerator()
    
    @timer
    def create_video(
        self,
        title: Optional[str] = None,
        duration_minutes: int = 5,
        template: str = "fantasy",
        language: str = "tr",
        skip_story_gen: bool = False,
        story_file: Optional[Path] = None,
        output_dir: Optional[Path] = None
    ) -> Path:
        """
        Create complete bedtime story video.
        
        Args:
            title: Story title (auto-generated if None)
            duration_minutes: Target duration
            template: Story template
            language: Story language
            skip_story_gen: Skip story generation (use existing)
            story_file: Path to existing story JSON
            output_dir: Output directory (default: output/videos/story_id/)
        
        Returns:
            Path to final video file
        """
        
        logger.info(f"=== Starting Video Pipeline ===")
        logger.info(f"Title: {title}")
        logger.info(f"Duration: {duration_minutes} min")
        logger.info(f"Language: {language}")
        
        # Determine output directory
        if title:
            story_id = f"{get_date_str()}_{slugify(title)}"
        else:
            story_id = f"{get_timestamp()}_story"
        
        if output_dir is None:
            output_dir = Paths.get_story_dir(story_id)
        else:
            output_dir = Path(output_dir) / story_id
        
        logger.info(f"Output: {output_dir}")
        
        # Step 1: Story Generation
        if skip_story_gen and story_file:
            logger.info("Step 1: Loading existing story...")
            story = StoryGenerator.load_story(story_file)
        else:
            logger.info("Step 1: Generating story...")
            story = self.story_generator.generate(
                title=title,
                duration_minutes=duration_minutes,
                template=template,
                language=language
            )
            self.story_generator.save_story(story, output_dir)
        
        # Step 2: Scene Processing
        logger.info("Step 2: Processing scenes...")
        scenes = self.scene_processor.process_story(
            story_text=story.content,
            title=story.title,
            target_duration_minutes=duration_minutes,
            language=language
        )
        scenes = self.scene_processor.generate_image_prompts(scenes, language)
        self.scene_processor.save_scenes(scenes, output_dir)
        
        # Step 3: Image Generation
        logger.info("Step 3: Generating images...")
        images_dir = output_dir / "images"
        image_list = self.image_generator.generate_for_scenes(scenes, images_dir)
        
        # Create image dict for video renderer
        images_dict = {
            img.scene_number: img.image_path
            for img in image_list
        }
        
        self.image_generator.save_image_manifest(image_list, output_dir)
        
        # Step 4: Text-to-Speech
        logger.info("Step 4: Generating audio...")
        audio_dir = output_dir / "audio"
        audio_segments = self.tts_processor.process_scenes(scenes, audio_dir)
        
        # Step 5: Subtitle Generation
        logger.info("Step 5: Generating subtitles...")
        subtitle_path = self.subtitle_generator.generate_from_scenes(
            scenes, audio_segments, output_dir
        )
        
        # Step 6: Video Rendering
        logger.info("Step 6: Rendering video...")
        video_dir = output_dir / "video"
        video_dir.mkdir(parents=True, exist_ok=True)
        
        video_path = self._render_video_from_scenes(
            scenes=scenes,
            images=images_dict,
            audio_segments=audio_segments,
            subtitle_path=subtitle_path,
            output_dir=video_dir,
            title=story.title
        )
        
        # Step 7: Thumbnail Generation
        logger.info("Step 7: Generating thumbnail...")
        thumbnail_path = self.thumbnail_generator.generate_simple(
            title=story.title,
            output_path=output_dir / "thumbnail.png"
        )
        
        # Step 8: Metadata and Summary
        logger.info("Step 8: Creating metadata...")
        self._save_metadata(
            story=story,
            scenes=scenes,
            video_path=video_path,
            thumbnail_path=thumbnail_path,
            subtitle_path=subtitle_path,
            output_dir=output_dir
        )
        
        # Cleanup temp files if needed
        logger.info("Step 9: Cleanup...")
        self._cleanup_temp_files(output_dir)
        
        logger.info(f"=== Pipeline Complete ===")
        logger.info(f"Video: {video_path}")
        logger.info(f"Size: {self._get_file_size(video_path)}")
        
        return video_path
    
    def _render_video_from_scenes(
        self,
        scenes: List[Scene],
        images: Dict[int, Path],
        audio_segments,
        subtitle_path: Optional[Path],
        output_dir: Path,
        title: str
    ) -> Path:
        """Render video from individual scenes."""
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # For simplicity, render each scene separately, then merge
        # This is more reliable than complex filter graphs
        
        scene_videos = []
        
        for scene, audio_seg in zip(scenes, audio_segments):
            logger.info(f"Rendering scene {scene.number}/{len(scenes)}")
            
            # Get image for this scene
            image_path = images.get(scene.number)
            if not image_path:
                logger.warning(f"No image for scene {scene.number}, skipping")
                continue
            
            # Render scene video
            scene_video = output_dir / f"scene_{scene.number:02d}.mp4"
            
            self.video_renderer.simple_render(
                image_path=image_path,
                audio_path=audio_seg.audio_path,
                output_path=scene_video,
                duration=scene.duration_seconds
            )
            
            scene_videos.append(scene_video)
        
        # Merge all scene videos
        if len(scene_videos) > 1:
            logger.info("Merging scene videos...")
            final_video = output_dir / "final_video_raw.mp4"
            self.video_renderer.merge_video_parts(scene_videos, final_video)
        else:
            final_video = scene_videos[0]
        
        # Add subtitles
        final_output = output_dir / "final_video.mp4"
        
        if subtitle_path and subtitle_path.exists():
            logger.info("Adding subtitles...")
            self.video_renderer.add_subtitles(
                video_path=final_video,
                subtitle_path=subtitle_path,
                output_path=final_output
            )
        else:
            # Just copy
            import shutil
            shutil.copy(final_video, final_output)
        
        return final_output
    
    def _save_metadata(
        self,
        story: Story,
        scenes: List[Scene],
        video_path: Path,
        thumbnail_path: Path,
        subtitle_path: Path,
        output_dir: Path
    ) -> None:
        """Save project metadata."""
        
        metadata = {
            "story": {
                "id": story.id,
                "title": story.title,
                "duration_minutes": story.duration_minutes,
                "language": story.language,
                "moral": story.moral,
                "template": story.template,
                "generated_at": story.generated_at
            },
            "video": {
                "path": str(video_path.relative_to(Paths.ROOT)),
                "size": video_path.stat().st_size if video_path.exists() else 0
            },
            "thumbnail": {
                "path": str(thumbnail_path.relative_to(Paths.ROOT))
            },
            "subtitles": {
                "path": str(subtitle_path.relative_to(Paths.ROOT))
            },
            "scenes": {
                "total": len(scenes),
                "duration_total": sum(s.duration_seconds for s in scenes)
            },
            "youtube": {
                "title": self._generate_youtube_title(story.title),
                "description": self._generate_youtube_description(story),
                "tags": self._generate_youtube_tags(story),
                "category": "22",  # People & Blogs
                "made_for_kids": True,
                "language": "tr" if story.language == "tr" else "en"
            }
        }
        
        save_json(metadata, output_dir / "metadata.json")
        logger.info("Metadata saved")
    
    @staticmethod
    def _generate_youtube_title(story_title: str) -> str:
        """Generate YouTube-optimized title."""
        return f"🌙 {story_title} | Bedtime Story for Kids"
    
    @staticmethod
    def _generate_youtube_description(story: Story) -> str:
        """Generate YouTube description."""
        return f"""
🌙 {story.title}

A gentle bedtime story for children aged {story.age_group}.

📖 Story Moral: {story.moral}

🎨 This soothing animation is perfect for:
✓ Bedtime routines
✓ Relaxation and meditation
✓ Language learning
✓ Imagination development

📺 Recommended for children 0-6 years old.

Sleep tight and sweet dreams! 💤

#BedtimeStories #KidsStories #SleepStories #Children #Lullaby
"""
    
    @staticmethod
    def _generate_youtube_tags(story: Story) -> List[str]:
        """Generate YouTube tags."""
        base_tags = [
            "bedtime stories",
            "kids stories",
            "sleep stories",
            "children",
            "lullaby",
            "kids animations"
        ]
        
        template_tags = {
            "fantasy": ["fairy tale", "magic"],
            "adventure": ["adventure", "exploration"],
            "nature": ["nature", "animals"],
            "educational": ["learning", "educational"]
        }
        
        tags = base_tags + template_tags.get(story.template, [])
        
        if story.language == "tr":
            tags.extend(["türkçe", "çocuk hikayesi"])
        
        return tags[:30]  # YouTube max 30 tags
    
    @staticmethod
    def _cleanup_temp_files(output_dir: Path) -> None:
        """Clean up intermediate files."""
        # Keep: story.json, scenes.json, images/, audio/, subtitles.srt, video/, thumbnail.png, metadata.json
        # Delete: video/scene_*.mp4, video/*_raw.mp4
        
        video_dir = output_dir / "video"
        if video_dir.exists():
            for f in video_dir.glob("scene_*.mp4"):
                try:
                    f.unlink()
                except:
                    pass
            for f in video_dir.glob("*_raw.mp4"):
                try:
                    f.unlink()
                except:
                    pass
    
    @staticmethod
    def _get_file_size(filepath: Path) -> str:
        """Get human-readable file size."""
        size = filepath.stat().st_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} TB"

def main():
    """Test pipeline."""
    
    Paths.ensure_dirs()
    
    pipeline = VideoPipeline()
    
    # Create video
    video_path = pipeline.create_video(
        title="Uzaydaki Küçük Yıldız",
        duration_minutes=5,
        template="fantasy",
        language="tr"
    )
    
    print(f"\n✅ Video created: {video_path}")

if __name__ == "__main__":
    main()
