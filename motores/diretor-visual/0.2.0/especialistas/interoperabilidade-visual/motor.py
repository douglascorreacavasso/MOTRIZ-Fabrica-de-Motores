"""Adaptadores puros de cor; nenhum arquivo aberto, escrito ou enviado por este motor."""
import json, math, re, hashlib, struct, zlib, base64
from collections import Counter
HEX=re.compile(r'^#[0-9a-fA-F]{6}$')
SHA=re.compile(r'^[0-9a-f]{64}$')
ENGINES={'LOCAL-RGBA','OTA','OCROTA','VOTRA','IRIS','CIS','JANUS','GARIMPO'}
TARGETS={'CROMAVEU','FOTON','CIS','PLAYER','RIP'}
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode('utf-8')).hexdigest()
def obj(v,k):
    if not isinstance(v,dict):raise ValueError(k+' deve ser objeto')
    return v
def integer(x,lo,hi,k):
    if type(x) is not int or not lo<=x<=hi:raise ValueError(k+' inteiro invalido')
    return x
def num(x,lo,hi,k):
    if type(x) not in (float,int) or not math.isfinite(x) or not lo<=x<=hi:raise ValueError(k+' numero invalido')
    return x
def txt(x,k,n=100):
    if not isinstance(x,str) or not 1<=len(x)<=n:raise ValueError(k+' texto invalido')
    return x
def color(x):
    if not isinstance(x,str) or not HEX.fullmatch(x):raise ValueError('cor RGB invalida')
    return x
def box(x):
    if not isinstance(x,list) or len(x)!=4:raise ValueError('caixa requer x,y,w,h')
    xx,y,w,h=[num(z,0,1,'caixa') for z in x]
    if w<=0 or h<=0 or xx+w>1.00001 or y+h>1.00001:raise ValueError('caixa excede imagem ou vazia')
    return [xx,y,w,h]
def palettes(p):
    if not isinstance(p,list) or not 0<=len(p)<=20:raise ValueError('paleta invalida (max 20)')
    out=[]
    for x in p:
        if isinstance(x,str):out.append({'color':color(x),'weight':1/max(1,len(p))})
        else:
            x=obj(x,'paleta.item')
            out.append({'color':color(x.get('color')),'weight':num(x.get('weight'),0,1,'weight')})
    if sum(x['weight'] for x in out)>1.00001:raise ValueError('pesos de paleta excedem 1')
    if len(set(x['color'].lower() for x in out))!=len(out):raise ValueError('cores duplicadas na paleta')
    return out
def regions(rs):
    if not isinstance(rs,list) or len(rs)>256:raise ValueError('regioes invalidas')
    out=[]
    for x in rs:
        x=obj(x,'regiao');xx,y,w,h=box([x.get(k) for k in ('x','y','w','h')])
        out.append({'x':xx,'y':y,'w':w,'h':h,'color':color(x.get('color'))})
    return out
def perception(r,sha,w,h):
    r=obj(r,'perception')
    if r.get('schema')!='cromaveu.perception/v1' or r.get('engine') not in ENGINES:raise ValueError('schema/engine de percepcao invalido')
    if r.get('sourceSha256')!=sha or r.get('width')!=w or r.get('height')!=h:raise ValueError('identidade de origem divergente')
    version=txt(r.get('version'),'version')
    return {'schema':'cromaveu.perception/v1','engine':r['engine'],'version':version,'sourceSha256':sha,'width':w,'height':h,
            'palette':palettes(r.get('palette')),'regions':regions(r.get('regions'))}
def mine_rgba(data,sw,sh,sha,w,h):
    n=sw*sh
    if n>65536 or not isinstance(data,list) or len(data)!=n*4 or any(type(x) is not int or not 0<=x<=255 for x in data):raise ValueError('amostra RGBA invalida')
    # Same bounded 24-bin RGB quantization as current CROMAVEU mineRGBA.
    def dominant(x0,y0,x1,y1):
        c=Counter();total=0
        for y in range(y0,y1):
            for x in range(x0,x1):
                i=(y*sw+x)*4
                if data[i+3]<128:continue
                k='#'+''.join(f'{min(255,v//24*24+12):02x}' for v in data[i:i+3])
                c[k]+=1;total+=1
        return [{'color':k,'weight':v/max(1,total)} for k,v in sorted(c.items(),key=lambda i:(-i[1],i[0]))]
    p=dominant(0,0,sw,sh)[:8];rs=[];cols=min(4,sw);rows=min(4,sh)
    for j in range(rows):
        for i in range(cols):
            x0=i*sw//cols;x1=(i+1)*sw//cols;y0=j*sh//rows;y1=(j+1)*sh//rows
            q=dominant(x0,y0,x1,y1)
            if q:rs.append({'x':x0/sw,'y':y0/sh,'w':(x1-x0)/sw,'h':(y1-y0)/sh,'color':q[0]['color']})
    return {'schema':'cromaveu.perception/v1','engine':'LOCAL-RGBA','version':'1.0','sourceSha256':sha,'width':w,'height':h,'palette':p,'regions':rs}
def curve(p):
    if not isinstance(p,list) or len(p)!=3 or any(type(x) is not int or not 0<=x<=255 for x in p) or sorted(p)!=p:raise ValueError('curva requer 3 pontos crescentes 0..255')
    xs=(0,64,128,192,255);ys=(0,*p,255);out=[]
    for i in range(4):
        out.extend(round(ys[i]+(ys[i+1]-ys[i])*(x-xs[i])/(xs[i+1]-xs[i])) for x in range(xs[i],xs[i+1]))
    return out+[255]
def foton(f):
    f=obj(f,'foton')
    if set(f)-{'lut','curve','channel_curves','intensidade','formato','versao'}:raise ValueError('campo FOTON desconhecido')
    if 'formato' in f and f['formato']!='foton-lut':raise ValueError('formato LUT invalido')
    if 'versao' in f and (type(f['versao']) is not int or f['versao']!=1):raise ValueError('versao LUT invalida')
    if sum(k in f for k in ('lut','curve','channel_curves'))!=1:raise ValueError('indique exatamente uma LUT ou curva')
    intensity=integer(f.get('intensidade',100),0,100,'intensidade')
    if 'lut' in f:
        lut=f['lut']
        if not isinstance(lut,list) or len(lut)!=3 or any(not isinstance(c,list) or len(c)!=256 or any(type(x) is not int or not 0<=x<=255 for x in c) for c in lut):raise ValueError('LUT requer 3 canais de 256 inteiros')
        lut=[c.copy() for c in lut]
    elif 'curve' in f:
        c=curve(f['curve']);lut=[c.copy() for _ in range(3)]
    else:
        p=f['channel_curves']
        if not isinstance(p,list) or len(p)!=3:raise ValueError('3 curvas RGB requeridas')
        lut=[curve(c) for c in p]
    return {'formato':'foton-lut','versao':1,'lut':lut,'intensidade':intensity}
def png_palette(p):
    # 32-pixel stripes, opaque RGB PNG, deterministic; pure data payload for caller.
    if not p:raise ValueError('paleta vazia para swatch')
    def chunk(tag,b):return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b)&0xffffffff)
    colors=[bytes.fromhex(x['color'][1:]) for x in p]
    w=32*len(colors);h=32;row=b'\0'+b''.join(c*32 for c in colors)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(row*h,9))+chunk(b'IEND',b'')
def cis(c,p):
    c=obj(c,'cis');bb=box(c.get('box',[0,0,1,1]));force=num(c.get('force',7),0,10,'force');where=c.get('where','tudo')
    if where not in ('tudo','objetos'):raise ValueError('where CIS invalido')
    mode=c.get('mode','palette')
    assets=[]
    if mode=='color':recipe={'fonte':'cor','cor':color(c.get('color'))}
    elif mode=='palette':
        b=png_palette(p);h=hashlib.sha256(b).hexdigest();name='paleta-'+h[:20]+'.png'
        assets=[{'relative_path':'assets/'+name,'encoding':'base64','mime':'image/png','sha256':h,'bytes':len(b),'content':base64.b64encode(b).decode('ascii')}]
        recipe={'fonte':'imagem','img':'assets/'+name}
    else:raise ValueError('mode CIS invalido')
    recipe.update({'forca':force,'onde':where,'padrao':'nenhum'})
    return {'element':{'tipo':'paleta','caixa':bb,'paleta':recipe},'assets':assets}
def run(e):
    d=obj(obj(e,'entrada').get('dados'),'dados')
    sha=d.get('sourceSha256')
    if not isinstance(sha,str) or not SHA.fullmatch(sha):raise ValueError('sourceSha256 deve ser 64 hex minusculos')
    w=integer(d.get('width'),1,30000000,'width');h=integer(d.get('height'),1,30000000,'height')
    if w*h>30000000:raise ValueError('origem acima de 30 megapixels')
    ts=d.get('targets',sorted(TARGETS))
    if not isinstance(ts,list) or not ts or len(ts)>5 or any(t not in TARGETS for t in ts) or len(set(ts))!=len(ts):raise ValueError('targets invalido')
    ident=obj(d.get('identity',{}),'identity')
    if set(ident)-{'project_id','label','locked_tokens'}:raise ValueError('campos de identidade desconhecidos')
    locked=obj(ident.get('locked_tokens',{}),'locked_tokens')
    if len(locked)>20:raise ValueError('max 20 tokens bloqueados')
    identity={k:txt(v,k) for k,v in ident.items() if k!='locked_tokens'}
    identity['locked_tokens']={txt(k,'token'):color(v) for k,v in locked.items()}
    if 'perception' in d and 'rgba' in d:raise ValueError('forneca perception ou rgba, nao ambos')
    desc=None;method=None
    if 'perception' in d:
        desc=perception(d['perception'],sha,w,h);method='descriptor_fornecido_validado'
    elif 'rgba' in d:
        sw=integer(d.get('rgba_width'),1,65536,'rgba_width');sh=integer(d.get('rgba_height'),1,65536,'rgba_height')
        desc=mine_rgba(d['rgba'],sw,sh,sha,w,h);method='quantizacao_local_equivalente_mineRGBA'
    p=palettes(d['palette']) if 'palette' in d else (desc['palette'] if desc else [])
    rs=regions(d['regions']) if 'regions' in d else (desc['regions'] if desc else [])
    # Do not silently substitute metadata of a supplied descriptor.
    if desc and 'palette' in d and p!=desc['palette']:raise ValueError('paleta diverge do descritor de percepcao')
    if desc and 'regions' in d and rs!=desc['regions']:raise ValueError('regioes divergem do descritor de percepcao')
    rec={}
    for t in ts:
        if t=='CROMAVEU':
            rec[t]=({'status':'schema_compativel','method':method,'payload':desc} if desc else {'status':'faltam_dados','required':'perception ou amostra RGBA com dimensoes; paleta isolada nao atesta percepcao'})
        elif t=='FOTON':
            rec[t]=({'status':'schema_compativel','payload':foton(d['foton'])} if 'foton' in d else {'status':'faltam_dados','required':'lut ou curve ou channel_curves explicita'})
        elif t=='CIS':
            rec[t]=({'status':'receita_compativel_materializar_assets_se_houver','payload':cis(d.get('cis',{}),p)} if p or 'cis' in d else {'status':'faltam_dados','required':'paleta ou cis.mode=color'})
        else:
            rec[t]={'status':'intermediario_nao_nativo','payload':{'schema':'motriz.visual-interchange/v1','target':t,'sourceSha256':sha,'width':w,'height':h,'identity':identity,'palette':p,'regions':rs},
                    'required':'adaptador no receptor; sem suporte nativo comprovado'}
    items={k:{'status':v['status'],'payload_sha256':digest(v['payload']) if 'payload' in v else None} for k,v in rec.items()}
    manifest={'schema':'motriz.interoperabilidade-visual/v1','sourceSha256':sha,'source_identity_claim':'hash fornecido pelo chamador, nao recalculado sem arquivo','width':w,'height':h,'identity':identity,'palette':p,'regions':rs,'targets':items,'writes':False,'dispatches':False}
    return {'resultado':{'manifest':manifest,'manifest_sha256':digest(manifest),'recipes':rec,
        'limits':['Somente receitas/dados; nenhuma imagem original foi alterada.','Compatibilidade estrutural nao prova importacao na interface instalada.','PLAYER/RIP requerem adaptadores; nenhum contrato nativo inventado.','O PNG e apenas uma faixa de cores, nao copia de obra.']},
        'etapas':['validar_identidade','validar_cores_e_regioes','montar_receitas','hash_manifesto']}
def executar(entrada,parametros=None):
    try:return run(entrada)
    except (ValueError,TypeError,KeyError,OverflowError) as e:return {'erro':str(e)}

