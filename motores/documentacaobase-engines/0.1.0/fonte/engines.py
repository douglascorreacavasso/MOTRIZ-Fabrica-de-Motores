"""Local specialist engines. Optional dependencies degrade explicitly."""
import base64, binascii, hashlib, io, json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from .core import Offer, schema_products, now

try:
    from rapidfuzz import fuzz
except ImportError:
    fuzz = None
try:
    from PIL import Image, ImageOps, UnidentifiedImageError
except ImportError:
    Image = ImageOps = None


def capabilities():
    return {'rapidfuzz': fuzz is not None, 'pillow': Image is not None,
            'snapshot_monitor': True, 'remote_collection': False, 'manual_https_cli_experimental': True}


def text_evidence(a, b):
    from .core import norm, similarity
    a, b = norm(a), norm(b)
    if fuzz is None:
        return {'engine': 'stdlib', 'score': similarity(a,b)}
    return {'engine': 'RapidFuzz', 'score': round((fuzz.ratio(a,b)+fuzz.token_sort_ratio(a,b))/200,4)}


def photo(encoded):
    if Image is None: raise ValueError('Instale Pillow para comparar fotografias')
    if not isinstance(encoded,str) or len(encoded)>6_000_000: raise ValueError('Imagem acima do limite de 4 MiB')
    try: raw=base64.b64decode(encoded,validate=True)
    except (ValueError,binascii.Error): raise ValueError('Imagem inválida') from None
    if len(raw)>4*1024*1024: raise ValueError('Imagem acima do limite de 4 MiB')
    try:
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ('PNG','JPEG','WEBP') or im.width*im.height>20_000_000: raise ValueError('Formato ou dimensões não suportados')
            im=ImageOps.exif_transpose(im).convert('RGBA'); bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im);im=bg.convert('RGB')
            gray=im.convert('L').resize((9,8),Image.Resampling.LANCZOS); p=list(gray.get_flattened_data()); bits=[p[i]>p[i+1] for i in range(72) if i%9!=8]
            small=im.resize((64,64)); hist=Counter((r//64,g//64,b//64) for r,g,b in small.get_flattened_data());
            return hashlib.sha256(raw).hexdigest(),bits,hist,im.size
    except (OSError,Image.DecompressionBombError) as exc: raise ValueError('Imagem inválida ou corrompida') from exc


def compare_photos(a,b):
    ha,da,ca,sa=photo(a); hb,db,cb,sb=photo(b)
    shape=1-sum(x!=y for x,y in zip(da,db))/64
    color=sum(min(ca[k],cb[k]) for k in ca.keys()|cb.keys())/4096
    return {'engine':'Pillow / dHash + histograma RGB','same_file':ha==hb,'shape_score':round(shape,4),'color_score':round(color,4),'sha256':[ha,hb],'sizes':[sa,sb],'identity_confirmed':False}


def snapshot_import(store,source,html,demo=False):
    if not isinstance(source,str): raise ValueError('Fonte inválida')
    source=source.strip()
    if not source or len(source)>200: raise ValueError('Informe uma fonte (até 200 caracteres)')
    if not isinstance(html,str) or len(html.encode())>8*1024*1024: raise ValueError('HTML acima de 8 MiB')
    digest=hashlib.sha256(html.encode()).hexdigest()
    store.db.execute('CREATE TABLE IF NOT EXISTS local_snapshots(id INTEGER PRIMARY KEY,source TEXT NOT NULL,demo INTEGER NOT NULL,digest TEXT NOT NULL,observed_at TEXT NOT NULL,summary TEXT NOT NULL)')
    with TemporaryDirectory() as td:
        p=Path(td)/'capture.html';p.write_text(html,encoding='utf-8'); rows=schema_products(p,source)
    if not rows: raise ValueError('Nenhuma oferta explícita JSON-LD encontrada; catálogo preservado')
    at=now(); rows=[dict(r,observed_at=at,demo=demo) for r in rows]; offers=[Offer.parse(r) for r in rows]
    current={o.external_id:{'title':o.title,'price_cents':o.price_cents,'currency':o.currency,'stock':o.stock,'condition':o.condition,'gtin':o.gtin,'model':o.model} for o in offers}
    with store.db:
        store.db.execute('BEGIN IMMEDIATE')
        prev=store.db.execute('SELECT digest,summary FROM local_snapshots WHERE source=? AND demo=? ORDER BY id DESC LIMIT 1',(source,int(demo))).fetchone()
        if prev and prev[0]==digest: return {'status':'unchanged','imported':0,'events':[],'sha256':digest}
        previous=json.loads(prev[1]) if prev else {}; events=[]
        for k in sorted(current.keys()|previous.keys()):
            if k not in previous: events.append({'id':k,'type':'added'})
            elif k not in current: events.append({'id':k,'type':'absent_in_capture'})
            else:
                changes={f:[previous[k][f],v] for f,v in current[k].items() if previous[k][f]!=v}
                if changes: events.append({'id':k,'type':'changed','fields':changes})
        store.db.execute('INSERT INTO local_snapshots(source,demo,digest,observed_at,summary) VALUES(?,?,?,?,?)',(source,int(demo),digest,at,json.dumps(current,ensure_ascii=False)))
        n=store.ingest(rows)
    return {'status':'recorded','imported':n,'events':events,'sha256':digest}
