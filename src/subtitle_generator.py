"""
Subtitle generation module.
Generates SRT files from scene audio/text with proper timing.
"""

import json
from pathlib import Path
from typing import List, Tuple
from dataclasses import dataclass
from utils import get_logger, timer, seconds_to_timecode, timecode_to_seconds

logger = get_logger(__name__)

@dataclass
class Subtitle:
    """Single subtitle entry."""
    index: int
    start: str  # HH:MM:SS,mmm
    end: str
    text: str

class SubtitleGenerator:
    """Generate SRT subtitle files."""
    
    def __init__(self):
        self.max_chars_per_line = 42  # YouTube recommendation
    
    @timer
    def generate_from_scenes(
        self,
        scenes,
        audio_segments,
        output_dir: Path
    ) -> Path:
        """
        Generate SRT subtitle file from scenes and audio.
        
        Args:
            scenes: List of Scene objects
            audio_segments: List of AudioSegment objects from TTS
            output_dir: Output directory
        
        Returns:
            Path to generated SRT file
        """
        
        logger.info("Generating subtitle file")
        
        subtitles = []
        subtitle_idx = 1
        
        for scene, audio_segment in zip(scenes, audio_segments):
            # Split dialog into subtitle chunks
            text_chunks = self._split_text(scene.dialog)
            
            # Distribute timing across chunks
            chunk_duration = audio_segment.duration / len(text_chunks)
            current_time = audio_segment.start_time
            
            for chunk in text_chunks:
                subtitle = Subtitle(
                    index=subtitle_idx,
                    start=seconds_to_timecode(current_time),
                    end=seconds_to_timecode(current_time + chunk_duration),
                    text=chunk
                )
                subtitles.append(subtitle)
                
                current_time += chunk_duration
                subtitle_idx += 1
        
        # Save to SRT
        output_path = output_dir / "subtitles.srt"
        self._write_srt(subtitles, output_path)
        
        logger.info(f"Subtitles generated: {len(subtitles)} entries")
        return output_path
    
    def _split_text(self, text: str, max_chars: int = None) -> List[str]:
        """
        Split text into subtitle-friendly chunks.
        
        Respects:
        - Maximum characters per line
        - Sentence boundaries
        - Natural pauses
        """
        
        if max_chars is None:
            max_chars = self.max_chars_per_line
        
        # Split by sentences
        sentences = text.replace('\n', ' ').split('.')
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Add period back
            sentence = sentence + "."
            
            # Check if adding this sentence exceeds limit
            test_chunk = current_chunk + " " + sentence if current_chunk else sentence
            
            if len(test_chunk) <= max_chars:
                current_chunk = test_chunk
            else:
                # Split sentence if too long
                if current_chunk:
                    chunks.append(current_chunk)
                
                # Handle very long sentences
                if len(sentence) > max_chars:
                    sub_chunks = self._split_long_sentence(sentence, max_chars)
                    chunks.extend(sub_chunks[:-1])
                    current_chunk = sub_chunks[-1]
                else:
                    current_chunk = sentence
        
        if current_chunk:
            chunks.append(current_chunk)
        
        return [c.strip() for c in chunks if c.strip()]
    
    @staticmethod
    def _split_long_sentence(sentence: str, max_chars: int) -> List[str]:
        """Split a long sentence by commas or spaces."""
        
        # Try splitting by comma first
        if ',' in sentence:
            parts = sentence.split(',')
            chunks = []
            current = ""
            for part in parts:
                test = current + "," + part if current else part
                if len(test) <= max_chars:
                    current = test
                else:
                    if current:
                        chunks.append(current + ",")
                    current = part
            if current:
                chunks.append(current)
            return chunks
        
        # Split by spaces (words)
        words = sentence.split()
        chunks = []
        current = ""
        
        for word in words:
            test = current + " " + word if current else word
            if len(test) <= max_chars:
                current = test
            else:
                if current:
                    chunks.append(current)
                current = word
        
        if current:
            chunks.append(current)
        
        return chunks
    
    @staticmethod
    def _write_srt(subtitles: List[Subtitle], output_path: Path) -> None:
        """Write subtitles to SRT file."""
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            for sub in subtitles:
                f.write(f"{sub.index}\n")
                f.write(f"{sub.start} --> {sub.end}\n")
                f.write(f"{sub.text}\n\n")
        
        logger.info(f"SRT file written: {output_path}")
    
    @staticmethod
    def load_srt(filepath: Path) -> List[Subtitle]:
        """Load subtitles from SRT file."""
        
        subtitles = []
        
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip empty lines
            if not line:
                i += 1
                continue
            
            # Parse index
            try:
                idx = int(line)
            except ValueError:
                i += 1
                continue
            
            # Parse timing
            i += 1
            if i >= len(lines):
                break
            
            timing = lines[i].strip()
            if '-->' not in timing:
                continue
            
            start, end = timing.split('-->')
            start = start.strip()
            end = end.strip()
            
            # Parse text
            i += 1
            text_lines = []
            while i < len(lines):
                line = lines[i].strip()
                if not line:
                    break
                text_lines.append(line)
                i += 1
            
            text = ' '.join(text_lines)
            
            sub = Subtitle(
                index=idx,
                start=start,
                end=end,
                text=text
            )
            subtitles.append(sub)
        
        return subtitles
    
    @staticmethod
    def convert_to_vtt(srt_path: Path) -> Path:
        """Convert SRT to WebVTT format."""
        
        subtitles = SubtitleGenerator.load_srt(srt_path)
        
        vtt_path = srt_path.with_suffix('.vtt')
        
        with open(vtt_path, 'w', encoding='utf-8') as f:
            f.write("WEBVTT\n\n")
            
            for sub in subtitles:
                f.write(f"{sub.start} --> {sub.end}\n")
                f.write(f"{sub.text}\n\n")
        
        logger.info(f"VTT file created: {vtt_path}")
        return vtt_path

def main():
    """Test subtitle generation."""
    
    # Test data
    class MockScene:
        def __init__(self, num, dialog, start, duration):
            self.number = num
            self.dialog = dialog
            self.start_time = start
            self.duration_seconds = duration
    
    class MockAudioSegment:
        def __init__(self, num, start, duration):
            self.scene_number = num
            self.start_time = start
            self.duration = duration
            self.text = ""
    
    scenes = [
        MockScene(1, "Bir zamanlar çok uzak bir yıldızlar diyarında, adı Işık olan küçük bir yıldız vardı.", 0, 5),
        MockScene(2, "Işık çok mutsuzdu çünkü çok küçüktü. Parlak olmak istiyordu.", 5, 5)
    ]
    
    audio_segments = [
        MockAudioSegment(1, 0, 5),
        MockAudioSegment(2, 5, 5)
    ]
    
    generator = SubtitleGenerator()
    
    # Generate
    output_dir = Path("./output/test")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    srt_path = generator.generate_from_scenes(scenes, audio_segments, output_dir)
    
    # Print result
    subtitles = SubtitleGenerator.load_srt(srt_path)
    for sub in subtitles[:5]:
        print(f"{sub.index}: {sub.start} --> {sub.end}")
        print(f"  {sub.text}")

if __name__ == "__main__":
    main()
