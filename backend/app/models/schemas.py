"""
Modèles de données Pydantic pour Luxarmonie OS

Ce fichier définit toutes les structures de données utilisées:
- Produits scrapés depuis AliExpress
- Produits traités pour Shopify
- Requêtes et résultats de génération IA
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime


# ============================================================
# ENUMS - Types et options disponibles
# ============================================================

class VideoEngine(str, Enum):
    """Moteurs de génération vidéo disponibles"""
    KLING = "kling"      # Kling AI 2.1 - Cinématique
    RUNWAY = "runway"    # Runway Gen-4 - Cohérence
    LUMA = "luma"        # Luma Dream Machine - Rapide


class ImageEngine(str, Enum):
    """Moteurs de génération image disponibles"""
    FLUX = "flux"            # FLUX Pro - Photoréalisme #1
    IDEOGRAM = "ideogram"    # Ideogram 3.0 - Texte parfait
    LEONARDO = "leonardo"    # Leonardo/Nano Banana - All-in-one


class StylePreset(str, Enum):
    """Styles d'ambiance prédéfinis pour les visuels"""
    BOHEME = "boheme"
    HAUSSMANNIEN = "haussmannien"
    MODERNE = "moderne"
    JAPANDI = "japandi"
    INDUSTRIEL = "industriel"
    MEDITERRANEEN = "mediterraneen"
    SCANDINAVE = "scandinave"
    MINIMALISTE = "minimaliste"


class ProductType(str, Enum):
    """Types de luminaires Luxarmonie"""
    APPLIQUE = "Applique murale"
    PLAFONNIER = "Plafonnier"
    SUSPENSION = "Suspension luminaire"
    LUSTRE = "Lustre"
    LAMPADAIRE = "Lampadaire"
    LAMPE = "Lampe à poser"
    EXTERIEUR = "Luminaire d'extérieur"
    LUMINAIRE = "Luminaire"  # Fallback


# ============================================================
# STYLES - Prompts et configurations par ambiance
# ============================================================

STYLE_PROMPTS = {
    StylePreset.BOHEME: {
        "name": "Bohème Chic",
        "prompt": "bohemian style interior, rattan textures, warm sunlight, pampas grass decor, cozy atmosphere, beige and earthy tones, natural materials, woven textiles",
        "color_palette": ["#D4A574", "#8B7355", "#F5E6D3", "#A0522D"],
    },
    StylePreset.HAUSSMANNIEN: {
        "name": "Haussmannien Parisien",
        "prompt": "parisian haussmann apartment, intricate crown moldings, chevron parquet floor, high ceiling 3.5m, marble fireplace, elegant and sophisticated, luxury french furniture, soft natural window light, white walls with gold accents",
        "color_palette": ["#FFFFFF", "#D4AF37", "#2C2C2C", "#F5F5F5"],
    },
    StylePreset.MODERNE: {
        "name": "Luxe Moderne",
        "prompt": "ultra modern luxury living room, dark marble walls, gold brass accents, velvet furniture in deep colors, moody cinematic lighting, architectural digest style, designer furniture, clean lines",
        "color_palette": ["#1A1A1A", "#D4AF37", "#4A4A4A", "#FFFFFF"],
    },
    StylePreset.JAPANDI: {
        "name": "Japandi Zen",
        "prompt": "japandi style interior, blend of japanese minimalism and scandinavian warmth, raw light wood, stone textures, bonsai tree, balanced asymmetrical composition, peaceful atmosphere, soft diffused natural light, neutral palette",
        "color_palette": ["#E8E4DE", "#8B7355", "#4A4A4A", "#FFFFFF"],
    },
    StylePreset.INDUSTRIEL: {
        "name": "Loft Industriel",
        "prompt": "industrial loft conversion, exposed red brick walls, polished concrete floor, large black metal frame windows, aged leather furniture, raw and edgy aesthetic, edison bulbs, metal pipes exposed, city view",
        "color_palette": ["#8B4513", "#2C2C2C", "#808080", "#D4A574"],
    },
    StylePreset.MEDITERRANEEN: {
        "name": "Villa Méditerranée",
        "prompt": "white stucco walls, mediterranean villa interior, olive tree in terracotta pot, terracotta tiles, elegant archways, bright blue sky visible through window, breezy summer atmosphere, coastal luxury, blue accents",
        "color_palette": ["#FFFFFF", "#0077B6", "#E07B39", "#F5E6D3"],
    },
    StylePreset.SCANDINAVE: {
        "name": "Scandinave Épuré",
        "prompt": "scandinavian interior design, light oak wood, white walls, hygge atmosphere, minimalist furniture, large windows with natural light, cozy textiles, plants, clean and airy space",
        "color_palette": ["#FFFFFF", "#E8E4DE", "#B8860B", "#4A4A4A"],
    },
    StylePreset.MINIMALISTE: {
        "name": "Minimaliste Radical",
        "prompt": "extreme minimalist interior, pure white space, single statement furniture piece, dramatic shadows, gallery-like atmosphere, architectural precision, negative space as design element",
        "color_palette": ["#FFFFFF", "#F5F5F5", "#2C2C2C", "#808080"],
    },
}


# ============================================================
# MODÈLES PRODUIT
# ============================================================

class ProductVariant(BaseModel):
    """
    Une variante de produit (couleur, taille, etc.)
    Correspond à un SKU unique sur Shopify
    """
    sku: str
    option1_name: str = "Couleur"
    option1_value: str
    option2_name: Optional[str] = None
    option2_value: Optional[str] = None
    option3_name: Optional[str] = None
    option3_value: Optional[str] = None
    price: float
    compare_at_price: Optional[float] = None
    inventory_quantity: int = 100
    aliexpress_sku_id: Optional[str] = None
    image_url: Optional[str] = None


class ProductSpecs(BaseModel):
    """
    Caractéristiques techniques extraites d'AliExpress
    Utilisées pour les metafields Shopify et la description
    """
    # Garantie et livraison
    garantie: str = "2 ans"
    delai_livraison: str = "2 à 3 semaines"
    
    # Éclairage
    technologie_eclairage: Optional[str] = None  # LED, Halogène, etc.
    couleur_lumiere: Optional[List[str]] = None  # 3000K, Warm White, etc.
    puissance: Optional[str] = None              # 12W, 24W, etc.
    
    # Électrique
    tension: str = "220-240V AC"
    frequence: str = "50/60Hz"
    classe_energetique: Optional[str] = None
    type_ampoule: Optional[str] = None           # E27, E14, LED intégrée
    culot: Optional[str] = None
    ampoule_incluse: bool = False
    dimmable: bool = False
    telecommande: bool = False
    
    # Matériaux et finition
    materiau_principal: Optional[str] = None     # Métal, Verre, Bois
    materiau_diffuseur: Optional[str] = None     # Verre dépoli, Acrylique
    finition: Optional[str] = None               # Doré, Noir mat, Chrome
    
    # Dimensions
    dimensions: Optional[Dict[str, str]] = None  # {hauteur: "30cm", diametre: "40cm"}
    poids: Optional[str] = None
    
    # Installation
    ip_rating: str = "IP20"                      # IP20 intérieur, IP65 extérieur
    installation: Optional[str] = None
    
    # Usage
    style: Optional[str] = None
    pieces_recommandees: Optional[List[str]] = None
    surface_eclairage: Optional[str] = None
    
    # Données brutes pour debug
    raw_specs: Dict[str, Any] = Field(default_factory=dict)


class ScrapedProduct(BaseModel):
    """
    Produit brut scrapé depuis AliExpress
    Contient toutes les données extraites avant traitement
    """
    aliexpress_id: str
    aliexpress_url: str
    raw_title: str
    raw_description_html: Optional[str] = None
    raw_short_description: Optional[str] = None
    supplier_category: Optional[str] = None
    raw_price_eur: float
    original_price_eur: Optional[float] = None
    images: List[str] = Field(default_factory=list)
    videos: List[str] = Field(default_factory=list)
    variants: List[ProductVariant] = Field(default_factory=list)
    specs: ProductSpecs = Field(default_factory=ProductSpecs)
    shipping_info: Optional[Dict[str, Any]] = None
    seller_info: Optional[Dict[str, Any]] = None
    scraped_at: datetime = Field(default_factory=datetime.utcnow)


class ProcessedProduct(BaseModel):
    """
    Produit traité et prêt pour Shopify
    Contient tout le contenu SEO généré
    """
    # Identifiants
    handle: str                          # URL slug
    aliexpress_id: str
    
    # Contenu SEO généré par Gemini
    title: str                           # Titre H1 optimisé (≤65 caractères)
    description_html: str                # Description HTML premium
    meta_description: str                # Meta description (145-155 car)
    
    # Prix calculé selon barème
    price_eur: float
    compare_at_price: Optional[float] = None
    
    # Catégorisation
    product_type: ProductType
    tags: List[str] = Field(default_factory=list)
    collection_ids: List[int] = Field(default_factory=list)
    
    # Médias
    images: List[str] = Field(default_factory=list)
    
    # Variantes triées intelligemment
    variants: List[ProductVariant] = Field(default_factory=list)
    
    # Specs pour metafields
    specs: ProductSpecs
    specs_html: str = ""                 # HTML formaté pour affichage
    
    # Métadonnées
    vendor: str = "Luxarmonie"
    source_url: str = ""


# ============================================================
# MODÈLES GÉNÉRATION IA
# ============================================================

class GenerationRequest(BaseModel):
    """Requête de base pour génération créative"""
    product_id: Optional[str] = None
    product_image_url: str
    product_title: str
    style: StylePreset = StylePreset.MODERNE
    custom_prompt: Optional[str] = None
    aspect_ratio: str = "16:9"


class VideoGenerationRequest(GenerationRequest):
    """Requête spécifique pour vidéo"""
    engine: VideoEngine = VideoEngine.KLING
    duration_seconds: int = 5
    camera_motion: str = "slow_zoom_in"
    fps: int = 30
    resolution: str = "1080p"
    loop: bool = False


class ImageGenerationRequest(GenerationRequest):
    """Requête spécifique pour image"""
    engine: ImageEngine = ImageEngine.FLUX
    resolution: str = "1024x1024"
    num_images: int = 1
    style_strength: float = 0.7  # 0-1, préserve plus ou moins le produit


class GenerationResult(BaseModel):
    """Résultat d'une génération IA"""
    success: bool
    engine: str
    media_url: Optional[str] = None
    media_urls: List[str] = Field(default_factory=list)
    thumbnail_url: Optional[str] = None
    prompt_used: str = ""
    generation_time_seconds: float = 0
    cost_credits: Optional[float] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ============================================================
# MODÈLES API
# ============================================================

class APIResponse(BaseModel):
    """Réponse API standard"""
    success: bool
    message: str = ""
    data: Optional[Any] = None
    errors: List[str] = Field(default_factory=list)


class ProductImportResponse(APIResponse):
    """Réponse spécifique pour import produit"""
    scraped_product: Optional[ScrapedProduct] = None
    processed_product: Optional[ProcessedProduct] = None
    shopify_product_id: Optional[int] = None
    shopify_product_url: Optional[str] = None
