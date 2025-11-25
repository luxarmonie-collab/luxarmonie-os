"""
Service de génération de contenu SEO

Utilise Gemini pour générer:
- Titres H1 optimisés (≤65 caractères)
- Descriptions HTML premium (style NV Gallery, Sklum)
- Meta descriptions (145-155 caractères)

Inclut aussi:
- Calcul des prix selon le barème Luxarmonie
- Détection du type de produit
- Attribution des collections Shopify
"""
import google.generativeai as genai
import re
import json
from typing import Optional, List, Dict
from unidecode import unidecode
import logging

from app.core.config import settings
from app.models.schemas import (
    ScrapedProduct, 
    ProcessedProduct, 
    ProductType,
    ProductSpecs,
)

logger = logging.getLogger(__name__)


# ============================================================
# INITIALISATION GEMINI
# ============================================================

def init_gemini():
    """Initialise le client Gemini si la clé est configurée"""
    if settings.GEMINI_API_KEY:
        genai.configure(api_key=settings.GEMINI_API_KEY)
        return genai.GenerativeModel('gemini-2.0-flash-exp')
    return None


# ============================================================
# BARÈME DE PRIX LUXARMONIE
# ============================================================

# Multiplicateurs selon le prix d'achat AliExpress
# Plus le produit est cher, plus la marge est faible
PRICE_MULTIPLIERS = [
    (5, 6.3),     # < 5€   → x6.3
    (10, 4.7),    # 5-10€  → x4.7
    (20, 3.6),    # 10-20€ → x3.6
    (40, 3.0),    # 20-40€ → x3.0
    (60, 2.6),    # 40-60€ → x2.6
    (80, 2.3),    # 60-80€ → x2.3
    (100, 2.1),   # 80-100€ → x2.1
    (float('inf'), 1.9),  # > 100€ → x1.9
]


def calculate_price(raw_price: float) -> float:
    """
    Calcule le prix de vente selon le barème Luxarmonie
    Retourne un prix en .99 (ex: 89.99€)
    """
    for threshold, multiplier in PRICE_MULTIPLIERS:
        if raw_price < threshold:
            calculated = raw_price * multiplier
            return round(calculated, 2) - 0.01  # Prix en .99
    return round(raw_price * 1.9, 2) - 0.01


def slugify(text: str) -> str:
    """Génère un handle URL-safe pour Shopify"""
    text = unidecode(text)  # Enlève les accents
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    text = re.sub(r'^-+|-+$', '', text)
    return text


# ============================================================
# DÉTECTION TYPE DE PRODUIT
# ============================================================

def detect_product_type(title: str, category: str, specs: ProductSpecs) -> ProductType:
    """
    Détecte le type de luminaire depuis le titre et la catégorie
    Ordre de priorité: mots-clés spécifiques d'abord
    """
    haystack = f"{title} {category}".lower()
    
    # Ordre important: du plus spécifique au plus général
    if "applique" in haystack or "wall lamp" in haystack or "wall light" in haystack:
        return ProductType.APPLIQUE
    elif "plafonnier" in haystack or "ceiling" in haystack:
        return ProductType.PLAFONNIER
    elif "suspension" in haystack or "suspendu" in haystack or "pendant" in haystack or "hanging" in haystack:
        return ProductType.SUSPENSION
    elif "lustre" in haystack or "chandelier" in haystack:
        return ProductType.LUSTRE
    elif "lampadaire" in haystack or "floor lamp" in haystack or "floor light" in haystack:
        return ProductType.LAMPADAIRE
    elif "lampe" in haystack or "table lamp" in haystack or "desk lamp" in haystack:
        return ProductType.LAMPE
    elif "extérieur" in haystack or "outdoor" in haystack or "garden" in haystack or "ip65" in haystack:
        return ProductType.EXTERIEUR
    
    return ProductType.LUMINAIRE  # Fallback


# ============================================================
# COLLECTIONS SHOPIFY
# ============================================================

# Mapping complet des collections avec leurs IDs Shopify
COLLECTIONS_MAP = {
    # Types principaux
    "Appliques murales": 604378693978,
    "Plafonniers": 604378759514,
    "Suspensions luminaire": 604378825050,
    "Lampadaires": 604378857818,
    "Lampes": 604378890586,
    "Luminaires d'extérieur": 604378956122,
    "Lustres": 648039170394,
    
    # Générales
    "Tous les produits": 627253412186,
    "Nouveautés": 610793947482,
    
    # Applique - Par pièce
    "Applique - Pièce - Salon": 642083193178,
    "Applique - Pièce - Salle à manger": 642083225946,
    "Applique - Pièce - Cuisine": 642089451866,
    "Applique - Pièce - Chambre": 642089615706,
    "Applique - Pièce - Salle de bain": 642089681242,
    "Applique - Pièce - Extérieur": 642090041690,
    "Applique - Pièce - Bureau": 642090074458,
    "Applique - Pièce - Couloir": 642090172762,
    
    # Applique - Par matériau
    "Applique - Matériau - Métal": 642090271066,
    "Applique - Matériau - Verre": 642091057498,
    "Applique - Matériau - Tissu": 642091090266,
    "Applique - Matériau - Bois": 642083291482,
    "Applique - Matériau - Cristal": 642091123034,
    "Applique - Matériau - Céramique": 642091155802,
    "Applique - Matériau - Résine": 642091188570,
    
    # Applique - Par style
    "Applique - Style - Bohème": 642091319642,
    "Applique - Style - Design": 642091385178,
    "Applique - Style - Industrielle": 642092597594,
    "Applique - Style - Scandinave": 642092663130,
    "Applique - Style - Moderne": 642092695898,
    "Applique - Style - Vintage": 642092761434,
    
    # Suspension - Par matériau
    "Suspension - Matériau - Métal": 642083357018,
    "Suspension - Matériau - Verre": 642093449562,
    "Suspension - Matériau - Bois": 642093613402,
    "Suspension - Matériau - Rotin": 643501064538,
    "Suspension - Matériau - Tissu": 642093810010,
    "Suspension - Matériau - Cristal": 643501031770,
    
    # Suspension - Par style
    "Suspension - Style - Moderne": 642093908314,
    "Suspension - Style - Scandinave": 642093973850,
    "Suspension - Style - Bohème": 642094006618,
    "Suspension - Style - Minimaliste": 642094072154,
    "Suspension - Style - Industrielle": 643500900698,
    "Suspension - Style - Vintage": 643500966234,
    
    # Suspension - Par pièce
    "Suspension - Pièce - Salon": 642094170458,
    "Suspension - Pièce - Salle à manger": 642094235994,
    "Suspension - Pièce - Cuisine": 642094301530,
    "Suspension - Pièce - Chambre": 642552070490,
    
    # Plafonnier - Par style
    "Plafonnier - Style - Moderne": 642095153498,
    "Plafonnier - Style - Minimaliste": 642095219034,
    "Plafonnier - Style - Industriel": 642095251802,
    "Plafonnier - Style - Design": 642095317338,
    
    # Plafonnier - Par matériau
    "Plafonnier - Matériau - Métal": 642095350106,
    "Plafonnier - Matériau - Verre": 642095415642,
    "Plafonnier - Matériau - Bois": 642095448410,
    "Plafonnier - Matériau - Cristal": 642095579482,
    
    # Plafonnier - Par pièce
    "Plafonnier - Pièce - Salon": 642095710554,
    "Plafonnier - Pièce - Cuisine": 642095808858,
    "Plafonnier - Pièce - Chambre": 643501162842,
    "Plafonnier - Pièce - Salle de bain": 643501195610,
    
    # Lustre - Par style
    "Lustre - Style - Baroque": 642098430298,
    "Lustre - Style - Classique": 642098495834,
    "Lustre - Style - Contemporain": 642098594138,
    "Lustre - Style - Moderne": 643501261146,
    
    # Lustre - Par matériau
    "Lustre - Matériau - Cristal": 642098725210,
    "Lustre - Matériau - Métal": 642098757978,
    "Lustre - Matériau - Verre": 642098790746,
    
    # Lampadaire - Par style
    "Lampadaire - Style - Moderne": 642100003162,
    "Lampadaire - Style - Scandinave": 642100035930,
    "Lampadaire - Style - Industriel": 642100101466,
    "Lampadaire - Style - Minimaliste": 642100167002,
    
    # Lampadaire - Par matériau
    "Lampadaire - Matériau - Bois": 642100330842,
    "Lampadaire - Matériau - Métal": 642100363610,
    "Lampadaire - Matériau - Tissu": 642100461914,
    
    # Lampe à poser - Par style
    "Lampe à poser - Style - Contemporain": 642102985050,
    "Lampe à poser - Style - Scandinave": 642103050586,
    "Lampe à poser - Style - Design": 642103181658,
    "Lampe à poser - Style - Minimaliste": 642103443802,
    
    # Lampe à poser - Par matériau
    "Lampe à poser - Matériau - Métal": 642103476570,
    "Lampe à poser - Matériau - Verre": 642103574874,
    "Lampe à poser - Matériau - Bois": 642103607642,
    "Lampe à poser - Matériau - Céramique": 642103738714,
}


# ============================================================
# GÉNÉRATEUR DE CONTENU
# ============================================================

class ContentGenerator:
    """Génère le contenu SEO pour les produits Luxarmonie"""
    
    def __init__(self):
        self.model = init_gemini()
    
    async def generate_title(self, product: ScrapedProduct) -> str:
        """
        Génère un titre H1 SEO optimisé
        
        Structure: [Type + style/matériau] – [Nom inventé]
        Exemple: "Suspension métal doré design – Orvelia"
        """
        if not self.model:
            return self._fallback_title(product)
        
        prompt = f"""Tu es un expert en rédaction SEO pour une marque de luminaires haut de gamme (Luxarmonie).

Produit à traiter:
- Titre brut: {product.raw_title}
- Catégorie: {product.supplier_category}
- Matériau: {product.specs.materiau_principal or 'non spécifié'}

Génère un titre H1 SEO optimisé en français.

RÈGLES:
1. Identifie le TYPE de luminaire (Suspension, Plafonnier, Applique, Lustre, Lampadaire, Lampe)
2. Identifie le STYLE ou MATÉRIAU dominant (métal doré, verre fumé, minimaliste...)
3. Invente un NOM DE MODÈLE unique, élégant, 1 seul mot (pas de racines banales comme "lumi", "light", "lux")

FORMAT: [Type + style/matériau] – [Nom inventé]

CONTRAINTES:
- Français uniquement
- Maximum 65 caractères
- Mots-clés au début
- Ton premium Luxarmonie
- Pas d'explication, juste le titre"""

        try:
            response = self.model.generate_content(prompt)
            title = response.text.strip().strip('"').strip("'")
            return title[:65]
        except Exception as e:
            logger.error(f"Erreur Gemini titre: {e}")
            return self._fallback_title(product)
    
    def _fallback_title(self, product: ScrapedProduct) -> str:
        """Titre par défaut si Gemini échoue"""
        product_type = detect_product_type(
            product.raw_title, 
            product.supplier_category or "",
            product.specs
        )
        clean = re.sub(r'\b(aliexpress|dropship|wholesale)\b', '', product.raw_title, flags=re.I)
        return f"{product_type.value} design – {clean.strip()[:30]}"
    
    async def generate_description(self, product: ScrapedProduct, title: str) -> str:
        """
        Génère une description HTML premium
        
        Style inspiré de NV Gallery, Sklum, Bobo Chic:
        - Pas de listes à puces
        - Texte fluide et naturel
        - <h2>, <p>, <b> uniquement
        """
        if not self.model:
            return self._fallback_description(product, title)
        
        specs_str = json.dumps(product.specs.raw_specs, ensure_ascii=False, indent=2)
        
        prompt = f"""Génère une description HTML premium pour ce luminaire.

PRODUIT:
- Titre: "{title}"
- Description fournisseur: "{product.raw_short_description or ''}"
- Catégorie: "{product.supplier_category or ''}"
- Specs: {specs_str}

STRUCTURE OBLIGATOIRE:

<h2>{title} – [accroche courte]</h2>
<br>
<p>[2-3 paragraphes fluides]</p>

CONTENU DES PARAGRAPHES:
- Paragraphe 1: Présentation du luminaire, ambiance, usage
- Paragraphe 2: Matériaux, design, dimensions
- Paragraphe 3: Type d'ampoule, pièces idéales, avantages

MISE EN FORME:
- Mettre en <b>gras</b> les éléments clés
- Balises autorisées: <h2>, <p>, <b>, <br>
- INTERDIT: <ul>, <li>, listes à puces

STYLE:
- Ton premium, phrases courtes
- Ne jamais mentionner: IP, certifications, Chine, délais
- Ne pas inventer de caractéristiques absentes

Retourne UNIQUEMENT le HTML, sans balises de code."""

        try:
            response = self.model.generate_content(prompt)
            html = response.text.strip()
            html = re.sub(r'^```html?\s*', '', html)
            html = re.sub(r'\s*```$', '', html)
            return html
        except Exception as e:
            logger.error(f"Erreur Gemini description: {e}")
            return self._fallback_description(product, title)
    
    def _fallback_description(self, product: ScrapedProduct, title: str) -> str:
        """Description par défaut"""
        return f"""<h2>{title} – élégance et raffinement</h2>
<br>
<p>Découvrez ce luminaire d'exception qui apportera une touche de caractère à votre décoration. Son design soigné et ses finitions haut de gamme en font une pièce maîtresse pour sublimer vos espaces.</p>

<p>Conçu avec des matériaux de qualité, ce luminaire allie esthétique contemporaine et fonctionnalité. Parfait pour créer une ambiance chaleureuse dans votre <b>salon</b>, <b>chambre</b> ou <b>salle à manger</b>.</p>"""
    
    async def generate_meta_description(self, product: ScrapedProduct, title: str) -> str:
        """
        Génère une meta description SEO (145-155 caractères)
        Format: [Type] design en [matériau] – [description concrète]
        """
        if not self.model:
            return self._fallback_meta(title)
        
        prompt = f"""Crée une méta-description entre 145 et 155 caractères.

PRODUIT:
- Titre: "{title}"
- Catégorie: "{product.supplier_category or ''}"
- Matériau: {product.specs.materiau_principal or 'non spécifié'}

FORMAT: [Type] design en [matériau] – [description courte et concrète]

RÈGLES:
- 145-155 caractères MAXIMUM
- Une seule phrase
- Pas de guillemets
- Ton descriptif et premium

Retourne UNIQUEMENT la méta-description."""

        try:
            response = self.model.generate_content(prompt)
            meta = response.text.strip().strip('"')[:160]
            return meta
        except Exception as e:
            logger.error(f"Erreur Gemini meta: {e}")
            return self._fallback_meta(title)
    
    def _fallback_meta(self, title: str) -> str:
        """Meta description par défaut"""
        return f"{title} – Luminaire design haut de gamme. Livraison offerte dès 99€. Garantie 2 ans."[:155]
    
    async def determine_collections(self, product: ScrapedProduct, title: str, product_type: ProductType) -> List[int]:
        """
        Détermine les collections Shopify pertinentes
        
        Logique:
        1. Toujours "Tous les produits" et "Nouveautés"
        2. Collection du type principal
        3. Collections de matériaux détectés
        4. Collections de styles détectés
        5. Collections de pièces recommandées
        """
        collection_ids = [
            COLLECTIONS_MAP["Tous les produits"],
            COLLECTIONS_MAP["Nouveautés"],
        ]
        
        # Collection du type principal
        type_to_collection = {
            ProductType.APPLIQUE: "Appliques murales",
            ProductType.PLAFONNIER: "Plafonniers",
            ProductType.SUSPENSION: "Suspensions luminaire",
            ProductType.LUSTRE: "Lustres",
            ProductType.LAMPADAIRE: "Lampadaires",
            ProductType.LAMPE: "Lampes",
            ProductType.EXTERIEUR: "Luminaires d'extérieur",
        }
        
        main_collection = type_to_collection.get(product_type)
        if main_collection and main_collection in COLLECTIONS_MAP:
            collection_ids.append(COLLECTIONS_MAP[main_collection])
        
        # Texte à analyser
        haystack = f"{title} {product.raw_title} {product.specs.materiau_principal or ''} {product.specs.style or ''}".lower()
        
        # Préfixe selon le type
        type_prefix = {
            ProductType.APPLIQUE: "Applique",
            ProductType.PLAFONNIER: "Plafonnier",
            ProductType.SUSPENSION: "Suspension",
            ProductType.LUSTRE: "Lustre",
            ProductType.LAMPADAIRE: "Lampadaire",
            ProductType.LAMPE: "Lampe à poser",
        }
        prefix = type_prefix.get(product_type, "")
        
        # Détection matériaux
        materials = {
            "métal": "Métal", "metal": "Métal",
            "verre": "Verre", "glass": "Verre",
            "bois": "Bois", "wood": "Bois",
            "cristal": "Cristal", "crystal": "Cristal",
            "tissu": "Tissu", "fabric": "Tissu",
            "rotin": "Rotin", "rattan": "Rotin",
            "céramique": "Céramique", "ceramic": "Céramique",
        }
        
        for keyword, material in materials.items():
            if keyword in haystack:
                col_name = f"{prefix} - Matériau - {material}"
                if col_name in COLLECTIONS_MAP:
                    collection_ids.append(COLLECTIONS_MAP[col_name])
        
        # Détection styles
        styles = {
            "moderne": "Moderne", "modern": "Moderne",
            "scandinave": "Scandinave", "scandinavian": "Scandinave",
            "industriel": "Industriel", "industrial": "Industriel",
            "bohème": "Bohème", "bohemian": "Bohème",
            "minimaliste": "Minimaliste", "minimal": "Minimaliste",
            "vintage": "Vintage", "retro": "Vintage",
            "design": "Design",
        }
        
        for keyword, style in styles.items():
            if keyword in haystack:
                col_name = f"{prefix} - Style - {style}"
                if col_name in COLLECTIONS_MAP:
                    collection_ids.append(COLLECTIONS_MAP[col_name])
        
        # Détection pièces
        rooms = {
            "salon": "Salon", "living": "Salon",
            "chambre": "Chambre", "bedroom": "Chambre",
            "cuisine": "Cuisine", "kitchen": "Cuisine",
            "salle à manger": "Salle à manger", "dining": "Salle à manger",
        }
        
        for keyword, room in rooms.items():
            if keyword in haystack:
                col_name = f"{prefix} - Pièce - {room}"
                if col_name in COLLECTIONS_MAP:
                    collection_ids.append(COLLECTIONS_MAP[col_name])
        
        return list(set(collection_ids))  # Dédupliquer
    
    def format_specs_html(self, specs: ProductSpecs) -> str:
        """Formate les specs en HTML pour affichage"""
        lines = []
        
        spec_labels = {
            "garantie": "Garantie",
            "technologie_eclairage": "Technologie",
            "materiau_principal": "Matériau",
            "finition": "Finition",
            "puissance": "Puissance",
            "tension": "Tension",
            "type_ampoule": "Ampoule",
            "culot": "Culot",
            "ip_rating": "Indice IP",
            "poids": "Poids",
        }
        
        for field, label in spec_labels.items():
            value = getattr(specs, field, None)
            if value:
                lines.append(f"<strong>{label}</strong> : {value}")
        
        if specs.dimensions:
            dims = ", ".join([f"{k}: {v}" for k, v in specs.dimensions.items()])
            lines.append(f"<strong>Dimensions</strong> : {dims}")
        
        if specs.dimmable:
            lines.append("<strong>Dimmable</strong> : Oui")
        
        return "<br>".join(lines)


# ============================================================
# FONCTION PRINCIPALE
# ============================================================

async def process_product(scraped: ScrapedProduct) -> ProcessedProduct:
    """
    Pipeline complet de traitement d'un produit scrapé
    
    1. Détecte le type de produit
    2. Génère le contenu SEO (titre, description, meta)
    3. Calcule le prix
    4. Détermine les collections
    5. Formate les specs
    6. Retourne un ProcessedProduct prêt pour Shopify
    """
    generator = ContentGenerator()
    
    # 1. Type de produit
    product_type = detect_product_type(
        scraped.raw_title,
        scraped.supplier_category or "",
        scraped.specs
    )
    
    # 2. Génération SEO
    title = await generator.generate_title(scraped)
    description = await generator.generate_description(scraped, title)
    meta = await generator.generate_meta_description(scraped, title)
    
    # 3. Prix
    price = calculate_price(scraped.raw_price_eur)
    
    # 4. Collections
    collection_ids = await generator.determine_collections(scraped, title, product_type)
    
    # 5. Specs formatées
    specs_html = generator.format_specs_html(scraped.specs)
    
    # 6. Tags
    tags = [product_type.value]
    if scraped.specs.materiau_principal:
        tags.append(scraped.specs.materiau_principal)
    if scraped.specs.style:
        tags.append(scraped.specs.style)
    
    return ProcessedProduct(
        handle=slugify(title),
        aliexpress_id=scraped.aliexpress_id,
        title=title,
        description_html=description,
        meta_description=meta,
        price_eur=price,
        compare_at_price=price * 1.3 if price > 50 else None,
        product_type=product_type,
        tags=tags,
        collection_ids=collection_ids,
        images=scraped.images,
        variants=scraped.variants,
        specs=scraped.specs,
        specs_html=specs_html,
        source_url=scraped.aliexpress_url,
    )
