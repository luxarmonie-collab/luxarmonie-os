"""
Service de scraping AliExpress

Ce service utilise Playwright (browser headless) pour:
1. Charger la page produit AliExpress avec tout le JavaScript
2. Extraire: titre, images, prix, variantes, specs techniques
3. Retourner un objet ScrapedProduct complet

Playwright est nécessaire car AliExpress charge beaucoup de contenu via JS.
"""
import re
import json
import asyncio
from typing import Optional, Dict, Any, List
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright, Page, Browser
import logging

from app.models.schemas import (
    ScrapedProduct, 
    ProductVariant, 
    ProductSpecs,
)
from app.core.config import settings

logger = logging.getLogger(__name__)


class AliExpressScraper:
    """
    Scraper AliExpress robuste utilisant Playwright
    
    Pourquoi Playwright et pas requests/BeautifulSoup seul?
    - AliExpress charge les données produit via JavaScript
    - Les specs techniques sont dans des onglets dynamiques
    - Les variantes sont générées côté client
    - Playwright simule un vrai navigateur
    """
    
    # Mapping des noms de specs AliExpress → nos champs
    SPECS_MAPPING = {
        # Matériaux
        "material": "materiau_principal",
        "body material": "materiau_principal",
        "shade material": "materiau_diffuseur",
        "lampshade material": "materiau_diffuseur",
        
        # Électrique
        "voltage": "tension",
        "wattage": "puissance",
        "power": "puissance",
        "light source": "type_ampoule",
        "bulb type": "type_ampoule",
        "bulb base": "culot",
        "is bulbs included": "ampoule_incluse",
        "is dimmable": "dimmable",
        "color temperature": "couleur_lumiere",
        
        # Dimensions
        "diameter": "dimensions",
        "height": "dimensions",
        "width": "dimensions",
        "weight": "poids",
        
        # Style et installation
        "style": "style",
        "finish": "finition",
        "certification": "certification",
        "ip rating": "ip_rating",
        "waterproof grade": "ip_rating",
        "installation type": "installation",
        "application": "pieces_recommandees",
    }
    
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.playwright = None
        
    async def __aenter__(self):
        """Context manager - initialise le browser"""
        await self._init_browser()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager - ferme le browser"""
        await self._close_browser()
    
    async def _init_browser(self):
        """Lance Playwright avec Chromium headless"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=[
                '--disable-blink-features=AutomationControlled',  # Évite détection bot
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]
        )
        
    async def _close_browser(self):
        """Ferme proprement le browser"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
    
    def _extract_product_id(self, url: str) -> str:
        """
        Extrait l'ID produit de différents formats d'URL AliExpress
        
        Exemples:
        - https://fr.aliexpress.com/item/1005006123456789.html
        - https://www.aliexpress.com/i/1005006123456789.html
        - https://aliexpress.com/item/1005006123456789.html?spm=...
        """
        patterns = [
            r'/item/(\d+)\.html',
            r'/i/(\d+)\.html',
            r'productId=(\d+)',
            r'/(\d+)\.html',
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        raise ValueError(f"Impossible d'extraire l'ID produit de: {url}")
    
    async def scrape_product(self, url: str) -> ScrapedProduct:
        """
        Scrape complet d'un produit AliExpress
        
        Étapes:
        1. Ouvre la page dans Chromium
        2. Attend le chargement JavaScript
        3. Scroll pour charger le contenu lazy-loaded
        4. Extrait les données JSON embarquées
        5. Parse le HTML pour les éléments restants
        """
        if not self.browser:
            await self._init_browser()
            
        product_id = self._extract_product_id(url)
        logger.info(f"Scraping produit AliExpress: {product_id}")
        
        # Créer un contexte de navigation réaliste
        context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            locale="fr-FR",
        )
        
        page = await context.new_page()
        
        try:
            # Naviguer vers la page
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)  # Attendre le JS
            
            # Scroll pour charger tout le contenu
            await self._scroll_page(page)
            
            # Extraire le HTML
            html_content = await page.content()
            
            # Extraire les données JSON embarquées dans la page
            page_data = self._extract_json_data(html_content)
            
            # Parser avec BeautifulSoup pour les éléments HTML
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Extraire chaque composant
            title = await self._extract_title(page, soup, page_data)
            images = await self._extract_images(page, soup, page_data)
            videos = await self._extract_videos(page, soup, page_data)
            price_info = self._extract_price(page_data)
            variants = await self._extract_variants(page, soup, page_data)
            specs = await self._extract_specs(page, soup, page_data)
            description = await self._extract_description(page, soup, page_data)
            category = self._extract_category(page_data)
            
            return ScrapedProduct(
                aliexpress_id=product_id,
                aliexpress_url=url,
                raw_title=title,
                raw_description_html=description,
                supplier_category=category,
                raw_price_eur=price_info["price"],
                original_price_eur=price_info.get("original_price"),
                images=images,
                videos=videos,
                variants=variants,
                specs=specs,
            )
            
        finally:
            await context.close()
    
    async def _scroll_page(self, page: Page):
        """
        Scroll la page pour déclencher le lazy loading
        AliExpress charge les images et specs au scroll
        """
        await page.evaluate("""
            async () => {
                await new Promise((resolve) => {
                    let totalHeight = 0;
                    const distance = 500;
                    const timer = setInterval(() => {
                        window.scrollBy(0, distance);
                        totalHeight += distance;
                        if (totalHeight >= document.body.scrollHeight) {
                            clearInterval(timer);
                            resolve();
                        }
                    }, 100);
                });
            }
        """)
        await asyncio.sleep(1)
        await page.evaluate("window.scrollTo(0, 0)")  # Remonter en haut
    
    def _extract_json_data(self, html: str) -> Dict[str, Any]:
        """
        Extrait les données JSON embarquées dans le JavaScript de la page
        AliExpress stocke toutes les infos produit dans window.runParams
        """
        data = {}
        
        # Chercher window.runParams qui contient tout
        match = re.search(
            r'window\.runParams\s*=\s*(\{.*?\});?\s*(?:window\.|var\s|</script>)', 
            html, 
            re.DOTALL
        )
        if match:
            try:
                data["runParams"] = json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        
        return data
    
    async def _extract_title(self, page: Page, soup: BeautifulSoup, data: Dict) -> str:
        """Extrait le titre du produit"""
        # D'abord essayer les données JSON (plus fiable)
        if "runParams" in data:
            title_module = data["runParams"].get("data", {}).get("titleModule", {})
            if title_module.get("subject"):
                return title_module["subject"]
        
        # Fallback: sélecteurs HTML
        selectors = [
            'h1[data-pl="product-title"]',
            '.product-title-text',
            'h1.title',
        ]
        
        for selector in selectors:
            try:
                element = await page.query_selector(selector)
                if element:
                    return await element.inner_text()
            except:
                pass
        
        # Dernier recours: premier h1
        h1 = soup.find('h1')
        return h1.get_text(strip=True) if h1 else "Produit sans titre"
    
    async def _extract_images(self, page: Page, soup: BeautifulSoup, data: Dict) -> List[str]:
        """Extrait toutes les images du produit en haute résolution"""
        images = []
        
        # Depuis les données JSON
        if "runParams" in data:
            image_module = data["runParams"].get("data", {}).get("imageModule", {})
            for img in image_module.get("imagePathList", []):
                if img:
                    # Convertir en haute résolution
                    img_url = img if not img.startswith("//") else "https:" + img
                    img_url = img_url.replace("_50x50", "_960x960").replace("_220x220", "_960x960")
                    images.append(img_url)
        
        # Fallback: extraire depuis le DOM
        if not images:
            img_elements = await page.query_selector_all('img[src*="alicdn"]')
            for img in img_elements[:20]:
                src = await img.get_attribute('src')
                if src and 'product' in src.lower():
                    src = src.replace("_50x50", "_960x960").replace("_220x220", "_960x960")
                    if src not in images:
                        images.append(src)
        
        return images[:15]  # Max 15 images
    
    async def _extract_videos(self, page: Page, soup: BeautifulSoup, data: Dict) -> List[str]:
        """Extrait les vidéos du produit si disponibles"""
        videos = []
        
        if "runParams" in data:
            image_module = data["runParams"].get("data", {}).get("imageModule", {})
            video_url = image_module.get("videoUrl")
            if video_url:
                videos.append(video_url)
        
        return videos
    
    def _extract_price(self, data: Dict) -> Dict[str, float]:
        """Extrait le prix actuel et le prix barré"""
        result = {"price": 0.0}
        
        if "runParams" in data:
            price_module = data["runParams"].get("data", {}).get("priceModule", {})
            
            # Prix actuel
            min_price = price_module.get("minPrice", {})
            if isinstance(min_price, dict):
                result["price"] = float(min_price.get("value", 0))
            elif isinstance(min_price, (int, float)):
                result["price"] = float(min_price)
            
            # Prix barré original
            max_price = price_module.get("maxPrice", {})
            if isinstance(max_price, dict) and max_price.get("value"):
                result["original_price"] = float(max_price.get("value", 0))
        
        return result
    
    async def _extract_variants(self, page: Page, soup: BeautifulSoup, data: Dict) -> List[ProductVariant]:
        """
        Extrait et trie les variantes du produit
        
        Problème résolu: avant les variantes étaient mélangées
        (GOLD 18cm, BLACK 24cm, GOLD 24cm...)
        Maintenant triées par couleur puis taille
        """
        variants = []
        
        if "runParams" not in data:
            return variants
            
        sku_module = data["runParams"].get("data", {}).get("skuModule", {})
        
        # Construire le mapping des propriétés (couleur, taille, etc.)
        sku_props = sku_module.get("productSKUPropertyList", [])
        prop_map = {}
        
        for prop in sku_props:
            prop_id = str(prop.get("skuPropertyId", ""))
            prop_name = prop.get("skuPropertyName", "Option")
            prop_map[prop_id] = {
                "name": prop_name,
                "values": {}
            }
            for value in prop.get("skuPropertyValues", []):
                value_id = str(value.get("propertyValueId", ""))
                value_name = value.get("propertyValueDisplayName") or str(value.get("skuPropertyValueShowOrder", ""))
                prop_map[prop_id]["values"][value_id] = value_name
        
        # Extraire chaque SKU
        sku_list = sku_module.get("skuPriceList", [])
        
        for sku in sku_list:
            sku_id = sku.get("skuId", "")
            sku_prop_ids = sku.get("skuPropIds", "").split(",")
            
            # Parser les options du SKU
            options = self._parse_sku_options(sku_prop_ids, prop_map)
            
            # Prix
            price_info = sku.get("skuVal", {})
            price = float(price_info.get("skuAmount", {}).get("value", 0))
            original_price = float(price_info.get("skuCalPrice", price))
            
            # Image spécifique à la variante
            image_url = sku.get("skuImg")
            
            variant = ProductVariant(
                sku=str(sku_id),
                option1_name=options.get("option1_name", "Option"),
                option1_value=options.get("option1_value", "Default"),
                option2_name=options.get("option2_name"),
                option2_value=options.get("option2_value"),
                option3_name=options.get("option3_name"),
                option3_value=options.get("option3_value"),
                price=price,
                compare_at_price=original_price if original_price > price else None,
                aliexpress_sku_id=str(sku_id),
                image_url=image_url,
            )
            variants.append(variant)
        
        # TRI INTELLIGENT: par option1 (couleur) puis option2 (taille)
        variants.sort(key=lambda v: (v.option1_value or "", v.option2_value or ""))
        
        return variants
    
    def _parse_sku_options(self, sku_prop_ids: List[str], prop_map: Dict) -> Dict[str, str]:
        """Parse les options d'un SKU depuis les IDs de propriétés"""
        options = {}
        option_num = 1
        
        for prop_id_value in sku_prop_ids:
            if "#" in prop_id_value:
                prop_id, value_id = prop_id_value.split("#", 1)
            else:
                prop_id = prop_id_value
                value_id = prop_id_value
            
            if prop_id in prop_map:
                prop_info = prop_map[prop_id]
                options[f"option{option_num}_name"] = prop_info["name"]
                options[f"option{option_num}_value"] = prop_info["values"].get(value_id, value_id)
                option_num += 1
                
            if option_num > 3:  # Shopify limite à 3 options
                break
                
        return options
    
    async def _extract_specs(self, page: Page, soup: BeautifulSoup, data: Dict) -> ProductSpecs:
        """
        Extrait les caractéristiques techniques COMPLÈTES
        
        Amélioration vs ancien workflow:
        - Avant: seulement quelques specs
        - Maintenant: parse le JSON + le DOM pour tout récupérer
        """
        specs = ProductSpecs()
        raw_specs = {}
        
        # Depuis les données JSON
        if "runParams" in data:
            specs_module = data["runParams"].get("data", {}).get("specsModule", {})
            for prop in specs_module.get("props", []):
                attr_name = prop.get("attrName", "").lower().strip()
                attr_value = prop.get("attrValue", "").strip()
                raw_specs[attr_name] = attr_value
        
        # Depuis le DOM (souvent plus complet)
        spec_elements = await page.query_selector_all('[class*="specification"] tr, [class*="property"] li')
        for element in spec_elements:
            try:
                text = await element.inner_text()
                if ":" in text:
                    key, value = text.split(":", 1)
                    raw_specs[key.lower().strip()] = value.strip()
            except:
                pass
        
        # Mapper vers notre modèle
        specs.raw_specs = raw_specs
        specs = self._map_specs_to_model(raw_specs, specs)
        
        return specs
    
    def _map_specs_to_model(self, raw_specs: Dict[str, str], specs: ProductSpecs) -> ProductSpecs:
        """Mappe les specs brutes vers notre modèle structuré"""
        dimensions = {}
        
        for raw_key, value in raw_specs.items():
            key_lower = raw_key.lower()
            
            # Appliquer le mapping
            for ali_key, our_field in self.SPECS_MAPPING.items():
                if ali_key in key_lower:
                    if our_field == "dimensions":
                        dimensions[raw_key] = value
                    elif our_field == "ampoule_incluse":
                        specs.ampoule_incluse = value.lower() in ["yes", "oui", "true", "1"]
                    elif our_field == "dimmable":
                        specs.dimmable = value.lower() in ["yes", "oui", "true", "1"]
                    elif our_field == "couleur_lumiere":
                        colors = re.findall(r'(\d+K|\bwarm\b|\bcool\b|\bneutral\b)', value.lower())
                        if colors:
                            specs.couleur_lumiere = colors
                    elif our_field == "pieces_recommandees":
                        rooms = [r.strip() for r in re.split(r'[,/&]', value)]
                        specs.pieces_recommandees = rooms
                    else:
                        setattr(specs, our_field, value)
                    break
            
            # Détections spécifiques luminaires
            if "led" in value.lower():
                specs.technologie_eclairage = "LED"
            if any(x in key_lower for x in ["e27", "e14", "g9", "gu10"]):
                specs.culot = value.upper()
            if "ip" in key_lower and re.search(r'ip\d+', value.lower()):
                specs.ip_rating = re.search(r'ip\d+', value.lower()).group().upper()
        
        if dimensions:
            specs.dimensions = dimensions
            
        return specs
    
    async def _extract_description(self, page: Page, soup: BeautifulSoup, data: Dict) -> str:
        """Extrait la description HTML du produit"""
        description = ""
        
        if "runParams" in data:
            desc_module = data["runParams"].get("data", {}).get("descriptionModule", {})
            desc_url = desc_module.get("descriptionUrl")
            
            if desc_url:
                # La description est souvent dans une iframe/URL séparée
                try:
                    import httpx
                    async with httpx.AsyncClient() as client:
                        full_url = desc_url if desc_url.startswith("http") else f"https:{desc_url}"
                        resp = await client.get(full_url)
                        if resp.status_code == 200:
                            description = resp.text
                except:
                    pass
        
        return description
    
    def _extract_category(self, data: Dict) -> str:
        """Extrait la catégorie du produit"""
        if "runParams" in data:
            title_module = data["runParams"].get("data", {}).get("titleModule", {})
            return title_module.get("categoryName", "")
        return ""


async def scrape_aliexpress_product(url: str) -> ScrapedProduct:
    """
    Fonction utilitaire pour scraper un produit
    Utilise le context manager pour gérer le browser
    """
    async with AliExpressScraper() as scraper:
        return await scraper.scrape_product(url)
