"""
Service Shopify

Gère toutes les interactions avec l'API Shopify Admin:
- Création de produits avec variantes triées
- Ajout aux collections
- Création de metafields (specs techniques)
- Upload d'images générées par IA
"""
import httpx
import re
from typing import Optional, Dict, Any, List
import logging

from app.core.config import settings
from app.models.schemas import (
    ProcessedProduct,
    ProductVariant,
)

logger = logging.getLogger(__name__)


class ShopifyService:
    """
    Service pour l'API Shopify Admin REST
    
    Documentation: https://shopify.dev/docs/api/admin-rest
    """
    
    def __init__(self):
        self.store_url = settings.SHOPIFY_STORE_URL
        self.access_token = settings.SHOPIFY_ACCESS_TOKEN
        self.api_version = settings.SHOPIFY_API_VERSION
        
        self.base_url = f"https://{self.store_url}/admin/api/{self.api_version}"
        self.headers = {
            "X-Shopify-Access-Token": self.access_token,
            "Content-Type": "application/json",
        }
    
    async def create_product(self, product: ProcessedProduct) -> Dict[str, Any]:
        """
        Crée un produit complet sur Shopify
        
        Étapes:
        1. Prépare les variantes triées
        2. Crée le produit avec images
        3. Ajoute les metafields
        4. Ajoute aux collections
        """
        if not self.access_token:
            raise Exception("Token Shopify non configuré")
        
        # Préparer les variantes
        variants_data = self._prepare_variants(product.variants, product.price_eur)
        
        # Préparer les images (max 10)
        images_data = [{"src": url} for url in product.images[:10]]
        
        # Payload produit
        product_data = {
            "product": {
                "title": product.title,
                "body_html": product.description_html,
                "vendor": product.vendor,
                "product_type": product.product_type.value,
                "handle": product.handle,
                "tags": ", ".join(product.tags),
                "status": "draft",  # Brouillon par défaut
                "published": False,
                
                # SEO
                "metafields_global_title_tag": product.title,
                "metafields_global_description_tag": product.meta_description,
                
                # Variantes et images
                "variants": variants_data,
                "images": images_data,
                "options": self._extract_options(product.variants),
            }
        }
        
        async with httpx.AsyncClient(timeout=60) as client:
            # Créer le produit
            response = await client.post(
                f"{self.base_url}/products.json",
                headers=self.headers,
                json=product_data
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Shopify error: {response.text}")
                raise Exception(f"Erreur Shopify: {response.status_code}")
            
            created = response.json().get("product", {})
            product_id = created.get("id")
            
            logger.info(f"Produit créé: {product_id}")
            
            # Ajouter metafields
            await self._create_metafields(client, product_id, product)
            
            # Ajouter aux collections
            await self._add_to_collections(client, product_id, product.collection_ids)
            
            return {
                "product_id": product_id,
                "handle": created.get("handle"),
                "admin_url": f"https://{self.store_url}/admin/products/{product_id}",
                "store_url": f"https://{self.store_url.replace('.myshopify.com', '.com')}/products/{created.get('handle')}",
            }
    
    def _prepare_variants(self, variants: List[ProductVariant], base_price: float) -> List[Dict]:
        """
        Prépare les variantes pour Shopify
        
        - Trie par couleur puis taille
        - Nettoie les valeurs d'options
        - Applique les prix
        """
        if not variants:
            return [{
                "title": "Default",
                "price": str(base_price),
                "sku": "DEFAULT",
                "inventory_management": "shopify",
                "inventory_quantity": 100,
                "requires_shipping": True,
            }]
        
        # Trier les variantes
        sorted_variants = sorted(
            variants,
            key=lambda v: (v.option1_value or "", v.option2_value or "")
        )
        
        variants_data = []
        for v in sorted_variants:
            price = v.price if v.price > 0 else base_price
            
            # Nettoyer les options
            opt1 = self._clean_option(v.option1_value)
            opt2 = self._clean_option(v.option2_value) if v.option2_value else None
            
            variant = {
                "title": f"{opt1}" + (f" / {opt2}" if opt2 else ""),
                "price": str(price),
                "sku": v.sku or v.aliexpress_sku_id or "",
                "option1": opt1,
                "inventory_management": "shopify",
                "inventory_quantity": v.inventory_quantity,
                "requires_shipping": True,
            }
            
            if opt2:
                variant["option2"] = opt2
            
            if v.compare_at_price and v.compare_at_price > price:
                variant["compare_at_price"] = str(v.compare_at_price)
            
            variants_data.append(variant)
        
        return variants_data
    
    def _clean_option(self, value: str) -> str:
        """Nettoie une valeur d'option"""
        if not value:
            return "Standard"
        
        # Enlever codes techniques
        cleaned = re.sub(r'\s*\d+x\d+\s*', ' ', value)
        cleaned = re.sub(r'\s*#\d+\s*', '', cleaned)
        cleaned = cleaned.strip()
        
        return cleaned.title() if cleaned else value.title()
    
    def _extract_options(self, variants: List[ProductVariant]) -> List[Dict]:
        """Extrait les options uniques des variantes"""
        if not variants:
            return [{"name": "Title"}]
        
        options = []
        
        if any(v.option1_name for v in variants):
            options.append({"name": variants[0].option1_name or "Option 1"})
        
        if any(v.option2_name for v in variants):
            opt2_name = next((v.option2_name for v in variants if v.option2_name), "Option 2")
            options.append({"name": opt2_name})
        
        return options if options else [{"name": "Title"}]
    
    async def _create_metafields(self, client: httpx.AsyncClient, product_id: int, product: ProcessedProduct):
        """Crée les metafields pour les specs techniques"""
        metafields = []
        
        # Specs HTML
        if product.specs_html:
            metafields.append({
                "namespace": "luxarmonie",
                "key": "specifications_html",
                "value": product.specs_html,
                "type": "multi_line_text_field",
            })
        
        # URL source
        if product.source_url:
            metafields.append({
                "namespace": "luxarmonie",
                "key": "source_url",
                "value": product.source_url,
                "type": "single_line_text_field",
            })
        
        # ID AliExpress
        metafields.append({
            "namespace": "luxarmonie",
            "key": "aliexpress_id",
            "value": product.aliexpress_id,
            "type": "single_line_text_field",
        })
        
        # Créer chaque metafield
        for mf in metafields:
            try:
                await client.post(
                    f"{self.base_url}/products/{product_id}/metafields.json",
                    headers=self.headers,
                    json={"metafield": mf}
                )
            except Exception as e:
                logger.warning(f"Erreur metafield {mf['key']}: {e}")
    
    async def _add_to_collections(self, client: httpx.AsyncClient, product_id: int, collection_ids: List[int]):
        """Ajoute le produit aux collections"""
        for collection_id in collection_ids:
            try:
                await client.post(
                    f"{self.base_url}/collects.json",
                    headers=self.headers,
                    json={
                        "collect": {
                            "product_id": product_id,
                            "collection_id": collection_id,
                        }
                    }
                )
            except Exception as e:
                logger.warning(f"Erreur collection {collection_id}: {e}")
    
    async def publish_product(self, product_id: int) -> bool:
        """Publie un produit (draft → active)"""
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.put(
                f"{self.base_url}/products/{product_id}.json",
                headers=self.headers,
                json={"product": {"status": "active", "published": True}}
            )
            return response.status_code == 200
    
    async def get_product(self, product_id: int) -> Dict:
        """Récupère un produit"""
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self.base_url}/products/{product_id}.json",
                headers=self.headers
            )
            return response.json().get("product", {})
    
    async def search_products(self, query: str = "", limit: int = 50) -> List[Dict]:
        """Liste les produits"""
        async with httpx.AsyncClient(timeout=30) as client:
            params = {"limit": limit}
            if query:
                params["title"] = query
            
            response = await client.get(
                f"{self.base_url}/products.json",
                headers=self.headers,
                params=params
            )
            return response.json().get("products", [])
    
    async def upload_image(self, product_id: int, image_url: str, alt: str = "") -> Dict:
        """Ajoute une image générée par IA à un produit"""
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.base_url}/products/{product_id}/images.json",
                headers=self.headers,
                json={"image": {"src": image_url, "alt": alt}}
            )
            return response.json().get("image", {})


# Singleton
_service: Optional[ShopifyService] = None


def get_shopify_service() -> ShopifyService:
    global _service
    if _service is None:
        _service = ShopifyService()
    return _service
