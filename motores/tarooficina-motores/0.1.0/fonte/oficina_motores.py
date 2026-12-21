"""Oficina de conhecimento: objetos versionados por perfil, sem alterar leituras antigas."""
import hashlib, json, math, re, secrets, unicodedata, shutil, importlib.util, os, sys
from pathlib import Path
from collections import Counter
from xml.sax.saxutils import escape
from . import cartas as C

TIPOS={'baralho','tema','tiragem','simbolo'}
def texto(v,n=200):
    if not isinstance(v,str) or not v.strip() or len(v)>n: raise ValueError('Texto obrigatório ou longo demais')
    return v.strip()
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def normal(v):return ''.join(c for c in unicodedata.normalize('NFKD',v.casefold()) if not unicodedata.combining(c)).strip()
def validar(tipo,d):
    if tipo not in TIPOS or not isinstance(d,dict):raise ValueError('Tipo inválido')
    nome=texto(d.get('nome')); r={'nome':nome}
    if tipo=='baralho':
        cs=d.get('cartas');
        if not isinstance(cs,list) or not 1<=len(cs)<=250:raise ValueError('1 a 250 cartas')
        ids=set();r['cartas']=[]
        for c in cs:
            i=texto(c.get('id'),80)
            if i in ids:raise ValueError('ID repetido')
            ids.add(i); cor=c.get('cor','#392950')
            if not isinstance(cor,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',cor):raise ValueError('Cor inválida')
            ref=c.get('referencia','')
            if ref and ref not in C.POR_ID:raise ValueError('Referência desconhecida')
            r['cartas'].append({'id':i,'nome':texto(c.get('nome')),'significado':texto(c.get('significado'),4000),'simbolo':texto(c.get('simbolo','✧'),20),'cor':cor,'referencia':ref})
    elif tipo=='tiragem':
        ps=d.get('posicoes'); links=d.get('ligacoes',[])
        if not isinstance(ps,list) or not 1<=len(ps)<=78 or not isinstance(links,list) or len(links)>300:raise ValueError('Tiragem inválida')
        r['posicoes']=[]
        for p in ps:
            x,y=float(p['x']),float(p['y']);peso=float(p.get('peso',1))
            if not (0<=x<=1 and 0<=y<=1 and 0<=peso<=5):raise ValueError('Posição inválida')
            r['posicoes'].append({'nome':texto(p['nome']),'x':x,'y':y,'peso':peso})
        r['ligacoes']=[]
        for a,b in links:
            if type(a)!=int or type(b)!=int or a==b or not 0<=a<len(ps) or not 0<=b<len(ps):raise ValueError('Ligação inválida')
            if [a,b] not in r['ligacoes']:r['ligacoes'].append([a,b])
    elif tipo=='simbolo':
        r.update(nota=texto(d.get('nota'),4000),fonte=texto(d.get('fonte','pessoal'),200),carta=texto(d.get('carta'),80),baralho=texto(d.get('baralho'),200))
    else:
        for k in ('fundo','destaque','texto'):
            v=d.get(k,'#38264d');
            if not isinstance(v,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',v):raise ValueError('Cor inválida')
            r[k]=v
        for k in ('vento','nevoa','particulas','ondas'):
            v=float(d.get(k,.5));
            if not 0<=v<=1:raise ValueError('Intensidade inválida')
            r[k]=v
    return r

class Oficina:
    def __init__(self,T,pf):self.T=T;self.pf=pf;self.arq='oficina_motores_v1.json'
    def ler(self):return self.T._ler_arq(self.arq,{'schema':1,'perfis':{}})
    def lista(self):return self.ler()['perfis'].get(self.pf,{})
    def salvar(self,tipo,d,id=None,rev=0):
        if self.pf=='visitante':raise PermissionError('Visitante não grava')
        data=validar(tipo,d);g=self.ler();p=g['perfis'].setdefault(self.pf,{})
        id=id or secrets.token_hex(16)
        if not re.fullmatch('[a-f0-9]{32}',id):raise ValueError('ID inválido')
        antigo=p.get(id); atual=antigo['rev'] if antigo else 0
        if atual!=rev or (antigo and antigo['tipo']!=tipo):raise ValueError('Conflito de revisão: recarregue antes de editar')
        h=list(antigo.get('historico',[])) if antigo else []
        if antigo:h.append({'rev':atual,'dados':antigo['dados']})
        obj={'id':id,'tipo':tipo,'rev':atual+1,'dados':data,'historico':h[-20:]};p[id]=obj
        self.T._gravar_arq(self.arq,g);return obj
    def restaurar(self,id,rev,anterior):
        o=self.lista().get(id)
        if not o:raise ValueError('Objeto inexistente')
        d=next((x['dados'] for x in o['historico'] if x['rev']==anterior),None)
        if d is None:raise ValueError('Revisão inexistente')
        return self.salvar(o['tipo'],d,id,rev)
    def pacote(self):
        objetos=[{k:v for k,v in o.items() if k!='historico'} for o in self.lista().values()];body={'schema':1,'objetos':objetos}
        return dict(body,sha256=hashlib.sha256(canon(body).encode()).hexdigest())
    def importar(self,pacote):
        if self.pf=='visitante':raise PermissionError('Visitante não grava')
        body={k:pacote[k] for k in ('schema','objetos')}
        if body['schema']!=1 or not isinstance(body['objetos'],list) or len(body['objetos'])>250 or len(canon(body))>2_000_000:raise ValueError('Pacote inválido')
        if hashlib.sha256(canon(body).encode()).hexdigest()!=pacote.get('sha256'):raise ValueError('Integridade inválida')
        limpos=[];ids=set()
        for o in body['objetos']:
            id=o['id'];rev=o['rev'];tipo=o['tipo']
            if not isinstance(id,str) or not re.fullmatch('[a-f0-9]{32}',id) or id in ids or type(rev)!=int or rev<1:raise ValueError('Objeto inválido')
            ids.add(id);limpos.append({'id':id,'rev':rev,'tipo':tipo,'dados':validar(tipo,o['dados']),'historico':[]})
        g=self.ler();p=g['perfis'].setdefault(self.pf,{});novos=[];conflitos=[]
        for o in limpos:
            a=p.get(o['id'])
            if not a:p[o['id']]=o;novos.append(o['id'])
            elif a['tipo']!=o['tipo'] or a['dados']!=o['dados']:conflitos.append(o['id'])
        self.T._gravar_arq(self.arq,g);return {'importados':novos,'conflitos':conflitos,'aviso':'Objetos existentes nunca são sobrescritos automaticamente.'}
    def simbolos(self,nome):
        alvo=normal(texto(nome));return [o['dados'] for o in self.lista().values() if o['tipo']=='simbolo' and normal(o['dados']['nome'])==alvo]

def svg(c):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 400"><rect width="240" height="400" rx="16" fill="'+c['cor']+'"/><rect x="12" y="12" width="216" height="376" rx="12" fill="none" stroke="#d9bd80"/><text x="120" y="205" text-anchor="middle" fill="#fff" font-size="60">'+escape(c['simbolo'])+'</text><text x="120" y="350" text-anchor="middle" fill="#fff" font-size="14">'+escape(c['nome'][:25])+'</text></svg>'

def dependencias():
    from . import astral_ponte
    return {'python':sys.version.split()[0],'web':sys.platform=='emscripten','modulos':{m:importlib.util.find_spec(m) is not None for m in ('qrcode','docx','faster_whisper','PIL','gep')},'tesseract':bool(os.environ.get('TARO_TESSERACT') and Path(os.environ['TARO_TESSERACT']).is_file() or shutil.which('tesseract')),'astral_integrado':astral_ponte.astral_ligado(),'aviso':'Presença de biblioteca não garante modelos de voz, OCR ou integração disponíveis.'}

def professor(placar):
    ranking=sorted(placar['por_tipo'],key=lambda x:((x['acertos']+1)/(x['n']+2),x['n']))
    return {'prioridades':ranking[:5],'revisar':placar['para_revisar'],'total':placar['total'],'criterio':'Taxa suavizada (acertos+1)/(n+2); exercícios com pouca evidência devem ser explorados.'}

def sorteio(obj,n,semente):
    import random
    if not obj or obj['tipo']!='baralho':raise ValueError('Baralho autoral inexistente')
    cs=obj['dados']['cartas']
    if type(n)!=int or not 1<=n<=len(cs):raise ValueError('Quantidade inválida')
    if semente is None:semente=secrets.token_hex(16)
    if not isinstance(semente,(str,int)) or len(str(semente))>200:raise ValueError('Semente inválida')
    return {'baralho':obj['dados']['nome'],'rev':obj['rev'],'semente':semente,'cartas':random.Random(semente).sample(cs,n),'aviso':'Tiragem autoral independente; significado fornecido pelo autor.'}

def cruzar_simbolos(a,b):
    """Compara anotações fornecidas pelo usuário, não reconhecimento automático de figuras."""
    aa={normal(x['nome']):x for x in a};bb={normal(x['nome']):x for x in b}
    return {'comuns':[{'nome':aa[k]['nome'],'a':aa[k],'b':bb[k]} for k in sorted(aa.keys()&bb.keys())],'so_a':[aa[k]['nome'] for k in sorted(aa.keys()-bb.keys())],'so_b':[bb[k]['nome'] for k in sorted(bb.keys()-aa.keys())]}
