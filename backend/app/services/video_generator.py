"""
Service de génération vidéo IA

Supporte 3 moteurs:
- Kling AI 2.1: Meilleur pour vidéos cinématiques
- Runway Gen-4: Excellent pour cohérence produit
- Luma Dream Machine: Rapide et élégant

Chaque moteur a ses forces:
- Kling: Qualité ciné, contrôle caméra avancé
- Runway: Maintient l'identité produit
- Luma: Génération rapide, esthétique douce
"""
import httpx
import asyncio
import time
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod
import logging

from app.core.config import settings
from app.models.schemas import (
    VideoGenerationRequest,
    GenerationResult,
    VideoEngine,
    StylePreset,
    STYLE_PROMPTS,
)

logger = logging.getLogger(__name__)


class VideoGeneratorBase(ABC):
    """Classe de base pour tous les générateurs vidéo"""
    
    @abstractmethod
    async def generate(self, request: VideoGenerationRequest) -> GenerationResult:
        pass
    
    def build_prompt(self, request: VideoGenerationRequest) -> str:
        """
        Construit le prompt optimisé pour vidéo produit
        
        Structure:
        1. Type de shot (cinematic)
        2. Sujet (le luminaire)
        3. Environnement (style d'ambiance)
        4. Mouvement caméra
        5. Qualité technique
        """
        style = STYLE_PROMPTS.get(request.style, STYLE_PROMPTS[StylePreset.MODERNE])
        
        prompt = f"""Cinematic video of a premium lighting fixture "{request.product_title}" 
placed in a {style['prompt']}.
The lighting fixture is the hero element, perfectly lit and in sharp focus.
Camera motion: {request.camera_motion}.
Soft volumetric lighting, photorealistic, 8k quality, professional product video, 
high-end interior design magazine aesthetic."""

        if request.custom_prompt:
            prompt += f"\nAdditional direction: {request.custom_prompt}"
        
        return prompt


class KlingGenerator(VideoGeneratorBase):
    """
    Kling AI 2.1
    
    Forces:
    - Vidéos jusqu'à 2 minutes en 1080p
    - Contrôle caméra avancé (zoom, pan, orbit)
    - Excellente simulation physique
    
    API: https://docs.klingai.com/
    """
    
    def __init__(self):
        self.api_key = settings.KLING_API_KEY
        self.base_url = settings.KLING_API_URL
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
    
    async def generate(self, request: VideoGenerationRequest) -> GenerationResult:
        start = time.time()
        
        if not self.api_key:
            return GenerationResult(success=False, engine="kling", error="Clé API Kling non configurée")
        
        prompt = self.build_prompt(request)
        
        # Mapping caméra
        camera_map = {
            "slow_zoom_in": "zoom_in",
            "slow_zoom_out": "zoom_out",
            "pan_left": "pan_left",
            "pan_right": "pan_right",
            "orbit": "orbit",
            "static": "static",
        }
        
        payload = {
            "model": "kling-v2.1",
            "prompt": prompt,
            "image_url": request.product_image_url,
            "duration": request.duration_seconds,
            "fps": request.fps,
            "resolution": request.resolution,
            "camera_control": {
                "type": camera_map.get(request.camera_motion, "zoom_in"),
                "speed": "slow"
            },
            "cfg_scale": 0.7,
            "mode": "professional",
        }
        
        try:
            async with httpx.AsyncClient(timeout=300) as client:
                # Soumettre
                response = await client.post(
                    f"{self.base_url}/videos/generations",
                    headers=self.headers,
                    json=payload
                )
                response.raise_for_status()
                gen_id = response.json().get("id")
                
                # Polling
                result = await self._poll(client, gen_id)
                
                return GenerationResult(
                    success=True,
                    engine="kling",
                    media_url=result.get("video_url"),
                    thumbnail_url=result.get("thumbnail_url"),
                    prompt_used=prompt,
                    generation_time_seconds=time.time() - start,
                )
                
        except Exception as e:
            logger.error(f"Kling error: {e}")
            return GenerationResult(success=False, engine="kling", error=str(e), prompt_used=prompt)
    
    async def _poll(self, client: httpx.AsyncClient, gen_id: str, max_wait: int = 300) -> Dict:
        """Poll jusqu'à completion"""
        start = time.time()
        while time.time() - start < max_wait:
            response = await client.get(f"{self.base_url}/videos/generations/{gen_id}", headers=self.headers)
            data = response.json()
            if data.get("status") == "completed":
                return data
            elif data.get("status") == "failed":
                raise Exception(data.get("error", "Failed"))
            await asyncio.sleep(5)
        raise Exception("Timeout")


class RunwayGenerator(VideoGeneratorBase):
    """
    Runway Gen-4
    
    Forces:
    - Maintient l'identité produit entre les frames
    - Upscale 4K disponible
    - Gen-4 Turbo pour génération rapide
    
    API: https://docs.runwayml.com/
    """
    
    def __init__(self):
        self.api_key = settings.RUNWAY_API_KEY
        self.base_url = settings.RUNWAY_API_URL
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Runway-Version": "2024-09-13",
        }
    
    async def generate(self, request: VideoGenerationRequest) -> GenerationResult:
        start = time.time()
        
        if not self.api_key:
            return GenerationResult(success=False, engine="runway", error="Clé API Runway non configurée")
        
        prompt = self.build_prompt(request)
        
        payload = {
            "promptImage": request.product_image_url,
            "promptText": prompt,
            "model": "gen4",
            "duration": request.duration_seconds,
            "watermark": False,
            "options": {
                "resolution": "1080p",
                "motionAmount": 3,  # Modéré pour garder le produit stable
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=300) as client:
                response = await client.post(
                    f"{self.base_url}/v1/image_to_video",
                    headers=self.headers,
                    json=payload
                )
                response.raise_for_status()
                task_id = response.json().get("id")
                
                result = await self._poll(client, task_id)
                
                return GenerationResult(
                    success=True,
                    engine="runway",
                    media_url=result.get("output", [None])[0],
                    prompt_used=prompt,
                    generation_time_seconds=time.time() - start,
                )
                
        except Exception as e:
            logger.error(f"Runway error: {e}")
            return GenerationResult(success=False, engine="runway", error=str(e), prompt_used=prompt)
    
    async def _poll(self, client: httpx.AsyncClient, task_id: str, max_wait: int = 300) -> Dict:
        start = time.time()
        while time.time() - start < max_wait:
            response = await client.get(f"{self.base_url}/v1/tasks/{task_id}", headers=self.headers)
            data = response.json()
            if data.get("status") == "SUCCEEDED":
                return data
            elif data.get("status") in ["FAILED", "CANCELLED"]:
                raise Exception(data.get("failure", "Failed"))
            await asyncio.sleep(5)
        raise Exception("Timeout")


class LumaGenerator(VideoGeneratorBase):
    """
    Luma Dream Machine
    
    Forces:
    - Génération très rapide (1-2 min)
    - Rendu élégant et artistique
    - API simple
    
    API: https://docs.lumalabs.ai/
    """
    
    def __init__(self):
        self.api_key = settings.LUMA_API_KEY
        self.base_url = settings.LUMA_API_URL
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
    
    async def generate(self, request: VideoGenerationRequest) -> GenerationResult:
        start = time.time()
        
        if not self.api_key:
            return GenerationResult(success=False, engine="luma", error="Clé API Luma non configurée")
        
        prompt = self.build_prompt(request)
        
        payload = {
            "prompt": prompt,
            "keyframes": {
                "frame0": {
                    "type": "image",
                    "url": request.product_image_url
                }
            },
            "loop": request.loop,
            "aspect_ratio": request.aspect_ratio,
        }
        
        try:
            async with httpx.AsyncClient(timeout=180) as client:
                response = await client.post(
                    f"{self.base_url}/generations",
                    headers=self.headers,
                    json=payload
                )
                response.raise_for_status()
                gen_id = response.json().get("id")
                
                result = await self._poll(client, gen_id)
                
                return GenerationResult(
                    success=True,
                    engine="luma",
                    media_url=result.get("assets", {}).get("video"),
                    thumbnail_url=result.get("assets", {}).get("thumbnail"),
                    prompt_used=prompt,
                    generation_time_seconds=time.time() - start,
                )
                
        except Exception as e:
            logger.error(f"Luma error: {e}")
            return GenerationResult(success=False, engine="luma", error=str(e), prompt_used=prompt)
    
    async def _poll(self, client: httpx.AsyncClient, gen_id: str, max_wait: int = 180) -> Dict:
        start = time.time()
        while time.time() - start < max_wait:
            response = await client.get(f"{self.base_url}/generations/{gen_id}", headers=self.headers)
            data = response.json()
            if data.get("state") == "completed":
                return data
            elif data.get("state") == "failed":
                raise Exception(data.get("failure_reason", "Failed"))
            await asyncio.sleep(3)
        raise Exception("Timeout")


# ============================================================
# FACTORY ET FONCTIONS UTILITAIRES
# ============================================================

def get_video_generator(engine: VideoEngine) -> VideoGeneratorBase:
    """Retourne le générateur approprié"""
    generators = {
        VideoEngine.KLING: KlingGenerator,
        VideoEngine.RUNWAY: RunwayGenerator,
        VideoEngine.LUMA: LumaGenerator,
    }
    return generators[engine]()


async def generate_video(request: VideoGenerationRequest) -> GenerationResult:
    """Génère une vidéo avec l'engine spécifié"""
    generator = get_video_generator(request.engine)
    return await generator.generate(request)


async def generate_video_all_engines(request: VideoGenerationRequest) -> Dict[str, GenerationResult]:
    """Génère avec tous les engines en parallèle (pour comparaison)"""
    tasks = []
    for engine in VideoEngine:
        req = request.model_copy()
        req.engine = engine
        tasks.append(generate_video(req))
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    return {
        engine.value: result if not isinstance(result, Exception) 
        else GenerationResult(success=False, engine=engine.value, error=str(result))
        for engine, result in zip(VideoEngine, results)
    }
