"""
Routes API - Import Produits

Endpoints:
- POST /products/import - Import complet AliExpress → Shopify
- POST /products/import/preview - Preview sans push Shopify
- POST /products/import/bulk - Import en masse (background)
- GET /products/catalog - Liste produits Shopify
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
import logging

from app.services.aliexpress import scrape_aliexpress_product
from app.services.content_generator import process_product
from app.services.shopify import get_shopify_service
from app.models.schemas import ProductImportResponse, APIResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/products", tags=["Products"])


class ImportRequest(BaseModel):
    """Requête d'import produit"""
    aliexpress_url: str
    auto_publish: bool = False
    skip_shopify: bool = False


class BulkImportRequest(BaseModel):
    """Import en masse"""
    urls: List[str]
    auto_publish: bool = False


@router.post("/import", response_model=ProductImportResponse)
async def import_product(request: ImportRequest):
    """
    Importe un produit depuis AliExpress vers Shopify
    
    Pipeline:
    1. Scrape AliExpress (Playwright)
    2. Génère contenu SEO (Gemini)
    3. Calcule prix (barème)
    4. Détermine collections
    5. Push Shopify (optionnel)
    """
    try:
        # 1. Scraper
        logger.info(f"Scraping: {request.aliexpress_url}")
        scraped = await scrape_aliexpress_product(request.aliexpress_url)
        
        # 2. Traiter
        logger.info(f"Traitement: {scraped.aliexpress_id}")
        processed = await process_product(scraped)
        
        result = ProductImportResponse(
            success=True,
            message="Produit analysé avec succès",
            scraped_product=scraped,
            processed_product=processed,
        )
        
        # 3. Push Shopify
        if not request.skip_shopify:
            try:
                shopify = get_shopify_service()
                shopify_result = await shopify.create_product(processed)
                
                result.shopify_product_id = shopify_result["product_id"]
                result.shopify_product_url = shopify_result["admin_url"]
                
                if request.auto_publish:
                    await shopify.publish_product(shopify_result["product_id"])
                    result.message = "Produit importé et publié"
                else:
                    result.message = "Produit importé en brouillon"
                    
            except Exception as e:
                logger.error(f"Erreur Shopify: {e}")
                result.errors.append(f"Erreur Shopify: {str(e)}")
        
        return result
        
    except Exception as e:
        logger.exception(f"Erreur import: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/import/preview")
async def preview_import(request: ImportRequest):
    """Preview sans push Shopify"""
    request.skip_shopify = True
    return await import_product(request)


@router.post("/import/bulk")
async def bulk_import(request: BulkImportRequest, background_tasks: BackgroundTasks):
    """Import en masse (asynchrone)"""
    background_tasks.add_task(process_bulk, request.urls, request.auto_publish)
    return APIResponse(success=True, message=f"Import de {len(request.urls)} produits lancé")


async def process_bulk(urls: List[str], auto_publish: bool):
    """Traitement bulk en background"""
    for url in urls:
        try:
            req = ImportRequest(aliexpress_url=url, auto_publish=auto_publish)
            await import_product(req)
        except Exception as e:
            logger.error(f"Erreur bulk {url}: {e}")


@router.get("/catalog")
async def get_catalog(limit: int = 50):
    """Liste les produits Shopify"""
    try:
        shopify = get_shopify_service()
        products = await shopify.search_products("", limit=limit)
        return APIResponse(success=True, data=products)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
