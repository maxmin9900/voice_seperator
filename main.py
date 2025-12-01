

import sys
from pathlib import Path

# Add src directory to Python path for imports
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

# Import FastAPI application
from src.api import app

if __name__ == "__main__":
    import uvicorn
    
    print("🎵 Starting Voice Separator...")
    print("📁 Organized structure: src/core + src/api")
    print("🚀 Access: http://localhost:7777")
    print("📖 API Docs: http://localhost:7777/docs")
    print("🔍 Health Check: http://localhost:7777/health")
    
    uvicorn.run(
        "main:app", 
        host="0.0.0.0", 
        port=7777, 
        reload=True,
        reload_dirs=["src", "templates", "static"]
    )
