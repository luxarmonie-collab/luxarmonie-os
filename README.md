# 🌟 Luxarmonie OS v2.0

Système backend complet pour la gestion e-commerce de luminaires haut de gamme.

![Luxarmonie OS](https://img.shields.io/badge/version-2.0.0-gold)
![Python](https://img.shields.io/badge/Python-3.11+-blue)
![React](https://img.shields.io/badge/React-18.3-cyan)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)

## ✨ Fonctionnalités

### 📦 Import Produits AliExpress → Shopify
- **Scraping complet** : Titre, images, vidéos, variantes, specs techniques
- **Génération SEO automatique** : Titre H1, description HTML, meta description (via Gemini)
- **Pricing intelligent** : Calcul automatique selon barème de marges
- **Tri des variantes** : Organisation logique par couleur/taille
- **Mapping collections** : 100+ collections Shopify pré-configurées
- **Push Shopify** : Création complète avec metafields

### 🎬 Génération Vidéo IA
| Engine | Forces | Idéal pour |
|--------|--------|------------|
| **Kling AI 2.1** | Cinématique, contrôle caméra | Vidéos publicitaires haut de gamme |
| **Runway Gen-4** | Cohérence produit, 4K upscale | Produits avec détails complexes |
| **Luma Dream Machine** | Rapidité, élégance | Contenu social media |

### 🖼️ Génération Image IA
| Engine | Forces | Idéal pour |
|--------|--------|------------|
| **FLUX Pro** | Photoréalisme #1 | Photos produits e-commerce |
| **Ideogram 3.0** | Texte parfait | Visuels avec typographie |
| **Leonardo / Nano Banana** | All-in-one | Production variée |

### 🎨 8 Styles d'ambiance
- Bohème Chic
- Haussmannien Parisien
- Luxe Moderne
- Japandi Zen
- Loft Industriel
- Villa Méditerranée
- Scandinave Épuré
- Minimaliste Radical

---

## 🚀 Déploiement

### Prérequis
- Compte [Railway](https://railway.app)
- Compte [Vercel](https://vercel.com) (ou Railway pour le frontend aussi)
- Compte GitHub

### 1️⃣ Push vers GitHub

```bash
# Cloner ou initialiser
git init
git add .
git commit -m "Initial commit - Luxarmonie OS v2.0"

# Créer le repo sur GitHub puis
git remote add origin https://github.com/VOTRE_USERNAME/luxarmonie-os.git
git push -u origin main
```

### 2️⃣ Déployer le Backend sur Railway

1. Aller sur [railway.app](https://railway.app)
2. **New Project** → **Deploy from GitHub repo**
3. Sélectionner `luxarmonie-os`
4. Railway détecte automatiquement le Dockerfile

**Configurer les variables d'environnement :**

Dans Railway → Settings → Variables, ajouter :

```env
# Obligatoire
SHOPIFY_STORE_URL=luxarmonie.myshopify.com
SHOPIFY_ACCESS_TOKEN=shpat_xxxxx

# Génération texte (obligatoire pour SEO)
GEMINI_API_KEY=xxxxx

# Vidéo - Au moins un
KLING_API_KEY=xxxxx
RUNWAY_API_KEY=xxxxx
LUMA_API_KEY=xxxxx

# Image - Au moins un
REPLICATE_API_TOKEN=r8_xxxxx
IDEOGRAM_API_KEY=xxxxx
LEONARDO_API_KEY=xxxxx
```

5. Cliquer **Deploy**
6. Noter l'URL générée (ex: `luxarmonie-os-production.up.railway.app`)

### 3️⃣ Déployer le Frontend sur Vercel

1. Aller sur [vercel.com](https://vercel.com)
2. **New Project** → Importer le repo GitHub
3. **Root Directory** : `frontend`
4. **Framework Preset** : Vite

**Configurer la variable d'environnement :**

```env
VITE_API_URL=https://luxarmonie-os-production.up.railway.app/api
```

5. Cliquer **Deploy**

---

## 💻 Développement Local

### Backend

```bash
cd backend

# Créer l'environnement virtuel
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Installer les dépendances
pip install -r requirements.txt

# Installer Playwright (pour le scraping)
playwright install chromium

# Copier et configurer les variables
cp .env.example .env
# Éditer .env avec vos clés API

# Lancer le serveur
uvicorn app.main:app --reload --port 8000
```

API disponible sur `http://localhost:8000`
Documentation : `http://localhost:8000/docs`

### Frontend

```bash
cd frontend

# Installer les dépendances
npm install

# Lancer en dev
npm run dev
```

App disponible sur `http://localhost:3000`

---

## 📚 API Reference

### Import Produit

```bash
# Preview (sans push Shopify)
POST /api/products/import/preview
{
  "aliexpress_url": "https://fr.aliexpress.com/item/xxxxx.html"
}

# Import complet
POST /api/products/import
{
  "aliexpress_url": "https://fr.aliexpress.com/item/xxxxx.html",
  "auto_publish": false
}
```

### Génération Vidéo

```bash
POST /api/creative/video/generate
{
  "product_image_url": "https://...",
  "product_title": "Suspension design en métal doré",
  "style": "haussmannien",
  "engine": "kling",
  "camera_motion": "slow_zoom_in",
  "duration_seconds": 5
}
```

### Génération Image

```bash
POST /api/creative/image/generate
{
  "product_image_url": "https://...",
  "product_title": "Applique murale Art Déco",
  "style": "moderne",
  "engine": "flux",
  "resolution": "1024x1024"
}
```

### Status des APIs

```bash
GET /api/status
# Retourne l'état de connexion de chaque service
```

---

## 🔑 Obtenir les clés API

### Shopify
1. Admin Shopify → Apps → Develop apps
2. Create app → Configure Admin API scopes
3. Scopes requis : `write_products`, `write_inventory`, `read_products`
4. Install app → Copier le token

### Kling AI
1. [klingai.com](https://klingai.com) → Sign up
2. Dashboard → API Keys
3. Documentation : [docs.klingai.com](https://docs.klingai.com)

### Runway
1. [runwayml.com](https://runwayml.com) → Sign up
2. Settings → API → Generate key
3. Documentation : [docs.runwayml.com](https://docs.runwayml.com)

### Luma Labs
1. [lumalabs.ai](https://lumalabs.ai) → Sign up
2. Dashboard → API
3. Documentation : [docs.lumalabs.ai](https://docs.lumalabs.ai)

### Replicate (FLUX)
1. [replicate.com](https://replicate.com) → Sign up
2. Account → API tokens
3. Modèle FLUX : `black-forest-labs/flux-pro`

### Ideogram
1. [ideogram.ai](https://ideogram.ai) → Sign up
2. API → Generate key

### Leonardo AI
1. [leonardo.ai](https://leonardo.ai) → Sign up
2. Dashboard → API

### Gemini (Google)
1. [aistudio.google.com](https://aistudio.google.com)
2. Get API key

---

## 📁 Structure du Projet

```
luxarmonie-os/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   │       ├── products.py      # Import AliExpress → Shopify
│   │   │       └── creative.py      # Génération IA
│   │   ├── services/
│   │   │   ├── aliexpress.py        # Scraping Playwright
│   │   │   ├── content_generator.py # SEO avec Gemini
│   │   │   ├── shopify.py           # API Shopify
│   │   │   ├── video_generator.py   # Kling/Runway/Luma
│   │   │   └── image_generator.py   # FLUX/Ideogram/Leonardo
│   │   ├── models/
│   │   │   └── schemas.py           # Modèles Pydantic
│   │   ├── core/
│   │   │   └── config.py            # Configuration
│   │   └── main.py                  # App FastAPI
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx                  # Application React
│   │   ├── main.jsx
│   │   └── index.css
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
├── railway.json
└── README.md
```

---

## 🛠️ Troubleshooting

### Le scraping AliExpress échoue
- Vérifier que Playwright est installé : `playwright install chromium`
- AliExpress peut bloquer les requêtes fréquentes → ajouter un proxy dans `PROXY_URL`

### Erreur Shopify "Unauthorized"
- Vérifier que le token a les bons scopes
- Vérifier que l'app est installée sur le store

### Génération IA timeout
- Les vidéos peuvent prendre 2-5 minutes
- Augmenter le timeout si nécessaire

### Railway : Build failed
- Vérifier les logs dans Railway
- S'assurer que le Dockerfile est dans `/backend`

---

## 📄 License

MIT © Luxarmonie

---

## 🤝 Support

Pour toute question : [support@luxarmonie.com](mailto:support@luxarmonie.com)
