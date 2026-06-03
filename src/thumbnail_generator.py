"""
Thumbnail generation for YouTube.
Creates attractive thumbnails from generated images with title overlay.
"""

from pathlib import Path
from typing import List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from PIL import Image as PILImage
from utils import get_logger, timer, Paths

logger = get_logger(__name__)

class ThumbnailGenerator:
    """Generate YouTube thumbnails."""
    
    # YouTube standard: 1280x720 (16:9)
    WIDTH = 1280
    HEIGHT = 720
    
    def __init__(self):
        self.title_color = (255, 255, 255)  # White
        self.background_color = (20, 20, 60)  # Dark blue
        self.accent_color = (255, 200, 100)  # Warm orange
    
    @timer
    def generate(
        self,
        base_image: Path,
        title: str,
        output_path: Path,
        subtitle: Optional[str] = None
    ) -> Path:
        """
        Generate YouTube thumbnail.
        
        Args:
            base_image: Base image (scene image)
            title: Video title
            output_path: Where to save thumbnail
            subtitle: Optional subtitle text
        
        Returns:
            Path to thumbnail
        """
        
        logger.info(f"Generating thumbnail: {title}")
        
        # Load base image
        if base_image.exists():
            img = Image.open(base_image)
            img = img.convert('RGB')
            img = img.resize((self.WIDTH, self.HEIGHT), Image.Resampling.LANCZOS)
        else:
            # Create solid color background if no base image
            img = Image.new('RGB', (self.WIDTH, self.HEIGHT), self.background_color)
        
        # Enhance image (slightly brighter, more saturated for YouTube)
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(1.1)  # 10% brighter
        
        enhancer = ImageEnhance.Color(img)
        img = enhancer.enhance(1.15)  # 15% more saturated
        
        # Add semi-transparent overlay for text readability
        overlay = Image.new('RGBA', img.size, (0, 0, 0, 100))
        img = img.convert('RGBA')
        img = Image.alpha_composite(img, overlay)
        img = img.convert('RGB')
        
        # Draw on image
        draw = ImageDraw.Draw(img, 'RGBA')
        
        # Add border/frame effect
        self._add_border(draw, color=self.accent_color)
        
        # Add title
        self._add_text(
            draw,
            text=title,
            position='top',
            font_size=80,
            color=self.title_color,
            bold=True
        )
        
        # Add subtitle if provided
        if subtitle:
            self._add_text(
                draw,
                text=subtitle,
                position='bottom',
                font_size=50,
                color=self.accent_color,
                bold=False
            )
        
        # Save
        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, quality=95)
        
        logger.info(f"Thumbnail saved: {output_path}")
        return output_path
    
    def generate_simple(
        self,
        title: str,
        output_path: Path,
        colors: Optional[Tuple[int, int, int]] = None
    ) -> Path:
        """
        Generate simple gradient thumbnail (no image needed).
        
        Args:
            title: Video title
            output_path: Where to save
            colors: Optional (R, G, B) color tuple
        
        Returns:
            Path to thumbnail
        """
        
        if colors is None:
            colors = (135, 206, 235)  # Sky blue
        
        # Create gradient image
        img = self._create_gradient(colors, (0, 0, 0))
        
        # Add title
        draw = ImageDraw.Draw(img, 'RGBA')
        self._add_text(
            draw,
            text=title,
            position='center',
            font_size=90,
            color=self.title_color,
            bold=True
        )
        
        # Save
        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, quality=95)
        
        logger.info(f"Simple thumbnail saved: {output_path}")
        return output_path
    
    @staticmethod
    def _create_gradient(
        color1: Tuple[int, int, int],
        color2: Tuple[int, int, int],
        width: int = 1280,
        height: int = 720
    ) -> Image.Image:
        """Create gradient background."""
        
        img = Image.new('RGB', (width, height))
        pixels = img.load()
        
        for y in range(height):
            r = int(color1[0] + (color2[0] - color1[0]) * y / height)
            g = int(color1[1] + (color2[1] - color1[1]) * y / height)
            b = int(color1[2] + (color2[2] - color1[2]) * y / height)
            
            for x in range(width):
                pixels[x, y] = (r, g, b)
        
        return img
    
    def _add_border(self, draw: ImageDraw.ImageDraw, color: Tuple[int, int, int], width: int = 15):
        """Add border to image."""
        
        # Outer border
        draw.rectangle(
            [(width, width), (self.WIDTH - width, self.HEIGHT - width)],
            outline=color,
            width=width
        )
        
        # Inner accent line
        accent_width = 3
        draw.rectangle(
            [(width + accent_width, width + accent_width), 
             (self.WIDTH - width - accent_width, self.HEIGHT - width - accent_width)],
            outline=color,
            width=accent_width
        )
    
    def _add_text(
        self,
        draw: ImageDraw.ImageDraw,
        text: str,
        position: str = 'center',
        font_size: int = 80,
        color: Tuple[int, int, int] = (255, 255, 255),
        bold: bool = False,
        max_width: int = 1200
    ) -> None:
        """Add text to image."""
        
        # Try to load a better font
        try:
            if bold:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
            else:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
        except:
            # Fallback to default font
            font = ImageFont.load_default()
        
        # Wrap text if needed
        text = self._wrap_text(text, max_width, font)
        
        # Get text bounding box
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Calculate position
        if position == 'center':
            x = (self.WIDTH - text_width) // 2
            y = (self.HEIGHT - text_height) // 2
        elif position == 'top':
            x = (self.WIDTH - text_width) // 2
            y = 80
        elif position == 'bottom':
            x = (self.WIDTH - text_width) // 2
            y = self.HEIGHT - text_height - 80
        else:
            x, y = 50, 50
        
        # Add text with shadow for better readability
        shadow_offset = 3
        shadow_color = (0, 0, 0, 180)
        
        # Draw shadow
        draw.text(
            (x + shadow_offset, y + shadow_offset),
            text,
            font=font,
            fill=shadow_color,
            anchor="lt"
        )
        
        # Draw main text
        text_color = (*color, 255) if len(color) == 3 else color
        draw.text(
            (x, y),
            text,
            font=font,
            fill=text_color,
            anchor="lt"
        )
    
    def _wrap_text(self, text: str, max_width: int, font) -> str:
        """Wrap text to fit within max_width."""
        
        # For now, just truncate to 2 lines
        words = text.split()
        if len(words) > 10:
            # Split into two lines roughly
            mid = len(words) // 2
            line1 = ' '.join(words[:mid])
            line2 = ' '.join(words[mid:])
            return f"{line1}\n{line2}"
        
        return text

def main():
    """Test thumbnail generation."""
    
    Paths.ensure_dirs()
    
    generator = ThumbnailGenerator()
    
    output_dir = Paths.TEMP / "thumbnail_test"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Create test thumbnail
    thumbnail = generator.generate_simple(
        title="Uzaydaki Küçük Yıldız",
        output_path=output_dir / "test_thumbnail.png"
    )
    
    print(f"Thumbnail created: {thumbnail}")
    print(f"Size: {thumbnail.stat().st_size} bytes")

if __name__ == "__main__":
    main()
