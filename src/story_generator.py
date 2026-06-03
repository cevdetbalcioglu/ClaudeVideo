"""
Story generation module using OpenAI API.
Generates age-appropriate bedtime stories for children (0-6 years).
"""

import os
import json
from typing import Dict, List, Any, Optional
from pathlib import Path
from dataclasses import dataclass, asdict
import openai
from dotenv import load_dotenv
from utils import (
    get_logger, Config, timer, retry, save_json, 
    Paths, get_timestamp, get_date_str
)

load_dotenv()

logger = get_logger(__name__)

@dataclass
class Story:
    """Story data structure."""
    id: str
    title: str
    content: str  # Full story text
    duration_minutes: int
    age_group: str
    language: str
    moral: str
    template: str
    generated_at: str
    metadata: Dict[str, Any]

class StoryGenerator:
    """Generate bedtime stories using OpenAI."""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.model = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
        self.config = Config()
        self.temperature = float(os.getenv("OPENAI_TEMPERATURE", "0.7"))
    
    @timer
    @retry(max_attempts=3, delay=2.0)
    def generate(
        self, 
        title: Optional[str] = None,
        duration_minutes: int = 5,
        template: str = "fantasy",
        age_group: str = "0-6",
        language: str = "tr"
    ) -> Story:
        """
        Generate a bedtime story.
        
        Args:
            title: Story title (auto-generated if None)
            duration_minutes: Target story duration
            template: Story template (fantasy, adventure, nature, educational)
            age_group: Target age group (0-6, 6-12)
            language: Story language (tr=Turkish, en=English)
        
        Returns:
            Story object
        """
        
        # Generate title if not provided
        if not title:
            title = self._generate_title(template, language)
        
        logger.info(f"Generating story: {title} ({duration_minutes} min)")
        
        # Build prompt
        prompt = self._build_prompt(
            title=title,
            duration_minutes=duration_minutes,
            template=template,
            age_group=age_group,
            language=language
        )
        
        logger.debug(f"Prompt length: {len(prompt)} chars")
        
        # Call OpenAI
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=2500,
            temperature=self.temperature,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        
        content = response.content[0].text
        logger.info(f"Story generated: {len(content)} chars")
        
        # Extract moral from story
        moral = self._extract_moral(title, content, language)
        
        # Create story object
        story = Story(
            id=f"{get_date_str()}_{self._slugify(title)}",
            title=title,
            content=content,
            duration_minutes=duration_minutes,
            age_group=age_group,
            language=language,
            moral=moral,
            template=template,
            generated_at=get_timestamp(),
            metadata={
                "model": self.model,
                "temperature": self.temperature,
                "tokens_used": response.usage.output_tokens
            }
        )
        
        return story
    
    def _build_prompt(
        self,
        title: str,
        duration_minutes: int,
        template: str,
        age_group: str,
        language: str
    ) -> str:
        """Build comprehensive prompt for story generation."""
        
        if language == "tr":
            instructions = f"""
Lütfen bir uyku masalı yaz. Bu masalın özelikleri:

📖 BAŞLIK: {title}

⏱️ SURE: Yaklaşık {duration_minutes} dakika okuma süresi ({duration_minutes * 150} kelime)

👶 YAŞ GRUBU: {age_group} yaş

🎭 TÜRÜ: {template.upper()}

✅ ZORUNLU KURALLAR:
1. Çok basit ve anlaşılır bir dil kullan
2. Kısa cümleler (5-10 kelime)
3. Tekrarlayan kalıplar ve ritimleri içer (çocuklar tekrarı sever)
4. Yumuşak, huzurlu bir ton
5. Korkunç, şiddetli veya hüzünlü içerik YOK
6. Pozitif bir mesaj ve sonuç
7. Karakterler arkadaş canlısı ve sevimli
8. Doğa, hayvanlar veya fantastik dünyalar kullan
9. Hikaye uyku ve rahatlamayı teşvik etsin
10. Ahlaki bir ders içersin (ama açık açık söyleme)

🌙 İÇERİK ÖRNEKLERİ:
- Zarif bir prenses şehirde yürüyüş yapıyor
- Küçük bir tavşan ev arıyor
- Renkli kuşlar gökyüzünde dans ediyor
- Ay ve yıldızlar ışıldarken

📝 FORMAT:
Sadece hikayeyi yaz. Başlık, açıklama veya başka metin ekleme.
Paragraflar arasında boş satır bırak.
"""
        else:  # English
            instructions = f"""
Please write a bedtime story with these specifications:

📖 TITLE: {title}

⏱️ DURATION: Approximately {duration_minutes} minutes reading time ({duration_minutes * 150} words)

👶 AGE GROUP: {age_group} years

🎭 TEMPLATE: {template.upper()}

✅ MANDATORY RULES:
1. Use very simple, age-appropriate language
2. Keep sentences short (5-10 words)
3. Include repetitive patterns and rhythms (children love repetition)
4. Maintain soft, peaceful tone
5. No scary, violent, or sad content
6. End with positive resolution
7. Use friendly, lovable characters
8. Include nature, animals, or magical worlds
9. Encourage sleep and relaxation
10. Include a subtle moral lesson

🌙 CONTENT EXAMPLES:
- A gentle creature on an adventure
- Finding home and comfort
- Colors and shapes in nature
- Moon and stars twinkling

📝 FORMAT:
Write only the story. No title, intro, or explanations.
Leave blank lines between paragraphs.
"""
        
        return instructions
    
    def _generate_title(self, template: str, language: str) -> str:
        """Generate random story title."""
        logger.info(f"Generating story title ({template}, {language})")
        
        if language == "tr":
            examples = {
                "fantasy": ["Çiçek Perilerinin Gizli Bahçesi", "Samanın Altında Hanlar", "Gökkuşağı Köyü", "Yıldız Toplayıcı Kız"],
                "adventure": ["Leylak Ormanında Macera", "Göl Kıyısında Keşif", "Dağ Tepesinin Sırrı", "Çay Deresi Arkadaşları"],
                "nature": ["Kütüphaneler Arasında Çiçekler", "Arı Kardeşlerin Öyküsü", "Yapraklar Şarkısı", "Kuş Evinin Komşuları"],
                "educational": ["Sayıları Öğrenen Kelebekler", "Renkleri Keşfeden Köpekçik", "Harflerin İşaretlerle Oyunu", "Formlar ve Renklerin Dansı"]
            }
        else:
            examples = {
                "fantasy": ["The Secret Garden of Flower Fairies", "Houses Under the Stars", "Rainbow Village", "The Star Collector Girl"],
                "adventure": ["Adventure in the Lavender Forest", "Discovery by the Lake", "The Mountain Peak's Secret", "Friends of Tea Stream"],
                "nature": ["Flowers Between Libraries", "Story of the Bee Sisters", "Song of the Leaves", "Neighbors of the Bird House"],
                "educational": ["Butterflies Learning Numbers", "Little Puppy Discovers Colors", "The Game of Letters and Symbols", "Dance of Shapes and Colors"]
            }
        
        import random
        template_examples = examples.get(template, examples["fantasy"])
        return random.choice(template_examples)
    
    @retry(max_attempts=2, delay=1.0)
    def _extract_moral(self, title: str, content: str, language: str) -> str:
        """Extract moral of the story using OpenAI."""
        
        if language == "tr":
            prompt = f"""
Hikaye: {content}

Lütfen bu hikayenin ahlaki dersini veya pozitif mesajını tek bir cümleyle özetleyin.
Örnek: "Çok küçük kişi de büyük şeyler başarabilir"

Sadece cümleyi yaz, başka hiç bir şey yazma."""
        else:
            prompt = f"""
Story: {content}

Please summarize the moral or positive message of this story in a single sentence.
Example: "Even the smallest person can achieve great things."

Write only the sentence, nothing else."""
        
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=100,
            temperature=0.5,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return response.content[0].text.strip()
    
    @staticmethod
    def _slugify(text: str) -> str:
        """Convert text to slug."""
        import re
        text = text.lower()
        text = re.sub(r'[^a-z0-9]+', '_', text)
        return text.strip('_')
    
    def save_story(self, story: Story, output_dir: Optional[Path] = None) -> Path:
        """Save story to JSON file."""
        
        if output_dir is None:
            output_dir = Paths.get_story_dir(story.id)
        
        output_dir.mkdir(parents=True, exist_ok=True)
        filepath = output_dir / "story.json"
        
        story_dict = asdict(story)
        save_json(story_dict, filepath)
        
        logger.info(f"Story saved: {filepath}")
        return filepath
    
    @staticmethod
    def load_story(filepath: Path) -> Story:
        """Load story from JSON file."""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return Story(**data)

def main():
    """Test story generation."""
    Paths.ensure_dirs()
    
    generator = StoryGenerator()
    
    # Generate a story
    story = generator.generate(
        title="Uzaydaki Küçük Yıldız",
        duration_minutes=5,
        template="fantasy",
        language="tr"
    )
    
    logger.info(f"\nGenerated Story:")
    logger.info(f"Title: {story.title}")
    logger.info(f"Length: {len(story.content)} chars")
    logger.info(f"Moral: {story.moral}")
    
    # Save story
    generator.save_story(story)

if __name__ == "__main__":
    main()
