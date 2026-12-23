"""N0 — declarative, bounded C/C++ signature recognizer, NOT a full grammar/AST.
No preprocessor, compiler, imports of source, include reads or execution. Review only.
Unsupported/ambiguous constructs are skipped. A finding is never a runnable motor.
"""
from __future__ import annotations
import bisect, hashlib, os, re, stat
from dataclasses import dataclass

EXT_CPP=frozenset(('c','cc','cpp','cxx','h','hh','hpp','hxx','inl','ixx','cppm'))
MAX_BYTES=400_000
MAX_TOKENS=60_000
MAX_DEPTH=48
MAX_SYMBOLS=1000
MAX_INCLUDES=256
EXCLUDED=frozenset(('vendor','vendors','third_party','thirdparty','third-party','extern','external','externals',
                   'deps','dependencies','test','tests','testes','testing','samples','sample','examples','example',
                   'demo','demos','benchmark','benchmarks','generated','build','dist','node_modules','fixtures','fixture',
                   'private','credentials','secrets','cache','.git'))
RE_TEST=re.compile(r'(^|[_\-.])(test|tests|benchmark|bench|sample|demo|generated)([_\-.]|$)',re.I)
IDENT=re.compile(r'[A-Za-z_][A-Za-z_0-9]*\Z')
TOKEN=re.compile(r'[A-Za-z_][A-Za-z_0-9]*|(?:0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?)(?:[A-Za-z_0-9.]*)|::|->\*|->|&&|\.\.\.|==|!=|<=|>=|\+\+|--|[^\s]')
RAW=re.compile(r'(?:u8|u|U|L)?R"([^\s()\\]{0,16})\(')
RE_INCLUDE=re.compile(r'^\s*#\s*include\s*([<"])([^>"]+)[>"]\s*(?://.*)?$')
CONTROL={'if','else','for','while','switch','catch','return','sizeof','alignof','decltype','static_assert',
         'using','typedef','friend','namespace','class','struct','union','enum','concept','requires','operator','co_return'}
TYPE_WORDS={'void','bool','char','short','int','long','float','double','signed','unsigned','const','volatile',
            'auto','size_t','wchar_t','char8_t','char16_t','char32_t','struct','class','enum','typename','decltype'}
SUFFIX={'const','volatile','noexcept','override','final','&','&&','mutable'}
SPEC={'inline','static','extern','constexpr','consteval','constinit','virtual','explicit','friend','register','export'}
class LimiteAnalise(ValueError):pass
@dataclass(frozen=True)
class Tok:
    v:str
    a:int
    b:int
    linha:int
    cond:bool=False

def excluido(rel):
    s=rel.replace('\\','/').lower().split('/')
    return any(x in EXCLUDED or x.startswith(('test_','test-','benchmark_','benchmark-')) for x in s[:-1]) or bool(RE_TEST.search(s[-1]))

def _dep_valid(name):
    # Relative include names only; never open them.
    return len(name)<=240 and bool(re.fullmatch(r'[A-Za-z0-9_./+\-]+',name)) and not name.startswith('/') and '..' not in name.split('/')

def lex(src):
    lines=[m.start() for m in re.finditer('\n',src)]
    line=lambda i:bisect.bisect_left(lines,i)+1
    n=len(src);i=0;tokens=[];deps=[];warnings=[];depth=0;macros=0
    def emit(v,a,b):
        tokens.append(Tok(v,a,b,line(a),depth>0))
        if len(tokens)>MAX_TOKENS:raise LimiteAnalise('limite_tokens')
    while i<n:
        c=src[i]
        if c.isspace():i+=1;continue
        if src.startswith('//',i):
            j=src.find('\n',i);i=n if j<0 else j+1;continue
        if src.startswith('/*',i):
            j=src.find('*/',i+2)
            if j<0:raise LimiteAnalise('comentario_incompleto')
            i=j+2;continue
        if c=='#' and not src[src.rfind('\n',0,i)+1:i].strip():
            a=i;j=src.find('\n',i)
            if j<0:j=n
            while j<n and src[i:j].rstrip('\r').endswith('\\'):
                k=src.find('\n',j+1);j=n if k<0 else k
            d=src[i:j];m=re.match(r'#\s*([A-Za-z_][\w]*)',d);typ=m.group(1) if m else ''
            inc=RE_INCLUDE.fullmatch(d.strip())
            if typ=='include':
                if inc and _dep_valid(inc.group(2)) and len(deps)<MAX_INCLUDES:
                    deps.append({'nome':inc.group(2),'tipo':'sistema' if inc.group(1)=='<' else 'local_declarado',
                                 'linha':line(a),'condicional':depth>0,'resolvido':False})
                else:warnings.append('include_nao_resolvido')
            elif typ in ('if','ifdef','ifndef'):depth+=1
            elif typ=='endif':
                if depth==0:warnings.append('preprocessador_desbalanceado')
                else:depth-=1
            elif typ=='define':macros+=1
            i=j+1;continue
        rm=RAW.match(src,i)
        if rm:
            end=')'+rm.group(1)+'"';j=src.find(end,rm.end())
            if j<0:raise LimiteAnalise('literal_raw_incompleto')
            j+=len(end);emit('<literal>',i,j);i=j;continue
        if c in ('"',"'"):
            q=c;j=i+1
            while j<n:
                if src[j]=='\\':j+=2;continue
                if src[j]==q:break
                if src[j]=='\n':raise LimiteAnalise('literal_incompleto')
                j+=1
            if j>=n:raise LimiteAnalise('literal_incompleto')
            emit('<literal>',i,j+1);i=j+1;continue
        m=TOKEN.match(src,i)
        if not m:i+=1;continue
        emit(m.group(),i,m.end());i=m.end()
    if depth:warnings.append('preprocessador_desbalanceado')
    if macros:warnings.append('macros_nao_expandidas')
    return tokens,deps,sorted(set(warnings))

def pairs(t):
    opening={'(':')','[':']','{':'}'}; closing=set(opening.values());stack=[];out={}
    for i,x in enumerate(t):
        if x.v in opening:
            stack.append((x.v,i))
            if len(stack)>MAX_DEPTH:raise LimiteAnalise('profundidade_estrutural')
        elif x.v in closing:
            if not stack or opening[stack[-1][0]]!=x.v:raise LimiteAnalise('delimitadores_incompletos')
            _,j=stack.pop();out[j]=i
    if stack:raise LimiteAnalise('delimitadores_incompletos')
    return out

def _angle_split(v):
    parts=[];cur=[];d=0
    for x in v:
        if x=='<':d+=1
        elif x=='>':d-=1
        if d<0:return None
        if x==',' and d==0:parts.append(cur);cur=[]
        else:cur.append(x)
    if d:return None
    parts.append(cur);return parts

def _params(v):
    if not v or v==['void']:return []
    # Complex callbacks, arrays, nested default expressions and variadics are intentionally unsupported.
    if any(x in v for x in ('(',')','[',']','{','}','...',';')):return None
    pp=_angle_split(v)
    if pp is None:return None
    out=[]
    for a in pp:
        if not a or a.count('=')>1:return None
        opt='=' in a
        if opt:a=a[:a.index('=')]
        if not a or not any(IDENT.fullmatch(x) for x in a):return None
        # Reject expression-like declarations, e.g. constructor-style variable initialization.
        if any(x in a for x in ('<literal>','+','/','%','!','?','==','!=','<=','>=','-','->',':')):return None
        if any(x[0].isdigit() for x in a):return None
        name=None;typ=a[:]
        if len(a)>1 and IDENT.fullmatch(a[-1]) and a[-1] not in TYPE_WORDS and a[-2]!='::':
            prev=a[:-1]
            if any(x=='*' or x in ('&','&&','>') or (IDENT.fullmatch(x) and x not in ('const','volatile','struct','class','enum','typename')) for x in prev):
                name=a[-1];typ=prev
        if not typ or not any(IDENT.fullmatch(x) for x in typ):return None
        if name is None and len(typ)==1 and typ[0] not in TYPE_WORDS: return None # ambiguous initializer/user type
        out.append({'nome':name,'tipo_declarado':' '.join(typ),'opcional':opt})
    return out

def _template_strip(h):
    if not h or h[0].v!='template':return h,False
    if len(h)<3 or h[1].v!='<':return [],True
    d=0
    for i,x in enumerate(h[1:],1):
        if x.v=='<':d+=1
        elif x.v=='>':
            d-=1
            if d==0:return h[i+1:],True
    return [],True

def _parse_decl(h,ns,cl,vis,defined,endline):
    original=h
    h,templ=_template_strip(h)
    if not h:return None
    v=[x.v for x in h]
    if v[0] in CONTROL or 'operator' in v:return None
    if v.count('(')!=1 or v.count(')')!=1:return None
    lp=v.index('(');rp=v.index(')')
    if lp<1 or rp<lp+1:return None
    name=v[lp-1]
    if not IDENT.fullmatch(name) or name in CONTROL or name.startswith('_'):return None
    j=lp-1;qual=[name]
    while j>=2 and v[j-1]=='::' and IDENT.fullmatch(v[j-2]):
        qual.insert(0,v[j-2]);j-=2
    prefix=v[:j]
    if not prefix or any(x in prefix for x in ('=','<literal>','~',';',':','[',']','(',')','{','}','?','!')):return None
    if prefix[0] in CONTROL or name==cl or ('static' in prefix and not cl and len(qual)==1):return None # constructors, destructors, friends unsupported
    # Return type must contain at least a plausible type, not a macro-only call.
    typeparts=[x for x in prefix if x not in SPEC]
    if not typeparts or not any(IDENT.fullmatch(x) for x in typeparts):return None
    args=_params(v[lp+1:rp])
    if args is None:return None
    suf=v[rp+1:]
    if suf[-2:]==['=','0'] or suf[-2:]==['=','default'] or suf[-2:]==['=','delete']:suf=suf[:-2]
    if any(x not in SUFFIX for x in suf):return None
    if len(qual)==1 and cl:qual.insert(0,cl)
    q='::'.join([*ns,*qual])
    qualifiers=[x for x in suf if x not in ('override','final','noexcept')]
    sig=q+'('+','.join(a['tipo_declarado'] for a in args)+')'+' '.join(qualifiers)
    sha=hashlib.sha256(sig.encode()).hexdigest()
    conditional=any(x.cond for x in original)
    # Macro-looking types are not resolved, and a declaration is not a verified ABI.
    unresolved=templ or conditional or any(IDENT.fullmatch(x) and len(x)>2 and x.isupper() for x in prefix)
    return {'nome':name,'qualificado':q,'assinatura':sig,'assinatura_sha256':sha,'retorno_declarado':' '.join(typeparts),
            'parametros_declarados':args,'qualificadores':suf,'tipo_simbolo':'definicao' if defined else 'declaracao',
            'visibilidade':('desconhecida' if len(qual)>1 and cl is None else vis),'template':templ,'condicional':conditional,'resolucao': 'parcial' if unresolved else 'sintatica',
            'linha_inicio':original[0].linha,'linha_fim':endline,'estado':'revisao_estatica','executavel':False}

def _scope_kind(h):
    h,_=_template_strip(h);v=[t.v for t in h]
    if not v:return None,None
    if v[0]=='inline':v=v[1:]
    if v and v[0]=='namespace':
        ns=v[1:]
        if not ns:return 'namespace',[]
        if all(IDENT.fullmatch(x) or x=='::' for x in ns):return 'namespace',[x for x in ns if x!='::']
    if v and v[0] in ('class','struct','union'):
        after=v[1:]
        if '<' in after or '>' in after:return None,None # specialization not resolved
        if ':' in after:after=after[:after.index(':')]
        ids=[x for x in after if IDENT.fullmatch(x) and x!='final']
        if ids:return v[0],ids[-1]
    if v==['extern','<literal>']:return 'extern',None
    return None,None

def analisar_texto(src):
    t,deps,w=lex(src);match=pairs(t);syms=[];classes=[]
    def parse_scope(lo,hi,ns=(),cl=None,vis='publica',depth=0):
        if depth>MAX_DEPTH:raise LimiteAnalise('profundidade_escopo')
        i=lo;start=lo
        while i<hi:
            x=t[i].v
            if cl and i==start and x in ('public','private','protected') and i+1<hi and t[i+1].v==':':
                vis={'public':'publica','private':'privada','protected':'protegida'}[x];i+=2;start=i;continue
            if x in ('(','['):
                i=match[i]+1;continue
            if x=='{':
                end=match[i];h=t[start:i];kind,name=_scope_kind(h)
                if kind=='namespace':
                    parse_scope(i+1,end,tuple(ns)+tuple(name or ('<anonimo>',)),None,'interna' if not name or vis=='interna' else vis,depth+1)
                elif kind in ('class','struct','union') and vis=='publica':
                    classes.append({'nome':name,'qualificado':'::'.join((*ns,*([cl] if cl else []),name)),
                                    'metodos':[],'doc':'','tipo':kind,'visibilidade':vis})
                    parse_scope(i+1,end,tuple(ns)+tuple([cl] if cl else []),name,'privada' if kind=='class' else 'publica',depth+1)
                elif kind=='extern':
                    parse_scope(i+1,end,ns,cl,vis,depth+1)
                else:
                    z=_parse_decl(h,ns,cl,vis,True,t[end].linha)
                    if z and vis=='publica':syms.append(z)
                i=end+1;start=i
            elif x==';':
                h=t[start:i];z=_parse_decl(h,ns,cl,vis,False,t[i].linha)
                if z and vis=='publica':syms.append(z)
                i+=1;start=i
            else:i+=1
            if len(syms)+len(classes)>MAX_SYMBOLS:raise LimiteAnalise('limite_simbolos')
    parse_scope(0,len(t))
    for c in classes:
        c['metodos']=list(dict.fromkeys(s['nome'] for s in syms if s['qualificado'].rsplit('::',1)[0]==c['qualificado']))[:50]
    # Same signature across declarations/definitions remains a set of occurrences, not a motor.
    groups={}
    for z in syms:
        g=groups.setdefault(z['assinatura_sha256'],{'assinatura':z['assinatura'],'ocorrencias':[]})
        g['ocorrencias'].append({'linha_inicio':z['linha_inicio'],'linha_fim':z['linha_fim'],'tipo':z['tipo_simbolo']})
    return syms,classes,deps,w,groups

def analisar_arquivo(fp,raiz):
    """Read a regular UTF-8 file under explicit root; never follow include or file links."""
    fp=os.path.abspath(fp);root=os.path.realpath(raiz)
    if os.path.islink(fp) or os.path.commonpath([root,os.path.realpath(fp)])!=root:raise LimiteAnalise('arquivo_fora_ou_link')
    fd=os.open(fp,os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0))
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size>MAX_BYTES:raise LimiteAnalise('arquivo_nao_regular_ou_grande')
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise LimiteAnalise('limite_bytes')
    finally:os.close(fd)
    src=raw.decode('utf-8-sig',errors='strict')
    if '\x00' in src:raise LimiteAnalise('fonte_binaria')
    hs=hashlib.sha256(raw).hexdigest()
    try:syms,classes,deps,w,groups=analisar_texto(src);state='revisao_estatica'
    except LimiteAnalise as e:syms=[];classes=[];deps=[];w=[str(e)];groups={};state='incompleta'
    funcs=[{'nome':z['nome'],'args':[a['nome'] or f'arg{i+1}' for i,a in enumerate(z['parametros_declarados'])],
            'opcionais':[a['nome'] or f'arg{i+1}' for i,a in enumerate(z['parametros_declarados']) if a['opcional']],
            'doc':'','assinatura_sha256':z['assinatura_sha256']} for z in syms]
    return {'linhas':src.count('\n')+1,'imports':sorted({d['nome'] for d in deps}),'funcoes':funcs,'classes':classes,
            'doc':'','ui':False,'ui_desconhecida':True,'texto':'','analise_estatica':True,'apto_extracao':False,
            'estado_analise':state,'metodo_analise':'reconhecedor_lexico_declarativo_limitado_v1','hash_fonte_sha256':hs,
            'simbolos':syms,'dependencias_declaradas':deps,'grupos_assinatura':groups,'avisos_analise':w,
            'proveniencia':{'sha256':hs,'relativo':os.path.relpath(fp,raiz).replace('\\','/'),'bytes':len(raw)},
            'prova_executavel':False,'licenca':'nao_verificada'}
