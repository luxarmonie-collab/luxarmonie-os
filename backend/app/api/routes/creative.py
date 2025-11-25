"""
Routes API - Studio Créatif

Endpoints:
- POST /creative/video/generate - Génère une vidéo
- POST /creative/image/generate - Génère une image
- GET /creative/styles - Liste les styles disponibles
- GET /creative/video/engines - Liste les moteurs vidéo
- GET /creative/image/engines - Liste les moteurs image
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
import logging

from app.services.video_generator import generate_video, generate_video_all_engines, VideoEngine
from app.services.image_generator import generate_image, generate_image_all_engines, ImageEngine
from app.models.schemas import (
    VideoGenerationRequest,
    ImageGenerationRequest,
    GenerationResult,
    StylePreset,
    STYLE_PROMPTS,
    APIResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/creative", tags=["Creative Studio"])


# ============================================================
# MODÈLES DE REQUÊTE
# ============================================================

class VideoRequest(BaseModel):
    """Requête génération vidéo"""
    product_image_url: str
    product_title: str
    style: StylePreset = StylePreset.MODERNE
    engine: VideoEngine = VideoEngine.KLING
    duration_seconds: int = 5
    camera_motion: str = "slow_zoom_in"
    custom_prompt: Optional[str] = None
    aspect_ratio: str = "16:9"
    compare_all: bool = False


class ImageRequest(BaseModel):
    """Requête génération image"""
    product_image_url: str
    product_title: str
    style: StylePreset = StylePreset.MODERNE
    engine: ImageEngine = ImageEngine.FLUX
    resolution: str = "1024x1024"
    num_images: int = 1
    style_strength: float = 0.7
    custom_prompt: Optional[str] = None
    aspect_ratio: str = "1:1"
    compare_all: bool = False


# ============================================================
# ROUTES VIDÉO
# ============================================================

@router.post("/video/generate", response_model=GenerationResult)
async def generate_video_endpoint(request: VideoRequest):
    """
    Génère une vidéo publicitaire
    
    Moteurs:
    - kling: Kling AI 2.1 (cinématique)
    - runway: Runway Gen-4 (cohérence)
    - luma: Luma Dream Machine (rapide)
    """
    try:
        gen_request = VideoGenerationRequest(
            product_image_url=request.product_image_url,
            product_title=request.product_title,
            style=request.style,
            engine=request.engine,
            duration_seconds=request.duration_seconds,
            camera_motion=request.camera_motion,
            custom_prompt=request.custom_prompt,
            aspect_ratio=request.aspect_ratio,
        )
        
        if request.compare_all:
            results = await generate_video_all_engines(gen_request)
            return APIResponse(success=True, message="Multi-engine terminé", data=results)
        
        return await generate_video(gen_request)
        
    except Exception as e:
        logger.exception(f"Erreur vidéo: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/video/engines")
async def list_video_engines():
    """Liste les moteurs vidéo"""
    return {
        "engines": [
            {
                "id": "kling",
                "name": "Kling AI 2.1",
                "description": "Meilleur pour vidéos cinématiques. Jusqu'à 2min en 1080p.",
                "strengths": ["Cinématique", "Contrôle caméra", "Qualité pro"],
                "speed": "2-5 min",
            },
            {
                "id": "runway",
                "name": "Runway Gen-4",
                "description": "Excellent pour cohérence produit.",
                "strengths": ["Cohérence", "4K upscale", "Motion control"],
                "speed": "3-5 min",
            },
            {
                "id": "luma",
                "name": "Luma Dream Machine",
                "description": "Rapide et élégant.",
                "strengths": ["Rapidité", "Esthétique", "Simple"],
                "speed": "1-2 min",
            },
        ]
    }


# ============================================================
# ROUTES IMAGE
# ============================================================

@router.post("/image/generate", response_model=GenerationResult)
async def generate_image_endpoint(request: ImageRequest):
    """
    Génère une image publicitaire
    
    Moteurs:
    - flux: FLUX Pro (photoréalisme)
    - ideogram: Ideogram 3.0 (texte parfait)
    - leonardo: Leonardo AI (all-in-one)
    """
    try:
        gen_request = ImageGenerationRequest(
            product_image_url=request.product_image_url,
            product_title=request.product_title,
            style=request.style,
            engine=request.engine,
            resolution=request.resolution,
            num_images=request.num_images,
            style_strength=request.style_strength,
            custom_prompt=request.custom_prompt,
            aspect_ratio=request.aspect_ratio,
        )
        
        if request.compare_all:
            results = await generate_image_all_engines(gen_request)
            return APIResponse(success=True, message="Multi-engine terminé", data=results)
        
        return await generate_image(gen_request)
        
    except Exception as e:
        logger.exception(f"Erreur image: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/image/engines")
async def list_image_engines():
    """Liste les moteurs image"""
    return {
        "engines": [
            {
                "id": "flux",
                "name": "FLUX Pro",
                "description": "Leader photoréalisme.",
                "strengths": ["Photoréalisme #1", "Éclairage", "Détails"],
            },
            {
                "id": "ideogram",
                "name": "Ideogram 3.0",
                "description": "Excellent pour texte.",
                "strengths": ["Texte parfait", "Graphisme", "Composition"],
            },
            {
                "id": "leonardo",
                "name": "Leonardo AI",
                "description": "Plateforme all-in-one.",
                "strengths": ["Polyvalent", "PhotoReal", "Styles variés"],
            },
        ]
    }


# ============================================================
# ROUTES COMMUNES
# ============================================================

@router.get("/styles")
async def list_styles():
    """Liste les styles d'ambiance"""
    return {
        "styles": [
            {
                "id": style.value,
                "name": config["name"],
                "colors": config.get("color_palette", []),
            }
            for style, config in STYLE_PROMPTS.items()
        ]
    }


@router.get("/camera-motions")
async def list_camera_motions():
    """Liste les mouvements de caméra"""
    return {
        "motions": [
            {"id": "slow_zoom_in", "name": "Zoom avant lent"},
            {"id": "slow_zoom_out", "name": "Zoom arrière lent"},
            {"id": "pan_left", "name": "Travelling gauche"},
            {"id": "pan_right", "name": "Travelling droit"},
            {"id": "orbit", "name": "Orbite 360°"},
            {"id": "static", "name": "Statique"},
        ]
    }
