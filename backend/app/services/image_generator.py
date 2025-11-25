"""
Service de génération d'images IA

Supporte 3 moteurs:
- FLUX Pro (via Replicate): Meilleur photoréalisme
- Ideogram 3.0: Excellent pour texte + produit
- Leonardo AI: All-in-one avec modèles variés

Principe clé: NE PAS déformer le produit
Les prompts sont optimisés pour préserver l'apparence du luminaire
"""
import httpx
import replicate
import asyncio
import time
import base64
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod
import logging

from app.core.config import settings
from app.models.schemas import (
    ImageGenerationRequest,
    GenerationResult,
    ImageEngine,
    StylePreset,
    STYLE_PROMPTS,
)

logger = logging.getLogger(__name__)


class ImageGeneratorBase(ABC):
    """Classe de base pour tous les générateurs d'images"""
    
    @abstractmethod
    async def generate(self, request: ImageGenerationRequest) -> GenerationResult:
        pass
    
    def build_prompt(self, request: ImageGenerationRequest) -> str:
        """
        Construit le prompt optimisé pour mise en scène produit
        
        IMPORTANT: Le prompt insiste sur le fait de NE PAS modifier le produit
        Seul l'environnement change
        """
        style = STYLE_PROMPTS.get(request.style, STYLE_PROMPTS[StylePreset.MODERNE])
        
        prompt = f"""Professional product photography of a premium lighting fixture "{request.product_title}".
The fixture is placed in a {style['prompt']}.
The lighting fixture must remain EXACTLY as shown in the reference image - do not modify, distort or reimagine it.
Only change the background and environment around the product.
Soft studio lighting highlighting the product, photorealistic, 
8k resolution, architectural digest quality, luxury interior magazine style.
Sharp focus on the product, subtle depth of field on the background."""

        if request.custom_prompt:
            prompt += f"\nAdditional styling: {request.custom_prompt}"
        
        return prompt
    
    def build_negative_prompt(self) -> str:
        """Prompt négatif pour éviter les déformations"""
        return """blurry, distorted, deformed, low quality, pixelated, 
artificial, fake looking, oversaturated, cartoon, illustration, 
modified product, different product, wrong product, 
watermark, text, logo"""


class FluxGenerator(ImageGeneratorBase):
    """
    FLUX Pro via Replicate
    
    Forces:
    - Photoréalisme #1 selon benchmarks 2025
    - Excellent pour éclairage et textures
    - FLUX Kontext pour image-to-image
    
    API: https://replicate.com/black-forest-labs
    """
    
    def __init__(self):
        self.api_token = settings.REPLICATE_API_TOKEN
        if self.api_token:
            import os
            os.environ["REPLICATE_API_TOKEN"] = self.api_token
    
    async def generate(self, request: ImageGenerationRequest) -> GenerationResult:
        start = time.time()
        
        if not self.api_token:
            return GenerationResult(success=False, engine="flux", error="Token Replicate non configuré")
        
        prompt = self.build_prompt(request)
        
        try:
            # FLUX Kontext Pro pour image-to-image (préserve le produit)
            if request.product_image_url:
                output = await asyncio.to_thread(
                    replicate.run,
                    "black-forest-labs/flux-kontext-pro",
                    input={
                        "prompt": prompt,
                        "image_url": request.product_image_url,
                        "aspect_ratio": request.aspect_ratio,
                        "output_format": "png",
                        "safety_tolerance": 2,
                        "prompt_upsampling": True,
                    }
                )
            else:
                # FLUX Pro standard pour text-to-image
                width, height = 1024, 1024
                try:
                    width, height = map(int, request.resolution.split("x"))
                except:
                    pass
                
                output = await asyncio.to_thread(
                    replicate.run,
                    "black-forest-labs/flux-pro",
                    input={
                        "prompt": prompt,
                        "width": width,
                        "height": height,
                        "num_outputs": request.num_images,
                        "output_format": "png",
                        "guidance": 3.5,
                    }
                )
            
            # Extraire les URLs
            if isinstance(output, list):
                urls = [str(url) for url in output]
            else:
                urls = [str(output)]
            
            return GenerationResult(
                success=True,
                engine="flux",
                media_url=urls[0] if urls else None,
                media_urls=urls,
                prompt_used=prompt,
                generation_time_seconds=time.time() - start,
            )
            
        except Exception as e:
            logger.error(f"FLUX error: {e}")
            return GenerationResult(success=False, engine="flux", error=str(e), prompt_used=prompt)


class IdeogramGenerator(ImageGeneratorBase):
    """
    Ideogram 3.0
    
    Forces:
    - Rendu texte parfait (logos, signage)
    - Excellent pour product shots avec branding
    - Compositions professionnelles
    
    API: https://ideogram.ai/api
    """
    
    def __init__(self):
        self.api_key = settings.IDEOGRAM_API_KEY
        self.base_url = settings.IDEOGRAM_API_URL
        self.headers = {
            "Api-Key": self.api_key,
            "Content-Type": "application/json",
        }
    
    async def generate(self, request: ImageGenerationRequest) -> GenerationResult:
        start = time.time()
        
        if not self.api_key:
            return GenerationResult(success=False, engine="ideogram", error="Clé API Ideogram non configurée")
        
        prompt = self.build_prompt(request)
        
        # Mapping aspect ratio
        aspect_map = {
            "16:9": "ASPECT_16_9",
            "9:16": "ASPECT_9_16",
            "1:1": "ASPECT_1_1",
            "4:3": "ASPECT_4_3",
        }
        
        payload = {
            "image_request": {
                "prompt": prompt,
                "negative_prompt": self.build_negative_prompt(),
                "aspect_ratio": aspect_map.get(request.aspect_ratio, "ASPECT_1_1"),
                "model": "V_3",
                "magic_prompt_option": "AUTO",
                "style_type": "REALISTIC",
            }
        }
        
        # Si image de référence
        if request.product_image_url:
            try:
                async with httpx.AsyncClient() as client:
                    img_resp = await client.get(request.product_image_url)
                    if img_resp.status_code == 200:
                        img_b64 = base64.b64encode(img_resp.content).decode()
                        payload["image_request"]["image"] = {"data": img_b64}
                        payload["image_request"]["image_weight"] = request.style_strength
            except:
                pass
        
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                response = await client.post(
                    f"{self.base_url}/generate",
                    headers=self.headers,
                    json=payload
                )
                response.raise_for_status()
                data = response.json()
                
                urls = [img.get("url") for img in data.get("data", []) if img.get("url")]
                
                return GenerationResult(
                    success=True,
                    engine="ideogram",
                    media_url=urls[0] if urls else None,
                    media_urls=urls,
                    prompt_used=prompt,
                    generation_time_seconds=time.time() - start,
                )
                
        except Exception as e:
            logger.error(f"Ideogram error: {e}")
            return GenerationResult(success=False, engine="ideogram", error=str(e), prompt_used=prompt)


class LeonardoGenerator(ImageGeneratorBase):
    """
    Leonardo AI
    
    Forces:
    - Plateforme all-in-one
    - Nano Banana: excellent réalisme
    - PhotoReal v2: mode photoréaliste
    
    API: https://leonardo.ai/
    """
    
    def __init__(self):
        self.api_key = settings.LEONARDO_API_KEY
        self.base_url = settings.LEONARDO_API_URL
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        # Modèle par défaut: Nano Banana (meilleur réalisme)
        self.model_id = "6b645e3a-d64f-4341-a6d8-7a3690fbf042"
    
    async def generate(self, request: ImageGenerationRequest) -> GenerationResult:
        start = time.time()
        
        if not self.api_key:
            return GenerationResult(success=False, engine="leonardo", error="Clé API Leonardo non configurée")
        
        prompt = self.build_prompt(request)
        
        width, height = 1024, 1024
        try:
            width, height = map(int, request.resolution.split("x"))
        except:
            pass
        
        payload = {
            "prompt": prompt,
            "negative_prompt": self.build_negative_prompt(),
            "modelId": self.model_id,
            "width": width,
            "height": height,
            "num_images": request.num_images,
            "guidance_scale": 7,
            "photoReal": True,
            "photoRealVersion": "v2",
            "presetStyle": "CINEMATIC",
            "alchemy": True,
        }
        
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                # Créer la génération
                response = await client.post(
                    f"{self.base_url}/generations",
                    headers=self.headers,
                    json=payload
                )
                response.raise_for_status()
                gen_id = response.json().get("sdGenerationJob", {}).get("generationId")
                
                if not gen_id:
                    raise Exception("Pas de generation_id")
                
                # Polling
                result = await self._poll(client, gen_id)
                
                images = result.get("generations_by_pk", {}).get("generated_images", [])
                urls = [img.get("url") for img in images if img.get("url")]
                
                return GenerationResult(
                    success=True,
                    engine="leonardo",
                    media_url=urls[0] if urls else None,
                    media_urls=urls,
                    prompt_used=prompt,
                    generation_time_seconds=time.time() - start,
                )
                
        except Exception as e:
            logger.error(f"Leonardo error: {e}")
            return GenerationResult(success=False, engine="leonardo", error=str(e), prompt_used=prompt)
    
    async def _poll(self, client: httpx.AsyncClient, gen_id: str, max_wait: int = 120) -> Dict:
        start = time.time()
        while time.time() - start < max_wait:
            response = await client.get(f"{self.base_url}/generations/{gen_id}", headers=self.headers)
            data = response.json()
            status = data.get("generations_by_pk", {}).get("status")
            if status == "COMPLETE":
                return data
            elif status == "FAILED":
                raise Exception("Failed")
            await asyncio.sleep(2)
        raise Exception("Timeout")


# ============================================================
# FACTORY ET FONCTIONS UTILITAIRES
# ============================================================

def get_image_generator(engine: ImageEngine) -> ImageGeneratorBase:
    """Retourne le générateur approprié"""
    generators = {
        ImageEngine.FLUX: FluxGenerator,
        ImageEngine.IDEOGRAM: IdeogramGenerator,
        ImageEngine.LEONARDO: LeonardoGenerator,
    }
    return generators[engine]()


async def generate_image(request: ImageGenerationRequest) -> GenerationResult:
    """Génère une image avec l'engine spécifié"""
    generator = get_image_generator(request.engine)
    return await generator.generate(request)


async def generate_image_all_engines(request: ImageGenerationRequest) -> Dict[str, GenerationResult]:
    """Génère avec tous les engines en parallèle"""
    tasks = []
    for engine in ImageEngine:
        req = request.model_copy()
        req.engine = engine
        tasks.append(generate_image(req))
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    return {
        engine.value: result if not isinstance(result, Exception)
        else GenerationResult(success=False, engine=engine.value, error=str(result))
        for engine, result in zip(ImageEngine, results)
    }
