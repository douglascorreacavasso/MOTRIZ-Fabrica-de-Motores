"""Offline commercial intelligence core. No network access, no external dependencies."""
import csv, json, re, sqlite3, unicodedata, hashlib
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from difflib import SequenceMatcher
from html.parser import HTMLParser

VERSION='0.5.0'

def norm(x):
    return ' '.join(re.findall(r'[a-z0-9]+', unicodedata.normalize('NFKD',str(x or '')).encode('ascii','ignore').decode().lower()))

def gtin(x):
    s=str(x or '').strip()
    if not s: return ''
    if not re.fullmatch(r'\d{8}|\d{12}|\d{13}|\d{14}',s) or set(s)=={'0'}: raise ValueError('GTIN inválido')
    if (sum(int(c)*(3 if i%2==0 else 1) for i,c in enumerate(reversed(s[:-1])))+int(s[-1]))%10: raise ValueError('Dígito verificador GTIN inválido')
    return s.zfill(14)

def money(x):
    try:
        d=Decimal(str(x))
        if not d.is_finite() or d<0 or d>Decimal('1000000000000'): raise ValueError('Valor monetário fora do intervalo')
        return int((d*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
    except (InvalidOperation,ValueError,TypeError): raise ValueError('Valor monetário inválido: '+str(x)) from None

def now(): return datetime.now(timezone.utc).isoformat(timespec='microseconds')

def stamp(x):
    if not x: return now()
    d=datetime.fromisoformat(str(x).replace('Z','+00:00'))
    if d.tzinfo is None: raise ValueError('Data deve incluir fuso horário')
    return d.astimezone(timezone.utc).isoformat(timespec='microseconds')

@dataclass(frozen=True)
class Offer:
    source:str; external_id:str; title:str; currency:str; price_cents:int; observed_at:str
    brand:str=''; model:str=''; gtin:str=''; category:str=''; variant:str=''; condition:str=''; seller:str=''; url:str=''; shipping_cents:int|None=None; stock:str='unknown'; region:str=''; unit:str=''; demo:bool=False

    @classmethod
    def parse(cls,row):
        def s(k): return str(row.get(k) or '').strip()
        for k in ('source','external_id','title','currency'):
            if not s(k): raise ValueError('Campo obrigatório: '+k)
        currency=s('currency').upper()
        if currency not in ('BRL','USD','EUR','GBP','CNY','JPY','ARS','CLP','MXN','CAD','AUD'): raise ValueError('Moeda não suportada')
        if currency in ('JPY','CLP'): raise ValueError('Moeda sem centavos não suportada nesta versão')
        condition=norm(s('condition')) or 'unknown'
        if condition not in ('new','used','refurbished','unknown'): raise ValueError('condition: new, used, refurbished, unknown')
        stock=norm(s('stock')) or 'unknown'
        if stock not in ('in stock','out of stock','unknown','preorder'): raise ValueError('stock: in_stock, out_of_stock, unknown, preorder')
        demo=s('demo').lower() in ('1','true','yes','sim')
        return cls(s('source'),s('external_id'),s('title'),currency,money(row.get('price')),stamp(s('observed_at')),s('brand'),s('model'),gtin(s('gtin')),s('category'),s('variant'),condition,s('seller'),s('url'),money(row['shipping']) if row.get('shipping') not in (None,'') else None,stock,s('region'),s('unit'),demo)

    @property
    def total(self): return None if self.shipping_cents is None else self.price_cents+self.shipping_cents

def similarity(a,b):
    A,B=set(norm(a).split()),set(norm(b).split())
    return round(.5*len(A&B)/max(1,len(A|B))+.5*SequenceMatcher(None,norm(a),norm(b),autojunk=False).ratio(),4)

def match(a,b):
    from .engines import text_evidence
    conflicts=[]; evidence=[]; missing=[]
    for field in ('brand','model','category','variant','condition','unit'):
        x,y=norm(getattr(a,field)),norm(getattr(b,field))
        if x in ('','unknown') or y in ('','unknown'): missing.append(field)
        elif x!=y: conflicts.append(field)
        else: evidence.append(field+' coincide')
    if a.gtin and b.gtin and a.gtin!=b.gtin: conflicts.append('gtin')
    text=similarity(a.title,b.title)
    same_gtin=bool(a.gtin and a.gtin==b.gtin)
    strong=bool(norm(a.brand) and norm(a.model) and norm(a.brand)==norm(b.brand) and norm(a.model)==norm(b.model))
    if same_gtin: evidence.append('GTIN com dígito válido coincide; titularidade não verificada')
    if a.demo!=b.demo: conflicts.append('ambiente demonstração/real')
    if conflicts:
        label='VARIANTE' if strong and set(conflicts)<= {'variant','gtin','unit'} and ('variant' in conflicts or 'unit' in conflicts) and not same_gtin else 'CONFLITO'
    elif same_gtin: label='MESMO_GTIN_REVISAR' if missing else 'IDENTIDADE_CANDIDATA'
    elif strong: label='MODELO_CANDIDATO' if not missing else 'MODELO_REVISAR'
    elif text>=.48: label='SEMELHANTE_REVISAR'
    else: label='SEM_EVIDENCIA'
    score=round((.6 if same_gtin else .35 if strong else 0)+.2*text+.2*len(evidence[:6])/6,3)
    if conflicts: score=min(score,.29)
    return {'classification':label,'score_heuristico':score,'similaridade_textual':text,'evidence':evidence,'conflicts':conflicts,'missing':missing,'algorithm':VERSION,'probabilidade_calibrada':False, 'text_evidence': text_evidence(a.title,b.title)}

class Store:
    def __init__(self,path):
        self.path=str(path); self.db=sqlite3.connect(self.path); self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL'); self.db.execute('PRAGMA foreign_keys=ON')
        version=self.db.execute('PRAGMA user_version').fetchone()[0]
        if version not in (0,1,2): raise ValueError('Versão de banco incompatível')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS observations(id INTEGER PRIMARY KEY, source TEXT NOT NULL, external_id TEXT NOT NULL, observed_at TEXT NOT NULL, demo INTEGER NOT NULL, payload TEXT NOT NULL, sha256 TEXT NOT NULL, UNIQUE(source,external_id,observed_at,demo)); CREATE INDEX IF NOT EXISTS latest_idx ON observations(source,external_id,demo,observed_at); CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, left_hash TEXT NOT NULL,right_hash TEXT NOT NULL, verdict TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL); CREATE TABLE IF NOT EXISTS watches(id INTEGER PRIMARY KEY, source TEXT NOT NULL, external_id TEXT NOT NULL, demo INTEGER NOT NULL, currency TEXT NOT NULL, target INTEGER NOT NULL, fingerprint TEXT NOT NULL, UNIQUE(source,external_id,demo,currency)); ''')
        if 'demo' not in {r['name'] for r in self.db.execute('PRAGMA table_info(reviews)')}:
            with self.db:
                self.db.execute('ALTER TABLE reviews ADD COLUMN demo INTEGER')
        self.db.execute('PRAGMA user_version=2')
    def close(self): self.db.close()
    def ingest(self,rows):
        offers=[Offer.parse(r) for r in rows]
        if len(offers)>100000: raise ValueError('Máximo de 100 mil registros por lote')
        count=0
        with self.db:
            for o in offers:
                raw=json.dumps(asdict(o),ensure_ascii=False,sort_keys=True,separators=(',',':')); digest=hashlib.sha256(raw.encode()).hexdigest()
                old=self.db.execute('SELECT sha256 FROM observations WHERE source=? AND external_id=? AND observed_at=? AND demo=?',(o.source,o.external_id,o.observed_at,int(o.demo))).fetchone()
                if old:
                    if old[0]!=digest: raise ValueError('Observação conflitante no mesmo instante: '+o.external_id)
                    continue
                self.db.execute('INSERT INTO observations(source,external_id,observed_at,demo,payload,sha256) VALUES(?,?,?,?,?,?)',(o.source,o.external_id,o.observed_at,int(o.demo),raw,digest)); count+=1
        return count
    def latest(self,demo=False):
        rows=self.db.execute('''SELECT o.payload FROM observations o WHERE o.demo=? AND NOT EXISTS(SELECT 1 FROM observations n WHERE n.source=o.source AND n.external_id=o.external_id AND n.demo=o.demo AND n.observed_at>o.observed_at) ORDER BY o.source,o.external_id''',(int(demo),))
        return [Offer(**json.loads(r[0])) for r in rows]
    def history(self,o):
        return [Offer(**json.loads(r[0])) for r in self.db.execute('SELECT payload FROM observations WHERE source=? AND external_id=? AND demo=? ORDER BY observed_at',(o.source,o.external_id,int(o.demo)))]
    def search(self,q,demo=False):
        tokens=norm(q).split()
        return [o for o in self.latest(demo) if all(t in norm(' '.join([o.title,o.brand,o.model,o.gtin,o.category,o.seller,o.source])) for t in tokens)]
    def candidates(self,o,limit=20):
        result=[(b,match(o,b)) for b in self.latest(o.demo) if (o.source,o.external_id)!=(b.source,b.external_id)]
        return sorted(result,key=lambda v:(v[1]['classification'] in ('IDENTIDADE_CANDIDATA','MESMO_GTIN_REVISAR','MODELO_CANDIDATO','MODELO_REVISAR'),v[1]['score_heuristico']),reverse=True)[:limit]
    def review(self,a,b,verdict,note):
        if verdict not in ('identico','equivalente_funcional','variante','diferente','incerto') or not note.strip(): raise ValueError('Parecer e evidência obrigatórios')
        if a.demo!=b.demo: raise ValueError('Não misturar demonstração e dados reais')
        def digest(o): return hashlib.sha256(json.dumps(asdict(o),ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        h=sorted((digest(a),digest(b)))
        with self.db: self.db.execute('INSERT INTO reviews(left_hash,right_hash,verdict,note,created_at,demo) VALUES(?,?,?,?,?,?)',(*h,verdict,note,now(),int(a.demo)))
    def fingerprint(self,o):
        return json.dumps([norm(getattr(o,k)) for k in ("gtin","brand","model","category","variant","condition","unit","region")],ensure_ascii=False)
    def watch(self,o,target):
        with self.db: self.db.execute('INSERT INTO watches(source,external_id,demo,currency,target,fingerprint) VALUES(?,?,?,?,?,?) ON CONFLICT(source,external_id,demo,currency) DO UPDATE SET target=excluded.target,fingerprint=excluded.fingerprint',(o.source,o.external_id,int(o.demo),o.currency,money(target),self.fingerprint(o)))
    def alerts(self,demo=False):
        targets={(r['source'],r['external_id'],r['currency'],r['fingerprint']):r['target'] for r in self.db.execute('SELECT * FROM watches WHERE demo=?',(int(demo),))}
        result=[]
        for o in self.latest(demo):
            t=targets.get((o.source,o.external_id,o.currency,self.fingerprint(o)))
            if t is not None and o.total is not None and o.stock=='in stock' and o.total<=t: result.append({'offer':asdict(o),'target_cents':t,'total_cents':o.total,'type':'target_reached'})
        return result
    def backup(self,path):
        if Path(path).resolve()==Path(self.path).resolve() or Path(path).exists(): raise ValueError('Backup requer caminho novo')
        dest=sqlite3.connect(path)
        try: self.db.backup(dest)
        finally: dest.close()
    def report(self,demo=False):
        return {'schema':'mercurio.report.v1','version':VERSION,'generated_at':now(),'demo':demo,'offers':[asdict(o) for o in self.latest(demo)],'alerts':self.alerts(demo)}

def price_analysis(history):
    if not history: return {'status':'sem dados'}
    latest=history[-1]
    comparable=[o.total for o in history[:-1] if (o.currency,o.variant,o.condition,o.unit,o.region,o.gtin,o.brand,o.model)==(latest.currency,latest.variant,latest.condition,latest.unit,latest.region,latest.gtin,latest.brand,latest.model) and o.total is not None and o.stock=='in stock']
    if latest.total is None or latest.stock!='in stock' or not comparable: return {'status':'dados insuficientes','historico_comparavel':len(comparable)}
    low=min(comparable)
    return {'status':'observado','historico_comparavel':len(comparable),'menor_anterior_cents':low,'atual_cents':latest.total,'abaixo_do_minimo_anterior':latest.total<low,'variacao_pct':round((latest.total-low)*100/low,2) if low else None}

def margin(sale,cost,freight,taxes,fees):
    v,c,f,t,k=map(money,(sale,cost,freight,taxes,fees)); net=v-c-f-t-k
    return {'receita_cents':v,'custo_total_cents':c+f+t+k,'resultado_cents':net,'margem_pct':round(net*100/v,2) if v else None}

class JSONLD(HTMLParser):
    def __init__(self): super().__init__(); self.active=False; self.buf=[]; self.docs=[]
    def handle_starttag(self,tag,attrs):
        if tag=='script' and dict(attrs).get('type','').lower()=='application/ld+json': self.active=True; self.buf=[]
    def handle_data(self,data):
        if self.active: self.buf.append(data)
    def handle_endtag(self,tag):
        if tag=='script' and self.active:
            self.active=False
            try: self.docs.append(json.loads(''.join(self.buf)))
            except json.JSONDecodeError: pass

def schema_products(path,source):
    """Extract explicit Offer objects from locally saved HTML; never download or infer price."""
    p=JSONLD(); p.feed(Path(path).read_text(encoding='utf-8'))
    def walk(v):
        if isinstance(v,list):
            for x in v: yield from walk(x)
        if isinstance(v,dict):
            yield v
            for x in v.values(): yield from walk(x)
    rows=[]; seen=set()
    for d in walk(p.docs):
        types=d.get('@type',[]); types=[types] if isinstance(types,str) else types
        if 'Product' not in types: continue
        offers=d.get('offers',[]); offers=[offers] if isinstance(offers,dict) else offers
        for o in offers:
            if not isinstance(o,dict) or o.get('@type')!='Offer' or 'price' not in o or not o.get('priceCurrency'): continue
            key=o.get('url') or o.get('@id') or o.get('sku')
            if not key or key in seen: continue
            seen.add(key); brand=d.get('brand',''); brand=brand.get('name','') if isinstance(brand,dict) else brand
            seller=o.get('seller',''); seller=seller.get('name','') if isinstance(seller,dict) else seller
            av=str(o.get('availability','')).rsplit('/',1)[-1]; cond=str(o.get('itemCondition','')).rsplit('/',1)[-1]
            rows.append({'source':source,'external_id':str(key),'title':d.get('name',''),'brand':brand,'model':d.get('mpn',''),'gtin':next((d.get(k) for k in ('gtin14','gtin13','gtin12','gtin8','gtin') if d.get(k)),''),'price':o['price'],'currency':o['priceCurrency'],'url':o.get('url',''),'seller':seller,'stock':{'InStock':'in_stock','OutOfStock':'out_of_stock','PreOrder':'preorder'}.get(av,'unknown'),'condition':{'NewCondition':'new','UsedCondition':'used','RefurbishedCondition':'refurbished'}.get(cond,'unknown')})
    return rows

def read_rows(path):
    p=Path(path)
    if p.stat().st_size>50*1024*1024: raise ValueError('Arquivo maior que 50 MiB')
    if p.suffix.lower()=='.csv':
        with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
    if p.suffix.lower()=='.json':
        d=json.loads(p.read_text(encoding='utf-8-sig'))
        if isinstance(d,list) and all(isinstance(r,dict) for r in d): return d
    raise ValueError('Use CSV ou JSON com lista de registros')
