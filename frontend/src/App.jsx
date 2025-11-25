import React, { useState, useEffect } from 'react';
import { 
  LayoutDashboard, ShoppingBag, Wand2, Settings, Plus, Check, 
  Loader2, Download, ExternalLink, Sparkles, Zap, AlertCircle, 
  CheckCircle2, Clock, Package, Palette, Camera, Film, ChevronRight,
  Image as ImageIcon, Video
} from 'lucide-react';

// === CONFIG ===
const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

// === STYLES PRÉDÉFINIS ===
const STYLES = [
  { id: 'boheme', name: 'Bohème Chic', img: 'https://images.unsplash.com/photo-1522758971460-1d21eed7dc1d?w=400', colors: ['#D4A574', '#8B7355'] },
  { id: 'haussmannien', name: 'Haussmannien', img: 'https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?w=400', colors: ['#FFFFFF', '#D4AF37'] },
  { id: 'moderne', name: 'Luxe Moderne', img: 'https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?w=400', colors: ['#1A1A1A', '#D4AF37'] },
  { id: 'japandi', name: 'Japandi Zen', img: 'https://images.unsplash.com/photo-1598928506311-c55ded91a20c?w=400', colors: ['#E8E4DE', '#8B7355'] },
  { id: 'industriel', name: 'Loft Industriel', img: 'https://images.unsplash.com/photo-1515263487990-61b07816b324?w=400', colors: ['#8B4513', '#2C2C2C'] },
  { id: 'mediterraneen', name: 'Villa Méditerranée', img: 'https://images.unsplash.com/photo-1595515106969-1ce29566ff1c?w=400', colors: ['#FFFFFF', '#0077B6'] },
];

const VIDEO_ENGINES = [
  { id: 'kling', name: 'Kling AI 2.1', badge: 'Cinématique', color: 'emerald' },
  { id: 'runway', name: 'Runway Gen-4', badge: 'Cohérence', color: 'violet' },
  { id: 'luma', name: 'Luma Dream', badge: 'Rapide', color: 'amber' },
];

const IMAGE_ENGINES = [
  { id: 'flux', name: 'FLUX Pro', badge: 'Photoréalisme', color: 'blue' },
  { id: 'ideogram', name: 'Ideogram 3.0', badge: 'Texte parfait', color: 'pink' },
  { id: 'leonardo', name: 'Leonardo AI', badge: 'All-in-one', color: 'orange' },
];

const CAMERA_MOTIONS = [
  { id: 'slow_zoom_in', name: 'Zoom avant' },
  { id: 'slow_zoom_out', name: 'Zoom arrière' },
  { id: 'orbit', name: 'Orbite 360°' },
  { id: 'static', name: 'Statique' },
];

// === COMPOSANTS UI ===
const Card = ({ children, className = "" }) => (
  <div className={`bg-white/80 backdrop-blur-sm rounded-2xl border border-stone-200/60 shadow-sm ${className}`}>
    {children}
  </div>
);

const Button = ({ children, variant = "primary", size = "md", onClick, disabled = false, className = "" }) => {
  const variants = {
    primary: "bg-stone-900 text-white hover:bg-stone-800",
    secondary: "bg-white text-stone-900 border border-stone-200 hover:bg-stone-50",
    gold: "bg-gradient-to-r from-amber-500 to-amber-600 text-white hover:from-amber-600 hover:to-amber-700 shadow-lg shadow-amber-500/25",
    ghost: "text-stone-600 hover:bg-stone-100",
  };
  const sizes = { sm: "px-3 py-1.5 text-sm", md: "px-4 py-2.5", lg: "px-6 py-3 text-lg" };
  
  return (
    <button onClick={onClick} disabled={disabled}
      className={`${variants[variant]} ${sizes[size]} rounded-xl font-medium transition-all flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed ${className}`}>
      {disabled && <Loader2 className="w-4 h-4 animate-spin" />}
      {children}
    </button>
  );
};

const Badge = ({ children, color = "stone" }) => {
  const colors = {
    stone: "bg-stone-100 text-stone-700", emerald: "bg-emerald-100 text-emerald-700",
    violet: "bg-violet-100 text-violet-700", amber: "bg-amber-100 text-amber-700",
    blue: "bg-blue-100 text-blue-700", pink: "bg-pink-100 text-pink-700",
    orange: "bg-orange-100 text-orange-700", green: "bg-green-100 text-green-700",
  };
  return <span className={`${colors[color]} px-2 py-0.5 rounded-full text-xs font-medium`}>{children}</span>;
};

// === VUE IMPORT PRODUIT ===
const ProductImporter = ({ onProductImported }) => {
  const [url, setUrl] = useState('');
  const [status, setStatus] = useState('idle');
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleImport = async () => {
    if (!url.includes('aliexpress')) { setError('URL AliExpress invalide'); return; }
    setStatus('scraping'); setError(null);
    
    try {
      const response = await fetch(`${API_BASE}/products/import/preview`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ aliexpress_url: url }),
      });
      if (!response.ok) throw new Error('Erreur scraping');
      setStatus('processing');
      const data = await response.json();
      setResult(data); setStatus('done');
    } catch (err) {
      setError(err.message); setStatus('error');
    }
  };

  const handlePushShopify = async () => {
    setStatus('pushing');
    try {
      const response = await fetch(`${API_BASE}/products/import`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ aliexpress_url: url, auto_publish: false }),
      });
      const data = await response.json();
      if (data.success) setResult(prev => ({ ...prev, ...data }));
      setStatus('done');
    } catch (err) {
      setError(err.message); setStatus('error');
    }
  };

  return (
    <div className="space-y-8 animate-in">
      <div>
        <h2 className="text-3xl font-light text-stone-900">Import Produit</h2>
        <p className="text-stone-500 mt-1">Scrapez AliExpress et générez le contenu SEO automatiquement</p>
      </div>

      <Card className="p-6">
        <div className="flex gap-4">
          <input type="url" value={url} onChange={(e) => setUrl(e.target.value)}
            placeholder="https://fr.aliexpress.com/item/..."
            className="flex-1 px-4 py-3.5 bg-stone-50 border border-stone-200 rounded-xl focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500" />
          <Button variant="gold" size="lg" onClick={handleImport} disabled={!url || status === 'scraping'}>
            {status === 'scraping' ? 'Scraping...' : 'Analyser'}
          </Button>
        </div>
        {error && <div className="mt-4 p-4 bg-red-50 border border-red-100 rounded-xl flex items-center gap-3 text-red-700">
          <AlertCircle className="w-5 h-5" />{error}
        </div>}
      </Card>

      {status !== 'idle' && (
        <Card className="p-6">
          <div className="flex items-center justify-between">
            <Step n={1} label="Scraping" status={status === 'scraping' ? 'active' : status !== 'idle' ? 'done' : 'pending'} />
            <ChevronRight className="w-5 h-5 text-stone-300" />
            <Step n={2} label="Génération SEO" status={status === 'processing' ? 'active' : ['done','pushing'].includes(status) ? 'done' : 'pending'} />
            <ChevronRight className="w-5 h-5 text-stone-300" />
            <Step n={3} label="Push Shopify" status={status === 'pushing' ? 'active' : result?.shopify_product_id ? 'done' : 'pending'} />
          </div>
        </Card>
      )}

      {result?.processed_product && (
        <Card className="overflow-hidden">
          <div className="grid grid-cols-1 lg:grid-cols-2">
            <div className="bg-stone-100 p-6">
              <div className="aspect-square rounded-xl overflow-hidden bg-white shadow-inner">
                <img src={result.processed_product.images?.[0]} alt="" className="w-full h-full object-contain" />
              </div>
            </div>
            <div className="p-6 space-y-6">
              <div>
                <Badge color="amber">{result.processed_product.product_type}</Badge>
                <h3 className="text-2xl font-medium text-stone-900 mt-3">{result.processed_product.title}</h3>
                <p className="text-stone-500 text-sm mt-2">{result.processed_product.meta_description}</p>
              </div>
              <div className="flex items-baseline gap-3">
                <span className="text-3xl font-semibold">{result.processed_product.price_eur}€</span>
                {result.scraped_product?.raw_price_eur && 
                  <span className="text-sm text-stone-400">Coût: {result.scraped_product.raw_price_eur.toFixed(2)}€</span>}
              </div>
              {result.processed_product.variants?.length > 1 && (
                <div>
                  <h4 className="text-sm font-medium text-stone-700 mb-2">{result.processed_product.variants.length} variantes</h4>
                  <div className="flex flex-wrap gap-2">
                    {result.processed_product.variants.slice(0, 6).map((v, i) => (
                      <span key={i} className="px-2 py-1 bg-stone-100 rounded text-xs">{v.option1_value}</span>
                    ))}
                  </div>
                </div>
              )}
              <div className="flex gap-3 pt-4 border-t border-stone-100">
                {result.shopify_product_id ? (
                  <Button variant="secondary" onClick={() => window.open(result.shopify_product_url, '_blank')}>
                    <ExternalLink className="w-4 h-4" />Voir Shopify
                  </Button>
                ) : (
                  <Button variant="gold" onClick={handlePushShopify} disabled={status === 'pushing'}>
                    <Plus className="w-4 h-4" />Ajouter à Shopify
                  </Button>
                )}
                <Button variant="secondary" onClick={() => onProductImported?.(result.processed_product)}>
                  <Wand2 className="w-4 h-4" />Créer visuels
                </Button>
              </div>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
};

const Step = ({ n, label, status }) => {
  const styles = {
    pending: "bg-stone-100 text-stone-400 border-stone-200",
    active: "bg-amber-100 text-amber-700 border-amber-300 animate-pulse",
    done: "bg-emerald-100 text-emerald-700 border-emerald-300",
  };
  return (
    <div className="flex items-center gap-3">
      <div className={`w-8 h-8 rounded-full border-2 flex items-center justify-center text-sm font-medium ${styles[status]}`}>
        {status === 'done' ? <Check className="w-4 h-4" /> : n}
      </div>
      <span className={status === 'pending' ? 'text-stone-400' : 'text-stone-700'}>{label}</span>
    </div>
  );
};

// === VUE STUDIO CRÉATIF ===
const CreativeStudio = ({ initialProduct }) => {
  const [selectedStyle, setSelectedStyle] = useState(STYLES[0]);
  const [mode, setMode] = useState('image');
  const [engine, setEngine] = useState(IMAGE_ENGINES[0]);
  const [cameraMotion, setCameraMotion] = useState(CAMERA_MOTIONS[0]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [result, setResult] = useState(null);
  const [product, setProduct] = useState(initialProduct || { image_url: '', title: '' });

  useEffect(() => {
    setEngine(mode === 'video' ? VIDEO_ENGINES[0] : IMAGE_ENGINES[0]);
  }, [mode]);

  const handleGenerate = async () => {
    if (!product.image_url || !product.title) { alert('Remplissez les champs produit'); return; }
    setIsGenerating(true); setResult(null);
    
    try {
      const endpoint = mode === 'video' ? '/creative/video/generate' : '/creative/image/generate';
      const response = await fetch(`${API_BASE}${endpoint}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          product_image_url: product.image_url, product_title: product.title,
          style: selectedStyle.id, engine: engine.id,
          ...(mode === 'video' && { camera_motion: cameraMotion.id, duration_seconds: 5 }),
        }),
      });
      setResult(await response.json());
    } catch (err) {
      setResult({ success: false, error: err.message });
    } finally {
      setIsGenerating(false);
    }
  };

  const engines = mode === 'video' ? VIDEO_ENGINES : IMAGE_ENGINES;

  return (
    <div className="space-y-8 animate-in">
      <div className="flex justify-between items-end">
        <div>
          <h2 className="text-3xl font-light text-stone-900">Studio Créatif</h2>
          <p className="text-stone-500 mt-1">Générez des visuels publicitaires premium</p>
        </div>
        <div className="flex bg-stone-100 p-1 rounded-xl">
          <button onClick={() => setMode('image')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all
              ${mode === 'image' ? 'bg-white shadow text-stone-900' : 'text-stone-500'}`}>
            <Camera className="w-4 h-4" />Photo
          </button>
          <button onClick={() => setMode('video')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all
              ${mode === 'video' ? 'bg-white shadow text-stone-900' : 'text-stone-500'}`}>
            <Film className="w-4 h-4" />Vidéo
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <div className="lg:col-span-4 space-y-6">
          <Card className="p-5 space-y-4">
            <h3 className="text-sm font-semibold text-stone-900 uppercase tracking-wider flex items-center gap-2">
              <Package className="w-4 h-4 text-amber-500" />Produit
            </h3>
            <input type="url" placeholder="URL de l'image produit..." value={product.image_url}
              onChange={(e) => setProduct({ ...product, image_url: e.target.value })}
              className="w-full px-3 py-2.5 bg-stone-50 border border-stone-200 rounded-lg text-sm" />
            <input type="text" placeholder="Nom du produit..." value={product.title}
              onChange={(e) => setProduct({ ...product, title: e.target.value })}
              className="w-full px-3 py-2.5 bg-stone-50 border border-stone-200 rounded-lg text-sm" />
            {product.image_url && (
              <div className="aspect-square rounded-lg overflow-hidden bg-stone-100 border">
                <img src={product.image_url} alt="" className="w-full h-full object-contain" />
              </div>
            )}
          </Card>

          <Card className="p-5 space-y-4">
            <h3 className="text-sm font-semibold text-stone-900 uppercase tracking-wider flex items-center gap-2">
              <Zap className="w-4 h-4 text-amber-500" />Moteur IA
            </h3>
            <div className="space-y-2">
              {engines.map((eng) => (
                <button key={eng.id} onClick={() => setEngine(eng)}
                  className={`w-full flex items-center justify-between p-3 rounded-xl border-2 transition-all
                    ${engine.id === eng.id ? 'border-amber-500 bg-amber-50' : 'border-stone-200 bg-white'}`}>
                  <span className="font-medium">{eng.name}</span>
                  <Badge color={eng.color}>{eng.badge}</Badge>
                </button>
              ))}
            </div>
          </Card>

          <Card className="p-5 space-y-4">
            <h3 className="text-sm font-semibold text-stone-900 uppercase tracking-wider flex items-center gap-2">
              <Palette className="w-4 h-4 text-amber-500" />Ambiance
            </h3>
            <div className="grid grid-cols-2 gap-2 max-h-56 overflow-y-auto">
              {STYLES.map(style => (
                <button key={style.id} onClick={() => setSelectedStyle(style)}
                  className={`relative aspect-square rounded-xl overflow-hidden border-2 transition-all
                    ${selectedStyle.id === style.id ? 'border-amber-500 ring-2 ring-amber-200' : 'border-transparent'}`}>
                  <img src={style.img} alt={style.name} className="absolute inset-0 w-full h-full object-cover" />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent" />
                  <span className="absolute bottom-2 left-2 text-white text-xs font-medium">{style.name}</span>
                  {selectedStyle.id === style.id && (
                    <div className="absolute top-2 right-2 w-5 h-5 bg-amber-500 rounded-full flex items-center justify-center">
                      <Check className="w-3 h-3 text-white" />
                    </div>
                  )}
                </button>
              ))}
            </div>
          </Card>

          {mode === 'video' && (
            <Card className="p-5 space-y-4">
              <h3 className="text-sm font-semibold text-stone-900 uppercase tracking-wider">Mouvement</h3>
              <select value={cameraMotion.id} onChange={(e) => setCameraMotion(CAMERA_MOTIONS.find(c => c.id === e.target.value))}
                className="w-full px-3 py-2.5 bg-stone-50 border border-stone-200 rounded-lg text-sm">
                {CAMERA_MOTIONS.map(cm => <option key={cm.id} value={cm.id}>{cm.name}</option>)}
              </select>
            </Card>
          )}

          <Button variant="gold" size="lg" className="w-full" onClick={handleGenerate} disabled={isGenerating || !product.image_url}>
            {isGenerating ? <>Génération...</> : <><Sparkles className="w-5 h-5" />Générer</>}
          </Button>
        </div>

        <div className="lg:col-span-8">
          <Card className="h-full min-h-[500px] overflow-hidden">
            {!result && !isGenerating && (
              <div className="h-full flex flex-col items-center justify-center text-stone-400 p-8">
                <div className="w-20 h-20 rounded-full bg-stone-100 flex items-center justify-center mb-4">
                  {mode === 'video' ? <Video className="w-8 h-8" /> : <ImageIcon className="w-8 h-8" />}
                </div>
                <p className="text-center">Configurez et lancez la génération</p>
              </div>
            )}
            
            {isGenerating && (
              <div className="h-full flex flex-col items-center justify-center p-8">
                <div className="relative">
                  <div className="w-24 h-24 rounded-full border-4 border-amber-200 border-t-amber-500 animate-spin" />
                  <Sparkles className="w-8 h-8 text-amber-500 absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2" />
                </div>
                <p className="mt-6 text-stone-900 font-medium">Génération avec {engine.name}...</p>
                <p className="text-stone-500 text-sm mt-2">{mode === 'video' ? '2-5 minutes' : 'Quelques secondes'}</p>
              </div>
            )}

            {result && !isGenerating && (
              <div className="h-full flex flex-col">
                {result.success ? (
                  <>
                    <div className="flex-1 bg-stone-900 flex items-center justify-center">
                      {mode === 'video' ? (
                        <video src={result.media_url} controls autoPlay loop className="max-h-full max-w-full" />
                      ) : (
                        <img src={result.media_url || result.media_urls?.[0]} alt="" className="max-h-full max-w-full object-contain" />
                      )}
                    </div>
                    <div className="p-4 bg-white border-t flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <Badge color="green"><CheckCircle2 className="w-3 h-3 inline mr-1" />Généré</Badge>
                        {result.generation_time_seconds && (
                          <span className="text-xs text-stone-500"><Clock className="w-3 h-3 inline mr-1" />{result.generation_time_seconds.toFixed(1)}s</span>
                        )}
                      </div>
                      <Button variant="secondary" size="sm" onClick={() => window.open(result.media_url, '_blank')}>
                        <Download className="w-4 h-4" />Télécharger
                      </Button>
                    </div>
                  </>
                ) : (
                  <div className="h-full flex flex-col items-center justify-center p-8 text-red-500">
                    <AlertCircle className="w-12 h-12 mb-4" />
                    <p className="font-medium">Erreur</p>
                    <p className="text-sm text-stone-500 mt-2">{result.error}</p>
                  </div>
                )}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
};

// === VUE SETTINGS ===
const SettingsView = () => {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE}/status`).then(r => r.json()).then(setStatus).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-amber-500" /></div>;

  return (
    <div className="space-y-8 max-w-3xl animate-in">
      <div>
        <h2 className="text-3xl font-light text-stone-900">Configuration</h2>
        <p className="text-stone-500 mt-1">Statut des connexions API</p>
      </div>

      <Card className="divide-y divide-stone-100">
        <div className="p-5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-green-100 flex items-center justify-center">
              <ShoppingBag className="w-5 h-5 text-green-600" />
            </div>
            <div>
              <h3 className="font-medium">Shopify</h3>
              <p className="text-sm text-stone-500">{status?.shopify?.store}</p>
            </div>
          </div>
          <Badge color={status?.shopify?.configured ? 'green' : 'stone'}>
            {status?.shopify?.configured ? 'Connecté' : 'Non configuré'}
          </Badge>
        </div>

        <div className="p-5">
          <h3 className="font-medium mb-4">Moteurs Vidéo</h3>
          <div className="grid grid-cols-3 gap-4">
            {Object.entries(status?.video_engines || {}).map(([key, ok]) => (
              <div key={key} className="flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${ok ? 'bg-green-500' : 'bg-stone-300'}`} />
                <span className="text-sm capitalize">{key}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="p-5">
          <h3 className="font-medium mb-4">Moteurs Image</h3>
          <div className="grid grid-cols-3 gap-4">
            {Object.entries(status?.image_engines || {}).map(([key, ok]) => (
              <div key={key} className="flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${ok ? 'bg-green-500' : 'bg-stone-300'}`} />
                <span className="text-sm capitalize">{key}</span>
              </div>
            ))}
          </div>
        </div>
      </Card>

      <Card className="p-5 bg-amber-50 border-amber-200">
        <div className="flex gap-4">
          <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0" />
          <div>
            <h3 className="font-medium text-amber-900">Configuration API</h3>
            <p className="text-sm text-amber-700 mt-1">
              Ajoutez vos clés API dans Railway &gt; Settings &gt; Variables
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
};

// === NAV ITEM ===
const NavItem = ({ icon: Icon, label, active, onClick, badge }) => (
  <button onClick={onClick}
    className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-all
      ${active ? 'bg-amber-50 text-amber-900' : 'text-stone-600 hover:bg-stone-50'}`}>
    <div className="flex items-center gap-3">
      <Icon className={`w-5 h-5 ${active ? 'text-amber-600' : ''}`} />
      {label}
    </div>
    {badge && <Badge color={active ? 'amber' : 'stone'}>{badge}</Badge>}
  </button>
);

// === APP PRINCIPALE ===
export default function App() {
  const [view, setView] = useState('dashboard');
  const [selectedProduct, setSelectedProduct] = useState(null);

  const handleProductImported = (product) => {
    setSelectedProduct({ image_url: product.images?.[0], title: product.title });
    setView('studio');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-stone-50 to-stone-100">
      {/* Sidebar */}
      <aside className="fixed inset-y-0 left-0 w-72 bg-white border-r border-stone-200 z-50 hidden lg:flex flex-col">
        <div className="h-20 flex items-center px-8 border-b border-stone-100">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-amber-400 to-amber-600 flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="text-xl font-semibold tracking-tight">LUXARMONIE</div>
              <div className="text-xs text-stone-400">OS v2.0</div>
            </div>
          </div>
        </div>
        
        <nav className="flex-1 p-4 space-y-1">
          <NavItem icon={LayoutDashboard} label="Dashboard" active={view === 'dashboard'} onClick={() => setView('dashboard')} />
          <div className="pt-6 pb-2 px-3 text-xs font-semibold text-stone-400 uppercase tracking-wider">Catalogue</div>
          <NavItem icon={ShoppingBag} label="Import Produit" active={view === 'importer'} onClick={() => setView('importer')} badge="AliExpress" />
          <div className="pt-6 pb-2 px-3 text-xs font-semibold text-stone-400 uppercase tracking-wider">Créatifs</div>
          <NavItem icon={Wand2} label="Studio IA" active={view === 'studio'} onClick={() => setView('studio')} badge="6 engines" />
        </nav>
        
        <div className="p-4 border-t border-stone-100">
          <NavItem icon={Settings} label="Paramètres" active={view === 'settings'} onClick={() => setView('settings')} />
        </div>
      </aside>

      {/* Main */}
      <main className="lg:pl-72 min-h-screen">
        <header className="h-20 border-b border-stone-200 bg-white/80 backdrop-blur-md sticky top-0 z-40 px-8 flex items-center justify-between">
          <h1 className="text-lg font-medium">
            {view === 'dashboard' && 'Dashboard'}
            {view === 'importer' && 'Import Produit'}
            {view === 'studio' && 'Studio Créatif'}
            {view === 'settings' && 'Paramètres'}
          </h1>
          <div className="flex items-center gap-2 px-3 py-1.5 bg-emerald-50 text-emerald-700 rounded-full text-xs font-medium border border-emerald-100">
            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            Backend connecté
          </div>
        </header>

        <div className="p-8 max-w-7xl mx-auto">
          {view === 'dashboard' && (
            <div className="text-center py-20">
              <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-amber-400 to-amber-600 flex items-center justify-center mx-auto mb-6">
                <Sparkles className="w-10 h-10 text-white" />
              </div>
              <h2 className="text-2xl font-light">Bienvenue sur Luxarmonie OS</h2>
              <p className="text-stone-500 mt-2 max-w-md mx-auto">
                Importez des produits AliExpress et générez des visuels publicitaires premium avec l'IA.
              </p>
              <div className="flex justify-center gap-4 mt-8">
                <Button variant="gold" onClick={() => setView('importer')}><Plus className="w-4 h-4" />Importer un produit</Button>
                <Button variant="secondary" onClick={() => setView('studio')}><Wand2 className="w-4 h-4" />Ouvrir le Studio</Button>
              </div>
            </div>
          )}
          {view === 'importer' && <ProductImporter onProductImported={handleProductImported} />}
          {view === 'studio' && <CreativeStudio initialProduct={selectedProduct} />}
          {view === 'settings' && <SettingsView />}
        </div>
      </main>
    </div>
  );
}
