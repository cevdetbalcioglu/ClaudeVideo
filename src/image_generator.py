"""
Image generation module supporting DALL-E, Unsplash, and local sources.
Optimized for children's content (soft colors, friendly characters).
"""

import os
import requests
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass
import json
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
from dotenv import load_dotenv
import openai

from utils import (
    get_logger, timer, retry, Paths, Config,
    get_timestamp
)

load_dotenv()
logger = get_logger(__name__)

@dataclass
class GeneratedImage:
    """Generated image metadata."""
    scene_number: int
    prompt: str
    image_path: Path
    source: str  # dalle, unsplash, local
    width: int
    height: int

class ImageGenerator:
    """Generate images for scenes."""
    
    def __init__(self, provider: str = "unsplash"):
        """
        Initialize image generator.
        
        Args:
            provider: 'dalle', 'unsplash', or 'local'
        """
        self.provider = provider
        self.config = Config()
        
        # API keys
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.unsplash_key = os.getenv("UNSPLASH_API_KEY", "")
        
        # Settings
        self.width = 1280
        self.height = 720
        self.fallback_enabled = True
    
    @timer
    def generate_for_scenes(
        self,
        scenes,
        output_dir: Path
    ) -> List[GeneratedImage]:
        """
        Generate images for all scenes.
        
        Args:
            scenes: List of Scene objects with image_prompts
            output_dir: Directory to save images
        
        Returns:
            List of GeneratedImage objects
        """
        
        output_dir.mkdir(parents=True, exist_ok=True)
        generated_images = []
        
        for scene in scenes:
            logger.info(f"Generating image for scene {scene.number}: {scene.title}")
            
            # Get prompt
            prompt = scene.image_prompts[0] if scene.image_prompts else scene.visual_description
            
            # Try primary provider
            image_path = None
            source = None
            
            try:
                if self.provider == "dalle":
                    image_path = self._generate_dalle(prompt, scene.number, output_dir)
                    source = "dalle"
                elif self.provider == "unsplash":
                    image_path = self._generate_unsplash(prompt, scene.number, output_dir)
                    source = "unsplash"
                elif self.provider == "local":
                    image_path = self._create_local_image(prompt, scene.number, output_dir)
                    source = "local"
            
            except Exception as e:
                logger.warning(f"Failed to generate with {self.provider}: {e}")
                if self.fallback_enabled:
                    logger.info("Using fallback: creating local image")
                    image_path = self._create_local_image(prompt, scene.number, output_dir)
                    source = "local"
            
            if image_path and image_path.exists():
                img_data = GeneratedImage(
                    scene_number=scene.number,
                    prompt=prompt,
                    image_path=image_path,
                    source=source,
                    width=self.width,
                    height=self.height
                )
                generated_images.append(img_data)
                logger.info(f"Image generated: {image_path}")
            else:
                logger.error(f"Failed to generate image for scene {scene.number}")
        
        return generated_images
    
    @retry(max_attempts=2, delay=2.0)
    def _generate_dalle(
        self,
        prompt: str,
        scene_num: int,
        output_dir: Path
    ) -> Path:
        """Generate image using DALL-E."""
        
        logger.info(f"Generating with DALL-E: {prompt[:50]}...")
        
        client = openai.OpenAI(api_key=self.openai_key)
        
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1280x720",
            quality="standard",
            n=1,
            timeout=60
        )
        
        # Download image
        image_url = response.data[0].url
        image_response = requests.get(image_url, timeout=30)
        image_response.raise_for_status()
        
        # Save
        output_path = output_dir / f"scene_{scene_num:02d}.png"
        with open(output_path, 'wb') as f:
            f.write(image_response.content)
        
        return output_path
    
    @retry(max_attempts=2, delay=1.0)
    def _generate_unsplash(
        self,
        prompt: str,
        scene_num: int,
        output_dir: Path
    ) -> Path:
        """Download image from Unsplash (free API)."""
        
        logger.info(f"Searching Unsplash: {prompt[:50]}...")
        
        # Use Unsplash Source API (no key needed for basic usage)
        search_query = self._prompt_to_search(prompt)
        
        # Unsplash Source API
        url = f"https://source.unsplash.com/1280x720/?{search_query}"
        
        headers = {
            "User-Agent": "Bedtime-Stories-Bot/1.0"
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Save image
        output_path = output_dir / f"scene_{scene_num:02d}.jpg"
        with open(output_path, 'wb') as f:
            f.write(response.content)
        
        # Convert to PNG for consistency
        png_path = output_path.with_suffix('.png')
        img = Image.open(output_path)
        img = img.resize((self.width, self.height), Image.Resampling.LANCZOS)
        img.save(png_path)
        
        output_path.unlink()  # Delete jpg
        
        return png_path
    
    def _create_local_image(
        self,
        prompt: str,
        scene_num: int,
        output_dir: Path
    ) -> Path:
        """Create placeholder/fallback image locally."""
        
        logger.info(f"Creating local image for scene {scene_num}")
        
        # Create gradient background
        img = self._create_gradient_image(prompt)
        
        # Save
        output_path = output_dir / f"scene_{scene_num:02d}.png"
        img.save(output_path)
        
        return output_path
    
    def _create_gradient_image(self, prompt: str) -> Image.Image:
        """Create a soft, colorful gradient image."""
        
        # Color palettes for different moods
        palettes = {
            'gentle': [(135, 206, 235), (173, 216, 230)],  # sky blues
            'magical': [(230, 190, 255), (200, 150, 255)],  # purples
            'nature': [(144, 238, 144), (152, 251, 152)],   # light greens
            'warm': [(255, 218, 185), (255, 228, 196)]      # warm tones
        }
        
        # Pick palette based on prompt
        mood = 'gentle'
        if 'magic' in prompt.lower():
            mood = 'magical'
        elif 'nature' in prompt.lower() or 'forest' in prompt.lower():
            mood = 'nature'
        elif 'warm' in prompt.lower() or 'sun' in prompt.lower():
            mood = 'warm'
        
        colors = palettes.get(mood, palettes['gentle'])
        
        # Create image
        img = Image.new('RGB', (self.width, self.height), color=colors[0])
        
        # Create gradient
        pixels = img.load()
        for y in range(self.height):
            r = int(colors[0][0] + (colors[1][0] - colors[0][0]) * y / self.height)
            g = int(colors[0][1] + (colors[1][1] - colors[0][1]) * y / self.height)
            b = int(colors[0][2] + (colors[1][2] - colors[0][2]) * y / self.height)
            
            for x in range(self.width):
                pixels[x, y] = (r, g, b)
        
        # Add text
        draw = ImageDraw.Draw(img)
        
        # Simple text (no font file needed)
        text = "Image will be displayed during playback"
        try:
            # Try to use a larger font
            font_size = 40
            font = ImageFont.load_default()
        except:
            font = ImageFont.load_default()
        
        # Center text
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (self.width - text_width) // 2
        y = (self.height - text_height) // 2
        
        draw.text((x, y), text, fill=(255, 255, 255), font=font)
        
        return img
    
    @staticmethod
    def _prompt_to_search(prompt: str) -> str:
        """Convert image prompt to search query."""
        
        # Extract keywords
        keywords = []
        
        # Remove descriptive words, keep nouns
        stop_words = {
            'illustration', 'watercolor', 'art', 'style', 'soft',
            'colorful', 'storybook', 'dreamy', 'warm', 'the', 'a',
            'of', 'and', 'in', 'for', 'to', 'with'
        }
        
        for word in prompt.split():
            word = word.lower().strip(',.!?')
            if word and word not in stop_words and len(word) > 2:
                keywords.append(word)
        
        # Limit to 3 keywords
        return ','.join(keywords[:3])
    
    def save_image_manifest(
        self,
        images: List[GeneratedImage],
        output_dir: Path
    ) -> Path:
        """Save metadata about generated images."""
        
        manifest = {
            "total_images": len(images),
            "provider": self.provider,
            "images": [
                {
                    "scene": img.scene_number,
                    "prompt": img.prompt,
                    "source": img.source,
                    "path": str(img.image_path.relative_to(Paths.ROOT))
                }
                for img in images
            ]
        }
        
        manifest_path = output_dir / "image_manifest.json"
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Image manifest saved: {manifest_path}")
        return manifest_path

def main():
    """Test image generation."""
    
    Paths.ensure_dirs()
    
    # Test prompt
    test_prompt = "Soft watercolor illustration of a little rabbit hopping through a field of wildflowers under a gentle blue sky, storybook art style, dreamy, warm colors"
    
    # Initialize generator
    generator = ImageGenerator(provider="unsplash")
    
    # Try to generate
    output_dir = Paths.TEMP / "images_test"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        img_path = generator._create_local_image(test_prompt, 1, output_dir)
        print(f"Image created: {img_path}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
