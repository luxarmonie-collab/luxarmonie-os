"""
Configuration centrale Luxarmonie OS
Toutes les clés API sont lues depuis les variables d'environnement (Railway)
JAMAIS exposées côté client - sécurité maximale
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    """
    Toutes les configurations de l'application.
    Les valeurs sont lues depuis les variables d'environnement ou le fichier .env
    """
    
    # === APPLICATION ===
    APP_NAME: str = "Luxarmonie OS"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"
    
    # === SHOPIFY ===
    # Token obtenu depuis: Shopify Admin > Apps > Develop apps > Create app
    SHOPIFY_STORE_URL: str = "luxarmonie.myshopify.com"
    SHOPIFY_ACCESS_TOKEN: str = ""
    SHOPIFY_API_VERSION: str = "2024-10"
    
    # === AI - VIDEO GENERATION ===
    
    # Kling AI 2.1 - Meilleur pour vidéos cinématiques
    # Inscription: https://klingai.com/
    KLING_API_KEY: str = ""
    KLING_API_URL: str = "https://api.klingai.com/v1"
    
    # Runway Gen-4 - Excellent pour cohérence produit
    # Inscription: https://runwayml.com/
    RUNWAY_API_KEY: str = ""
    RUNWAY_API_URL: str = "https://api.runwayml.com/v1"
    
    # Luma Dream Machine - Rapide et élégant
    # Inscription: https://lumalabs.ai/
    LUMA_API_KEY: str = ""
    LUMA_API_URL: str = "https://api.lumalabs.ai/dream-machine/v1"
    
    # === AI - IMAGE GENERATION ===
    
    # FLUX Pro via Replicate - Meilleur photoréalisme
    # Token: https://replicate.com/account/api-tokens
    REPLICATE_API_TOKEN: str = ""
    
    # Ideogram 3.0 - Parfait pour texte + produit
    # API: https://ideogram.ai/api
    IDEOGRAM_API_KEY: str = ""
    IDEOGRAM_API_URL: str = "https://api.ideogram.ai/v1"
    
    # Leonardo AI - All-in-one réaliste
    # API: https://leonardo.ai/ > Dashboard > API
    LEONARDO_API_KEY: str = ""
    LEONARDO_API_URL: str = "https://cloud.leonardo.ai/api/rest/v1"
    
    # === AI - TEXT GENERATION ===
    
    # Gemini - Pour génération SEO (titres, descriptions)
    # https://aistudio.google.com/
    GEMINI_API_KEY: str = ""
    
    # OpenAI - Fallback si Gemini indisponible
    OPENAI_API_KEY: str = ""
    
    # === OPTIONNEL ===
    
    # Proxy pour scraping AliExpress (recommandé en production)
    PROXY_URL: Optional[str] = None
    
    # Storage pour médias générés
    CLOUDINARY_URL: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Singleton - charge les settings une seule fois"""
    return Settings()


# Raccourci pour import facile
settings = get_settings()
