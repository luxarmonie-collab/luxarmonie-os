"""
Luxarmonie OS - Backend API

Application FastAPI principale
Déployable sur Railway

Endpoints:
- /api/products/* - Import produits AliExpress → Shopify
- /api/creative/* - Génération créative IA
- /health - Health check
- /api/status - Statut des connexions API
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import time

from app.core.config import settings
from app.api.routes import products, creative

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## Luxarmonie OS - Backend API

Système de gestion e-commerce pour luminaires haut de gamme.

### Fonctionnalités

- **Import Produits**: Scraping AliExpress → Génération SEO → Push Shopify
- **Studio Créatif**: Génération de vidéos et images publicitaires IA
- **Multi-Engine IA**: Kling, Runway, Luma (vidéo) + FLUX, Ideogram, Leonardo (image)

### Documentation

- `/docs` - Swagger UI
- `/redoc` - ReDoc
    """,
)

# CORS pour le frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "https://*.vercel.app",
        "https://*.railway.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware timing
@app.middleware("http")
async def add_timing(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    response.headers["X-Process-Time"] = str(time.time() - start)
    return response


# Gestionnaire d'erreurs
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Erreur: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "Erreur interne",
            "error": str(exc) if settings.DEBUG else "Internal Server Error"
        }
    )


# Routes
app.include_router(products.router, prefix="/api")
app.include_router(creative.router, prefix="/api")


# Endpoints de base
@app.get("/")
async def root():
    """Page d'accueil"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    """Health check pour Railway"""
    return {"status": "healthy", "version": settings.APP_VERSION}


@app.get("/api/status")
async def api_status():
    """Statut des connexions API"""
    return {
        "shopify": {
            "configured": bool(settings.SHOPIFY_ACCESS_TOKEN),
            "store": settings.SHOPIFY_STORE_URL,
        },
        "video_engines": {
            "kling": bool(settings.KLING_API_KEY),
            "runway": bool(settings.RUNWAY_API_KEY),
            "luma": bool(settings.LUMA_API_KEY),
        },
        "image_engines": {
            "flux": bool(settings.REPLICATE_API_TOKEN),
            "ideogram": bool(settings.IDEOGRAM_API_KEY),
            "leonardo": bool(settings.LEONARDO_API_KEY),
        },
        "text_generation": {
            "gemini": bool(settings.GEMINI_API_KEY),
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
