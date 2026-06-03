"""
Text-to-Speech processor using ElevenLabs API.
Converts scene dialog to audio with child-appropriate voice settings.
"""

import os
from pathlib import Path
from typing import List, Optional, Tuple
import requests
from dotenv import load_dotenv
from dataclasses import dataclass
from utils import (
    get_logger, timer, retry, Paths, 
    Config, seconds_to_timecode
)
from scene_processor import Scene

load_dotenv()
logger = get_logger(__name__)

@dataclass
class AudioSegment:
    """Audio segment with metadata."""
    scene_number: int
    audio_path: Path
    duration: float
    text: str
    start_time: float
    end_time: float

class ElevenLabsTTS:
    """Text-to-Speech using ElevenLabs."""
    
    def __init__(self):
        self.api_key = os.getenv("ELEVEN_LABS_API_KEY")
        self.voice_id = os.getenv(
            "ELEVEN_LABS_VOICE_ID", 
            "21m00Tcm4TlvDq8ikWAM"  # Rachel - soft, warm voice
        )
        self.api_url = "https://api.elevenlabs.io/v1"
        self.config = Config()
        
        # Voice settings (optimized for kids)
        self.stability = float(os.getenv("ELEVEN_LABS_VOICE_STABILITY", "0.5"))
        self.similarity = float(os.getenv("ELEVEN_LABS_VOICE_SIMILARITY", "0.75"))
        
        # Check API key
        if not self.api_key:
            raise ValueError("ELEVEN_LABS_API_KEY not set in environment")
    
    @timer
    def process_scenes(
        self,
        scenes: List[Scene],
        output_dir: Path
    ) -> List[AudioSegment]:
        """
        Convert all scene dialogs to audio.
        
        Args:
            scenes: List of Scene objects
            output_dir: Directory to save audio files
        
        Returns:
            List of AudioSegment objects
        """
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        audio_segments = []
        
        for scene in scenes:
            logger.info(f"Processing TTS for scene {scene.number}: {scene.title}")
            
            # Split long text into chunks
            chunks = self._chunk_text(scene.dialog, max_chars=500)
            
            audio_paths = []
            total_duration = 0
            
            for i, chunk in enumerate(chunks):
                # Generate audio
                audio_path = self._generate_audio(
                    text=chunk,
                    scene_num=scene.number,
                    chunk_num=i,
                    output_dir=output_dir
                )
                
                # Get audio duration
                duration = self._get_audio_duration(audio_path)
                total_duration += duration
                audio_paths.append(audio_path)
            
            # Combine audio chunks if multiple
            if len(audio_paths) > 1:
                final_audio = self._combine_audio(
                    audio_paths=audio_paths,
                    output_path=output_dir / f"scene_{scene.number:02d}_audio.mp3"
                )
            else:
                final_audio = audio_paths[0]
            
            # Create audio segment
            segment = AudioSegment(
                scene_number=scene.number,
                audio_path=final_audio,
                duration=total_duration,
                text=scene.dialog,
                start_time=scene.start_time,
                end_time=scene.end_time
            )
            
            audio_segments.append(segment)
            logger.info(f"Scene {scene.number} audio: {total_duration:.2f}s")
        
        return audio_segments
    
    @retry(max_attempts=3, delay=2.0)
    def _generate_audio(
        self,
        text: str,
        scene_num: int,
        chunk_num: int,
        output_dir: Path
    ) -> Path:
        """Generate audio for a text chunk."""
        
        output_path = output_dir / f"scene_{scene_num:02d}_chunk_{chunk_num}.mp3"
        
        # Skip if already exists
        if output_path.exists():
            logger.info(f"Audio already exists: {output_path}")
            return output_path
        
        logger.debug(f"Generating audio for scene {scene_num}, chunk {chunk_num}")
        logger.debug(f"Text: {text[:100]}...")
        
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": self.stability,
                "similarity_boost": self.similarity
            }
        }
        
        url = f"{self.api_url}/text-to-speech/{self.voice_id}"
        
        response = requests.post(
            url,
            json=data,
            headers=headers,
            timeout=30
        )
        
        if response.status_code != 200:
            logger.error(f"ElevenLabs API error: {response.status_code}")
            logger.error(f"Response: {response.text}")
            raise Exception(f"TTS generation failed: {response.text}")
        
        # Save audio file
        with open(output_path, 'wb') as f:
            f.write(response.content)
        
        logger.info(f"Audio generated: {output_path}")
        return output_path
    
    @staticmethod
    def _chunk_text(text: str, max_chars: int = 500) -> List[str]:
        """Split text into chunks for TTS."""
        
        sentences = text.replace('\n', ' ').split('.')
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            test_chunk = current_chunk + ". " + sentence if current_chunk else sentence
            
            if len(test_chunk) <= max_chars:
                current_chunk = test_chunk
            else:
                if current_chunk:
                    chunks.append(current_chunk + ".")
                current_chunk = sentence
        
        if current_chunk:
            chunks.append(current_chunk + ".")
        
        return chunks
    
    @staticmethod
    def _get_audio_duration(audio_path: Path) -> float:
        """Get audio file duration in seconds."""
        
        try:
            from pydub import AudioSegment
            audio = AudioSegment.from_mp3(str(audio_path))
            duration = len(audio) / 1000.0  # Convert ms to seconds
            return duration
        except Exception as e:
            logger.warning(f"Could not determine audio duration: {e}")
            # Fallback: estimate based on file size
            # Typical: ~1KB per 0.1s at 128kbps
            size_kb = audio_path.stat().st_size / 1024
            return size_kb / 10.0
    
    @staticmethod
    def _combine_audio(
        audio_paths: List[Path],
        output_path: Path
    ) -> Path:
        """Combine multiple audio files into one."""
        
        logger.info(f"Combining {len(audio_paths)} audio chunks")
        
        try:
            from pydub import AudioSegment
            
            combined = AudioSegment.empty()
            
            for audio_path in audio_paths:
                audio = AudioSegment.from_mp3(str(audio_path))
                combined += audio
            
            # Add small pause between chunks
            silence = AudioSegment.silent(duration=300)
            combined_with_pauses = AudioSegment.empty()
            
            for i, audio_path in enumerate(audio_paths):
                audio = AudioSegment.from_mp3(str(audio_path))
                combined_with_pauses += audio
                if i < len(audio_paths) - 1:
                    combined_with_pauses += silence
            
            # Export
            output_path.parent.mkdir(parents=True, exist_ok=True)
            combined_with_pauses.export(str(output_path), format="mp3", bitrate="128k")
            
            logger.info(f"Audio combined: {output_path}")
            return output_path
        
        except ImportError:
            logger.warning("pydub not available, using ffmpeg")
            return ElevenLabsTTS._combine_audio_ffmpeg(audio_paths, output_path)
    
    @staticmethod
    def _combine_audio_ffmpeg(
        audio_paths: List[Path],
        output_path: Path
    ) -> Path:
        """Combine audio using ffmpeg."""
        
        import subprocess
        
        # Create concat file
        concat_file = output_path.parent / "concat.txt"
        with open(concat_file, 'w') as f:
            for audio_path in audio_paths:
                f.write(f"file '{audio_path.absolute()}'\n")
        
        cmd = [
            'ffmpeg',
            '-f', 'concat',
            '-safe', '0',
            '-i', str(concat_file),
            '-c', 'copy',
            str(output_path),
            '-y'
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        concat_file.unlink()  # Clean up
        
        return output_path
    
    @staticmethod
    def _verify_api_key(api_key: str) -> bool:
        """Verify ElevenLabs API key is valid."""
        
        headers = {"xi-api-key": api_key}
        url = "https://api.elevenlabs.io/v1/user"
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            return response.status_code == 200
        except:
            return False

def main():
    """Test TTS generation."""
    
    # Create test scene
    test_scene = Scene(
        number=1,
        title="Test Scene",
        narrative="Test narrative",
        dialog="Merhaba, ben küçük bir yıldızım. Gökyüzünde pırıl pırıl ışıldarım.",
        visual_description="Test",
        duration_seconds=5.0,
        start_time=0.0,
        end_time=5.0,
        image_prompts=[],
        characters=["Star"],
        mood="gentle"
    )
    
    # Initialize TTS
    tts = ElevenLabsTTS()
    
    # Generate audio
    output_dir = Paths.TEMP / "tts_test"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    segments = tts.process_scenes([test_scene], output_dir)
    
    for segment in segments:
        print(f"Scene {segment.scene_number}: {segment.duration:.2f}s")
        print(f"Audio: {segment.audio_path}")

if __name__ == "__main__":
    main()
