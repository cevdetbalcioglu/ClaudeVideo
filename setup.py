#!/usr/bin/env python3
"""
Setup script for Bedtime Stories pipeline.
Run: python setup.py
"""

import os
import sys
import shutil
from pathlib import Path

def main():
    print("🌙 Bedtime Stories - Setup")
    print("=" * 50)
    print()
    
    # Get project root
    project_root = Path(__file__).parent
    
    # Check Python version
    if sys.version_info < (3, 9):
        print("❌ Python 3.9+ required")
        sys.exit(1)
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}")
    print()
    
    # Create directories
    print("📁 Creating directories...")
    dirs = [
        project_root / "config",
        project_root / "src",
        project_root / "templates",
        project_root / "output" / "videos",
        project_root / "output" / "assets",
        project_root / "output" / "temp",
        project_root / "output" / "logs"
    ]
    
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
        print(f"  ✅ {d.name}")
    print()
    
    # Setup .env if needed
    print("🔑 Environment Variables")
    env_file = project_root / ".env"
    env_example = project_root / ".env.example"
    
    if not env_file.exists() and env_example.exists():
        shutil.copy(env_example, env_file)
        print(f"✅ Created .env from template")
        print(f"📝 Edit .env and add:")
        print(f"   - OPENAI_API_KEY=sk-...")
        print(f"   - ELEVEN_LABS_API_KEY=...")
    elif env_file.exists():
        print(f"✅ .env already exists")
    else:
        print(f"⚠️  Please create .env file manually")
    print()
    
    # Check FFmpeg
    print("🎬 Checking FFmpeg...")
    try:
        import subprocess
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            timeout=5
        )
        if result.returncode == 0:
            print("✅ FFmpeg installed")
        else:
            print("❌ FFmpeg found but not working")
    except FileNotFoundError:
        print("❌ FFmpeg not found")
        print("   Install with: sudo apt-get install ffmpeg")
        print("   Or: brew install ffmpeg")
    print()
    
    # Install dependencies
    print("📦 Installing Dependencies")
    print("Run: pip install -r requirements.txt")
    print()
    
    # Create __init__.py files
    print("📝 Creating package files...")
    init_file = project_root / "src" / "__init__.py"
    init_file.touch()
    print(f"✅ src/__init__.py")
    print()
    
    # Summary
    print("=" * 50)
    print("✅ Setup Complete!")
    print()
    print("Next steps:")
    print("1. Edit .env with your API keys")
    print("2. Run: pip install -r requirements.txt")
    print("3. Run: python main.py --help")
    print()
    print("Quick start:")
    print("  python main.py generate --title 'My Story'")
    print()

if __name__ == "__main__":
    main()
