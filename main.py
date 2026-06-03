#!/usr/bin/env python3
"""
🌙 AI Bedtime Stories - CLI Entry Point

Usage:
    python main.py --title "Story Title" --duration 5
    python main.py  # Interactive mode
"""

import os
import sys
import click
from pathlib import Path
from typing import Optional

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils import Paths, setup_logger, get_logger, Config
from src.pipeline import VideoPipeline

# Setup logging
setup_logger("bedtime-stories")
logger = get_logger(__name__)

@click.group()
def cli():
    """🌙 Bedtime Stories - AI Video Generation Pipeline"""
    pass

@cli.command()
@click.option(
    '--title',
    '-t',
    help='Story title (auto-generated if not provided)',
    default=None,
    type=str
)
@click.option(
    '--duration',
    '-d',
    help='Video duration in minutes',
    default=5,
    type=int
)
@click.option(
    '--template',
    help='Story template: fantasy, adventure, nature, educational',
    default='fantasy',
    type=click.Choice(['fantasy', 'adventure', 'nature', 'educational'])
)
@click.option(
    '--language',
    '-l',
    help='Story language: tr (Turkish), en (English)',
    default='tr',
    type=click.Choice(['tr', 'en'])
)
@click.option(
    '--story-file',
    help='Use existing story JSON file',
    default=None,
    type=click.Path(exists=True)
)
@click.option(
    '--output',
    '-o',
    help='Output directory',
    default=None,
    type=click.Path()
)
@click.option(
    '--dry-run',
    is_flag=True,
    help='Test without API calls'
)
@click.option(
    '--debug',
    is_flag=True,
    help='Keep temporary files for debugging'
)
def generate(
    title: Optional[str],
    duration: int,
    template: str,
    language: str,
    story_file: Optional[str],
    output: Optional[str],
    dry_run: bool,
    debug: bool
):
    """
    Generate a complete bedtime story video.
    
    Examples:
    
        # Generate with auto title
        python main.py generate
        
        # Custom title
        python main.py generate --title "Uzaydaki Yıldız"
        
        # Different language
        python main.py generate --language en
        
        # Use existing story
        python main.py generate --story-file story.json
    """
    
    try:
        logger.info("🌙 Starting Bedtime Stories Generator")
        
        # Validate inputs
        if duration < 2 or duration > 15:
            click.secho("Duration must be between 2-15 minutes", fg='red')
            sys.exit(1)
        
        # Check environment
        if not os.getenv('OPENAI_API_KEY'):
            click.secho("❌ OPENAI_API_KEY not set. Please set in .env file", fg='red')
            sys.exit(1)
        
        if not os.getenv('ELEVEN_LABS_API_KEY'):
            click.secho("❌ ELEVEN_LABS_API_KEY not set. Please set in .env file", fg='red')
            sys.exit(1)
        
        # Initialize
        Paths.ensure_dirs()
        pipeline = VideoPipeline()
        
        if dry_run:
            click.secho("🔍 DRY RUN - No API calls will be made", fg='yellow')
            return
        
        # Generate video
        click.secho(f"📖 Generating bedtime story...", fg='cyan')
        click.echo(f"  Title: {title or 'Auto-generated'}")
        click.echo(f"  Duration: {duration} minutes")
        click.echo(f"  Template: {template}")
        click.echo(f"  Language: {language}")
        click.echo()
        
        video_path = pipeline.create_video(
            title=title,
            duration_minutes=duration,
            template=template,
            language=language,
            skip_story_gen=bool(story_file),
            story_file=Path(story_file) if story_file else None,
            output_dir=Path(output) if output else None
        )
        
        # Success
        click.echo()
        click.secho("✅ Video generated successfully!", fg='green', bold=True)
        click.echo(f"📁 Location: {video_path}")
        click.echo()
        click.secho("📤 Ready for YouTube upload!", fg='cyan')
        click.echo()
        
    except KeyboardInterrupt:
        click.secho("\n⚠️  Generation cancelled by user", fg='yellow')
        sys.exit(0)
    except Exception as e:
        click.secho(f"\n❌ Error: {str(e)}", fg='red')
        logger.exception(e)
        sys.exit(1)

@cli.command()
def setup():
    """
    Interactive setup wizard.
    """
    click.secho("🌙 Bedtime Stories Setup Wizard", fg='cyan', bold=True)
    click.echo()
    
    # Check Python version
    if sys.version_info < (3, 9):
        click.secho("❌ Python 3.9+ required", fg='red')
        sys.exit(1)
    
    click.secho("✅ Python version OK", fg='green')
    
    # Check FFmpeg
    import subprocess
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=5)
        click.secho("✅ FFmpeg installed", fg='green')
    except:
        click.secho("❌ FFmpeg not found. Install with:", fg='red')
        click.echo("   Ubuntu/Debian: sudo apt-get install ffmpeg")
        click.echo("   macOS: brew install ffmpeg")
        click.echo("   Windows: Download from https://ffmpeg.org/download.html")
        click.echo()
    
    # Check environment file
    env_path = Path(__file__).parent / '.env'
    if env_path.exists():
        click.secho("✅ .env file exists", fg='green')
    else:
        click.secho("⚠️  .env file not found", fg='yellow')
        click.echo("Creating from template...")
        
        env_example = Path(__file__).parent / '.env.example'
        if env_example.exists():
            import shutil
            shutil.copy(env_example, env_path)
            click.secho(f"✅ Created .env file", fg='green')
            click.echo(f"📝 Edit .env and add your API keys:")
            click.echo(f"   - OPENAI_API_KEY")
            click.echo(f"   - ELEVEN_LABS_API_KEY")
        else:
            click.secho("❌ .env.example not found", fg='red')
    
    # Install dependencies
    if click.confirm("Install Python dependencies?"):
        click.echo("Installing packages...")
        import subprocess
        result = subprocess.run(
            [sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'],
            capture_output=True
        )
        if result.returncode == 0:
            click.secho("✅ Dependencies installed", fg='green')
        else:
            click.secho("❌ Failed to install dependencies", fg='red')
            click.echo(result.stderr.decode())
    
    click.echo()
    click.secho("✅ Setup complete!", fg='green', bold=True)
    click.echo()
    click.echo("Next steps:")
    click.echo("1. Edit .env with your API keys")
    click.echo("2. Run: python main.py generate --title 'Your Story'")
    click.echo()

@cli.command()
def interactive():
    """
    Interactive story generation.
    """
    click.secho("🌙 Interactive Story Generator", fg='cyan', bold=True)
    click.echo()
    
    # Story title
    title = click.prompt(
        "Story title (press Enter for auto-generated)",
        default="",
        type=str
    )
    title = title if title.strip() else None
    
    # Duration
    duration = click.prompt(
        "Duration in minutes",
        default=5,
        type=click.IntRange(2, 15)
    )
    
    # Template
    template = click.prompt(
        "Story template",
        default="fantasy",
        type=click.Choice(['fantasy', 'adventure', 'nature', 'educational'])
    )
    
    # Language
    language = click.prompt(
        "Language",
        default="tr",
        type=click.Choice(['tr', 'en'])
    )
    
    click.echo()
    
    # Confirm
    click.echo(f"Title: {title or '(auto-generated)'}")
    click.echo(f"Duration: {duration} minutes")
    click.echo(f"Template: {template}")
    click.echo(f"Language: {'Turkish' if language == 'tr' else 'English'}")
    click.echo()
    
    if not click.confirm("Proceed with generation?"):
        click.echo("Cancelled.")
        return
    
    # Call generate command
    ctx = click.Context(generate)
    ctx.params = {
        'title': title,
        'duration': duration,
        'template': template,
        'language': language,
        'story_file': None,
        'output': None,
        'dry_run': False,
        'debug': False
    }
    generate.invoke(ctx)

@cli.command()
def config():
    """
    Show current configuration.
    """
    click.secho("🌙 Current Configuration", fg='cyan', bold=True)
    click.echo()
    
    # Load config
    conf = Config()
    
    click.echo("Environment Variables:")
    click.echo(f"  OPENAI_API_KEY: {'✅ Set' if os.getenv('OPENAI_API_KEY') else '❌ Not set'}")
    click.echo(f"  OPENAI_MODEL: {os.getenv('OPENAI_MODEL', 'gpt-4-turbo')}")
    click.echo(f"  ELEVEN_LABS_API_KEY: {'✅ Set' if os.getenv('ELEVEN_LABS_API_KEY') else '❌ Not set'}")
    click.echo(f"  ELEVEN_LABS_VOICE_ID: {os.getenv('ELEVEN_LABS_VOICE_ID', '21m00Tcm4TlvDq8ikWAM')}")
    click.echo()
    
    click.echo("Directories:")
    click.echo(f"  Output: {Paths.OUTPUT}")
    click.echo(f"  Assets: {Paths.ASSETS}")
    click.echo(f"  Logs: {Paths.LOGS}")
    click.echo()

@cli.command()
@click.option('--days', default=7, help='Days of logs to keep')
def cleanup(days: int):
    """
    Clean up temporary and old files.
    """
    click.secho("🧹 Cleanup", fg='cyan')
    
    from utils import cleanup_directory
    
    # Clean temp
    count = cleanup_directory(Paths.TEMP, recursive=True)
    click.echo(f"Removed {count} temp files")
    
    click.secho("✅ Cleanup complete", fg='green')

if __name__ == '__main__':
    cli()
