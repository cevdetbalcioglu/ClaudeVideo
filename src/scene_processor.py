"""
Scene processor: Break stories into scenes with visual descriptions and timings.
"""

import re
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
from utils import get_logger, timer, retry, save_json, Config, seconds_to_timecode
import openai
from dotenv import load_dotenv
import os

load_dotenv()
logger = get_logger(__name__)

@dataclass
class Scene:
    """Single scene in a story."""
    number: int
    title: str
    narrative: str  # What happens in the scene
    dialog: str  # What characters say (for TTS)
    visual_description: str  # What to show on screen
    duration_seconds: float
    start_time: float
    end_time: float
    image_prompts: List[str]  # For image generation
    characters: List[str]  # Characters in scene
    mood: str  # gentle, exciting, mysterious, etc.
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)

class SceneProcessor:
    """Process stories into scenes."""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.model = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
        self.config = Config()
    
    @timer
    @retry(max_attempts=2, delay=1.0)
    def process_story(
        self,
        story_text: str,
        title: str,
        target_duration_minutes: float = 5,
        language: str = "tr"
    ) -> List[Scene]:
        """
        Break story into scenes with timings.
        
        Args:
            story_text: Full story content
            title: Story title
            target_duration_minutes: Target video duration
            language: Story language
        
        Returns:
            List of Scene objects
        """
        
        logger.info(f"Processing story: {title} ({len(story_text)} chars)")
        
        # Calculate target metrics
        target_seconds = target_duration_minutes * 60
        
        # Break into paragraphs (potential scenes)
        paragraphs = [p.strip() for p in story_text.split('\n') if p.strip()]
        logger.info(f"Story has {len(paragraphs)} paragraphs")
        
        # Use OpenAI to structure scenes
        scenes = self._extract_scenes_with_ai(
            story_text=story_text,
            title=title,
            target_duration=target_seconds,
            language=language
        )
        
        # Distribute timing
        scenes = self._distribute_timing(scenes, target_seconds)
        
        logger.info(f"Extracted {len(scenes)} scenes")
        return scenes
    
    def _extract_scenes_with_ai(
        self,
        story_text: str,
        title: str,
        target_duration: float,
        language: str
    ) -> List[Scene]:
        """Use OpenAI to intelligently extract scenes."""
        
        if language == "tr":
            prompt = f"""
HIKAYE: "{title}"

METIN:
{story_text}

Lütfen bu hikayeyi 4-6 ana sahneye böl. Her sahne için:

1. Sahne numarası
2. Sahne başlığı (örn: "Prensesin Uyanması")
3. Kısa diyalog/konuşma (TTS için - 15-30 saniye okuma süresi)
4. Görsel açıklama (İçeriği 2-3 cümleyle anlatma)
5. Karakterler
6. Atmosfer (nazik, heyecan verici, gizemli)

JSON formatında cevap ver:
{{
  "scenes": [
    {{
      "number": 1,
      "title": "string",
      "dialog": "string (TTS için okuma metni)",
      "visual": "string",
      "characters": ["string"],
      "mood": "string"
    }}
  ]
}}

Sadece JSON cevap ver."""
        else:
            prompt = f"""
STORY: "{title}"

TEXT:
{story_text}

Please break this story into 4-6 main scenes. For each scene:

1. Scene number
2. Scene title (e.g., "The Princess Wakes Up")
3. Short dialog/narration (for TTS - 15-30 seconds reading time)
4. Visual description (Describe visuals in 2-3 sentences)
5. Characters
6. Atmosphere (gentle, exciting, mysterious)

Answer in JSON format:
{{
  "scenes": [
    {{
      "number": 1,
      "title": "string",
      "dialog": "string (narration for TTS)",
      "visual": "string",
      "characters": ["string"],
      "mood": "string"
    }}
  ]
}}

Return only JSON."""
        
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=2000,
            temperature=0.6,
            messages=[{"role": "user", "content": prompt}]
        )
        
        # Parse response
        try:
            text = response.content[0].text
            # Extract JSON from response
            json_match = re.search(r'\{[\s\S]*\}', text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = json.loads(text)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse scene JSON: {e}")
            return self._fallback_scene_extraction(story_text)
        
        # Create Scene objects
        scenes = []
        for scene_data in data.get('scenes', []):
            scene = Scene(
                number=scene_data.get('number', 0),
                title=scene_data.get('title', ''),
                narrative=scene_data.get('visual', ''),
                dialog=scene_data.get('dialog', ''),
                visual_description=scene_data.get('visual', ''),
                duration_seconds=0,  # Will be set by timing distribution
                start_time=0,
                end_time=0,
                image_prompts=[],  # Will be generated later
                characters=scene_data.get('characters', []),
                mood=scene_data.get('mood', 'gentle')
            )
            scenes.append(scene)
        
        return scenes
    
    def _fallback_scene_extraction(self, story_text: str) -> List[Scene]:
        """Fallback to simple paragraph-based scene extraction."""
        
        logger.warning("Using fallback scene extraction")
        
        paragraphs = [p.strip() for p in story_text.split('\n\n') if p.strip()]
        
        # Group paragraphs into scenes (3-4 para per scene)
        scenes = []
        para_per_scene = max(1, len(paragraphs) // 4)
        
        scene_num = 1
        for i in range(0, len(paragraphs), para_per_scene):
            scene_paras = paragraphs[i:i+para_per_scene]
            dialog = ' '.join(scene_paras)
            
            scene = Scene(
                number=scene_num,
                title=f"Scene {scene_num}",
                narrative=dialog[:100] + "...",
                dialog=dialog,
                visual_description=f"Scene {scene_num}: {dialog[:150]}...",
                duration_seconds=0,
                start_time=0,
                end_time=0,
                image_prompts=[],
                characters=["Character"],
                mood="gentle"
            )
            scenes.append(scene)
            scene_num += 1
        
        return scenes
    
    def _distribute_timing(self, scenes: List[Scene], target_seconds: float) -> List[Scene]:
        """Distribute timing across scenes based on dialog length."""
        
        # Calculate word counts for dialog
        total_words = sum(len(scene.dialog.split()) for scene in scenes)
        
        # Estimate ~150 words per minute speech
        speech_rate = 150 / 60  # words per second
        
        current_time = 0
        
        for scene in scenes:
            # Calculate duration based on dialog length
            words = len(scene.dialog.split())
            duration = words / speech_rate
            
            # Add small buffer for image display
            duration += 2.0
            
            # Cap at reasonable limits
            duration = max(3, min(10, duration))
            
            scene.duration_seconds = duration
            scene.start_time = current_time
            scene.end_time = current_time + duration
            
            current_time += duration
        
        # Adjust total duration if needed
        total_duration = current_time
        if total_duration > target_seconds:
            ratio = target_seconds / total_duration
            for scene in scenes:
                scene.duration_seconds *= ratio
        
        logger.info(f"Total video duration: {total_duration:.1f}s")
        return scenes
    
    def save_scenes(self, scenes: List[Scene], output_dir: Path) -> Path:
        """Save scenes to JSON."""
        
        output_dir.mkdir(parents=True, exist_ok=True)
        filepath = output_dir / "scenes.json"
        
        scenes_data = {
            "total_scenes": len(scenes),
            "total_duration": sum(s.duration_seconds for s in scenes),
            "scenes": [s.to_dict() for s in scenes]
        }
        
        save_json(scenes_data, filepath)
        logger.info(f"Scenes saved: {filepath}")
        
        return filepath
    
    @staticmethod
    def load_scenes(filepath: Path) -> List[Scene]:
        """Load scenes from JSON."""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        scenes = []
        for scene_data in data.get('scenes', []):
            scene = Scene(**scene_data)
            scenes.append(scene)
        
        return scenes
    
    def generate_image_prompts(self, scenes: List[Scene], language: str = "tr") -> List[Scene]:
        """Generate detailed image prompts for each scene."""
        
        logger.info("Generating image prompts for scenes")
        
        for scene in scenes:
            prompt = self._generate_image_prompt(
                scene=scene,
                language=language
            )
            scene.image_prompts = [prompt]
        
        return scenes
    
    @retry(max_attempts=2, delay=1.0)
    def _generate_image_prompt(self, scene: Scene, language: str) -> str:
        """Generate DALL-E image prompt for a scene."""
        
        if language == "tr":
            system = """Sen bir çocuk kitabı resim yönetmenisin. Görevim, 0-6 yaş çocuklar için 
yumuşak, rengârenk, sürreal ama güvenli resimler oluşturmaktır. Hiçbir şekilde korkutucu değil."""
            
            user_prompt = f"""
Sahne:
Başlık: {scene.title}
Açıklama: {scene.visual_description}
Karakter(ler): {', '.join(scene.characters)}
Atmosfer: {scene.mood}

Lütfen bu sahne için DALL-E prompt oluştur. Prompt:
- Çocuk dostu
- Renkli, yumuşak
- Açık ve net
- 1-2 cümlede
- İngilizce yazılacak (DALL-E için)

Örnek: "Soft watercolor illustration of a little rabbit hopping through a field of wildflowers under a gentle blue sky, storybook art style, dreamy, warm colors"

Sadece promti yaz, başka hiç bir şey yazma."""
        else:
            system = """You are a children's book art director. Your task is to create soft, colorful, surreal but safe images for 0-6 year olds. Never scary."""
            
            user_prompt = f"""
Scene:
Title: {scene.title}
Description: {scene.visual_description}
Character(s): {', '.join(scene.characters)}
Mood: {scene.mood}

Please generate a DALL-E prompt for this scene. The prompt should:
- Be child-friendly
- Use soft, warm colors
- Be clear and specific
- Be 1-2 sentences
- Be in English (for DALL-E)

Example: "Soft watercolor illustration of a little rabbit hopping through a field of wildflowers under a gentle blue sky, storybook art style, dreamy, warm colors"

Write only the prompt, nothing else."""
        
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=150,
            temperature=0.8,
            system=system,
            messages=[{"role": "user", "content": user_prompt}]
        )
        
        return response.content[0].text.strip()

def main():
    """Test scene processing."""
    
    # Sample story
    story = """
Bir zamanlar, çok uzak bir yıldızlar diyarında, adı Işık olan küçük bir yıldız vardı.
Işık, gökyüzünde en parlak yıldız olmak istiyordu ama çok mutsuzdu çünkü çok küçüktü.

Bir gece, Işık'ın yanına Ay geldi. "Neden mutsuzun?" dedi Ay.
"Çok küçük olduğum için parlak olamıyorum" dedi Işık.

Ay gülümsedi. "Ama sen çok özelsin. Senin ışığın, çocukların rüyalarında doğan ilk şeysin."

Işık çok mutlu oldu. Artık biliyordu ki, büyüklük önemli değil, önemli olan sevgi ve ışık vermektir.

O gece, Işık, gökyüzünde daha parlak ışıldadı. Ve çocuklar, Işık'ın ışığını görüp güzel rüyalar gördüler.
"""
    
    processor = SceneProcessor()
    
    # Process story
    scenes = processor.process_story(
        story_text=story,
        title="Uzaydaki Küçük Yıldız",
        target_duration_minutes=5,
        language="tr"
    )
    
    # Generate image prompts
    scenes = processor.generate_image_prompts(scenes, language="tr")
    
    # Print results
    for scene in scenes:
        print(f"\n--- Scene {scene.number}: {scene.title} ---")
        print(f"Duration: {scene.duration_seconds:.1f}s")
        print(f"Mood: {scene.mood}")
        print(f"Characters: {', '.join(scene.characters)}")
        print(f"Image Prompt: {scene.image_prompts[0]}")

if __name__ == "__main__":
    main()
