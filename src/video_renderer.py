"""
Video rendering using FFmpeg.
Combines images, audio, and subtitles into final MP4 video.
"""

import subprocess
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from utils import get_logger, timer, Config

logger = get_logger(__name__)

class VideoRenderer:
    """Render videos using FFmpeg."""
    
    # Video settings
    FPS = 30
    RESOLUTION = "1280x720"
    BITRATE = "5000k"
    CODEC = "libx264"
    PRESET = "medium"  # fast, medium, slow
    
    # Audio settings
    AUDIO_CODEC = "aac"
    AUDIO_BITRATE = "128k"
    
    def __init__(self):
        self.config = Config()
        self._verify_ffmpeg()
    
    @staticmethod
    def _verify_ffmpeg() -> bool:
        """Verify FFmpeg is installed."""
        try:
            result = subprocess.run(
                ['ffmpeg', '-version'],
                capture_output=True,
                timeout=5
            )
            if result.returncode == 0:
                logger.info("FFmpeg verified")
                return True
        except FileNotFoundError:
            logger.error("FFmpeg not found. Install with: apt-get install ffmpeg")
            return False
    
    @timer
    def render_video(
        self,
        scenes,
        images: Dict[int, Path],
        audio_segments,
        output_path: Path,
        subtitle_path: Optional[Path] = None,
        title: str = "Bedtime Story"
    ) -> Path:
        """
        Render complete video from scenes, images, and audio.
        
        Args:
            scenes: List of Scene objects
            images: Dict mapping scene number to image path
            audio_segments: List of AudioSegment objects
            output_path: Where to save video
            subtitle_path: Optional SRT subtitle file
            title: Video title for metadata
        
        Returns:
            Path to rendered video
        """
        
        logger.info(f"Rendering video: {title}")
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create FFmpeg filter complex
        filter_complex = self._build_filter_complex(
            scenes=scenes,
            images=images,
            audio_segments=audio_segments
        )
        
        # Build FFmpeg command
        cmd = self._build_ffmpeg_command(
            scenes=scenes,
            images=images,
            audio_segments=audio_segments,
            filter_complex=filter_complex,
            output_path=output_path,
            subtitle_path=subtitle_path,
            title=title
        )
        
        logger.debug(f"FFmpeg command: {' '.join(cmd)}")
        
        # Run FFmpeg
        try:
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
                timeout=3600  # 1 hour max
            )
            logger.info(f"Video rendered: {output_path}")
            return output_path
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg error: {e.stderr}")
            raise
        except subprocess.TimeoutExpired:
            logger.error("FFmpeg timeout - rendering took too long")
            raise
    
    def _build_filter_complex(
        self,
        scenes,
        images: Dict[int, Path],
        audio_segments
    ) -> str:
        """Build FFmpeg filter complex for video composition."""
        
        filters = []
        
        # For each scene, create video from image
        for scene_idx, scene in enumerate(scenes):
            scene_num = scene.number
            image_path = images.get(scene_num)
            
            if not image_path:
                logger.warning(f"No image for scene {scene_num}")
                continue
            
            # Pad image with black borders if needed
            # Create video from image with ken burns effect (subtle zoom)
            duration = scene.duration_seconds
            
            filter_str = f"""
            [img_{scene_num}]scale={self.RESOLUTION}:force_original_aspect_ratio=decrease,
            pad={self.RESOLUTION}:(ow-iw)/2:(oh-ih)/2:black,
            zoompan=z='min(zoom+0.0015,1.5)':d={int(duration * self.FPS)}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'[v_{scene_num}]
            """
            filters.append(filter_str)
        
        # Concat all video streams
        concat_str = ""
        for scene_idx, scene in enumerate(scenes):
            concat_str += f"[v_{scene.number}]"
        
        concat_str += f"concat=n={len(scenes)}:v=1:a=0[v_final]"
        filters.append(concat_str)
        
        return ";".join(filters)
    
    def _build_ffmpeg_command(
        self,
        scenes,
        images: Dict[int, Path],
        audio_segments,
        filter_complex: str,
        output_path: Path,
        subtitle_path: Optional[Path],
        title: str
    ) -> List[str]:
        """Build complete FFmpeg command."""
        
        cmd = ['ffmpeg', '-y']  # Overwrite output
        
        # Input: images
        for scene_num, image_path in images.items():
            cmd.extend(['-i', str(image_path)])
        
        # Input: audio files
        for audio_seg in audio_segments:
            cmd.extend(['-i', str(audio_seg.audio_path)])
        
        # Input: subtitles (if provided)
        if subtitle_path and subtitle_path.exists():
            cmd.extend(['-i', str(subtitle_path)])
        
        # Filter complex
        cmd.extend(['-filter_complex', filter_complex])
        
        # Map streams
        cmd.extend(['-map', '[v_final]'])  # Video stream
        # TODO: Proper audio mapping
        
        # Video codec settings
        cmd.extend([
            '-c:v', self.CODEC,
            '-preset', self.PRESET,
            '-b:v', self.BITRATE,
            '-r', str(self.FPS)
        ])
        
        # Audio codec settings
        cmd.extend([
            '-c:a', self.AUDIO_CODEC,
            '-b:a', self.AUDIO_BITRATE
        ])
        
        # Metadata
        cmd.extend([
            '-metadata', f'title={title}',
            '-metadata', 'description=Bedtime story for children'
        ])
        
        # Subtitles (if provided)
        if subtitle_path and subtitle_path.exists():
            cmd.extend(['-c:s', 'mov_text'])
        
        # Output
        cmd.append(str(output_path))
        
        return cmd
    
    @staticmethod
    def simple_render(
        image_path: Path,
        audio_path: Path,
        output_path: Path,
        duration: float,
        subtitle_path: Optional[Path] = None
    ) -> Path:
        """
        Simple video rendering: single image + audio.
        Better for testing and simple cases.
        """
        
        logger.info(f"Rendering simple video: {output_path}")
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # FFmpeg command for single image + audio
        cmd = [
            'ffmpeg', '-y',
            '-loop', '1',
            '-i', str(image_path),
            '-i', str(audio_path),
            '-c:v', 'libx264',
            '-preset', 'medium',
            '-b:v', '5000k',
            '-r', '30',
            '-c:a', 'aac',
            '-b:a', '128k',
            '-shortest'
        ]
        
        # Add subtitles if provided
        if subtitle_path and subtitle_path.exists():
            cmd.extend([
                '-i', str(subtitle_path),
                '-c:s', 'mov_text'
            ])
        
        cmd.append(str(output_path))
        
        logger.debug(f"Command: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                timeout=600
            )
            logger.info(f"Video rendered: {output_path}")
            return output_path
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg error: {e.stderr.decode()}")
            raise
    
    @staticmethod
    def merge_video_parts(
        video_parts: List[Path],
        output_path: Path
    ) -> Path:
        """Merge multiple video files."""
        
        logger.info(f"Merging {len(video_parts)} video parts")
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create concat file
        concat_file = output_path.parent / "concat.txt"
        with open(concat_file, 'w') as f:
            for part in video_parts:
                f.write(f"file '{part.absolute()}'\n")
        
        # FFmpeg concat command
        cmd = [
            'ffmpeg', '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', str(concat_file),
            '-c', 'copy',
            str(output_path)
        ]
        
        try:
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                timeout=600
            )
            concat_file.unlink()  # Clean up
            logger.info(f"Videos merged: {output_path}")
            return output_path
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg merge error: {e.stderr.decode()}")
            raise
    
    @staticmethod
    def add_subtitles(
        video_path: Path,
        subtitle_path: Path,
        output_path: Path
    ) -> Path:
        """Add subtitles to existing video."""
        
        logger.info(f"Adding subtitles to: {video_path}")
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        cmd = [
            'ffmpeg', '-y',
            '-i', str(video_path),
            '-i', str(subtitle_path),
            '-c:v', 'copy',
            '-c:a', 'copy',
            '-c:s', 'mov_text',
            str(output_path)
        ]
        
        try:
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                timeout=600
            )
            logger.info(f"Subtitles added: {output_path}")
            return output_path
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg subtitle error: {e.stderr.decode()}")
            raise
    
    @staticmethod
    def get_video_info(video_path: Path) -> Dict[str, Any]:
        """Get video information using ffprobe."""
        
        cmd = [
            'ffprobe', '-v', 'quiet',
            '-print_format', 'json',
            '-show_format', '-show_streams',
            str(video_path)
        ]
        
        try:
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
                timeout=30
            )
            return json.loads(result.stdout)
        except subprocess.CalledProcessError as e:
            logger.error(f"ffprobe error: {e.stderr}")
            return {}

def main():
    """Test video rendering."""
    
    logger.info("Video Renderer Test")
    VideoRenderer._verify_ffmpeg()

if __name__ == "__main__":
    main()
