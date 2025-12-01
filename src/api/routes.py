import os
import tempfile
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI instance
app = FastAPI(
    title="Voice Separator", 
    description="Voice separation using Demucs",
    version="1.0.0"
    
)


project_root = Path(__file__).parent.parent.parent
output_dir = project_root / "static" / "output"
output_dir.mkdir(parents=True, exist_ok=True)


app.mount("/static", StaticFiles(directory=str(project_root / "static")), name="static")


templates = Jinja2Templates(directory=str(project_root / "templates"))


ALLOWED_AUDIO_FORMATS = {
    "audio/mpeg",  # MP3
    "audio/wav",   # WAV
    "audio/x-wav", # WAV alternative
    "audio/flac",  # FLAC
    "audio/mp4",   # M4A
    "audio/aac",   # AAC
}


ALLOWED_EXTENSIONS = {".mp3", ".wav", ".flac", ".m4a", ".aac"}


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Main application page"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/stems")
async def get_available_stems():
  
    from src.core import AVAILABLE_STEMS, AudioSeparator
    
    return {
        "success": True,
        "stems": AVAILABLE_STEMS,
        "default_selection": ["vocals"],
        "recommendations": {
            "fast": ["vocals"],
            "karaoke": ["vocals", "instrumental"],
            "full": ["drums", "bass", "other", "vocals"]
        }
    }


@app.post("/api/separate")
async def separate_audio(
    file: UploadFile = File(...),
    stems: str = Form(default="vocals"),  
    model: str = Form(default="mdx_extra_q")
):
   
    try:
        
        from src.core import separate_audio as core_separate_audio, AVAILABLE_STEMS, get_audio_separator
       
        SUPPORTED_MODELS = ["mdx_extra_q", "mdx", "htdemucs", "htdemucs_ft"]
        if model not in SUPPORTED_MODELS:
            raise HTTPException(status_code=400, detail=f"Invalid model: {model}. Supported: {SUPPORTED_MODELS}")
        
       
        if file.content_type not in ALLOWED_AUDIO_FORMATS:
           
            file_extension = Path(file.filename).suffix.lower()
            if file_extension not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported file format. Use: {', '.join(ALLOWED_EXTENSIONS)}"
                )
        
        
        selected_stems = [stem.strip() for stem in stems.split(",") if stem.strip()]
        if not selected_stems:
            selected_stems = ["vocals"]  # Default
        
        
        invalid_stems = [stem for stem in selected_stems if stem not in AVAILABLE_STEMS]
        if invalid_stems:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid stems: {invalid_stems}. Available: {list(AVAILABLE_STEMS.keys())}"
            )
        
        logger.info(f"Processing file: {file.filename} with stems: {selected_stems}")
        
    
        try:
            separator = get_audio_separator(model)
        except Exception as e:
            logger.error(f"Model/device error: {e}")
            raise HTTPException(status_code=400, detail=str(e))
        
    
        processing_time = separator.estimate_processing_time(selected_stems)
        logger.info(f"Estimated processing time: {processing_time}")
        
      
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp_file:
            try:
              
                content = await file.read()
                temp_file.write(content)
                temp_file.flush()
                
                temp_file_path = temp_file.name
                
                logger.info("File saved temporarily, starting separation...")
                
           
                result_paths = separator.separate_stems(temp_file_path, selected_stems)
                
                logger.info("Separation completed successfully!")
                
             
                base_url = "/"
                files_data = {}
                
                for stem, path in result_paths.items():
                    stem_info = AVAILABLE_STEMS[stem]
                    files_data[stem] = {
                        "url": f"{base_url}{path}",
                        "filename": Path(path).name,
                        "name": stem_info["name"],
                        "icon": stem_info["icon"]
                    }
                
                return {
                    "success": True,
                    "message": "Separation completed successfully!",
                    "files": files_data,
                    "processing_time": processing_time,
                    "stems_processed": selected_stems
                }
                
            finally:
              
                try:
                    os.unlink(temp_file_path)
                    logger.info("Temporary file removed")
                except OSError as e:
                    logger.warning(f"Error removing temporary file: {e}")
                    
    except HTTPException:
     
        raise
    except Exception as e:
        logger.error(f"Error during processing: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )





@app.get("/health")
async def health_check():
   
    return {"status": "healthy", "message": "Voice Separator API is running"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=7777,
        reload=True,
        timeout_keep_alive=1200, 
        timeout_graceful_shutdown=1200,  
    )
