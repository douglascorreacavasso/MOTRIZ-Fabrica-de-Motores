"""Isolated CorelDRAW 26 OEM bridge; planning is offline, COM is explicit."""
import hashlib, json, math, os, re, struct, subprocess, sys, xml.etree.ElementTree as ET
from pathlib import Path
KIND = "vector"
NS = "{http://www.w3.org/2000/svg}"
ALLOWED = {"svg","g","rect","circle","ellipse","path","polygon","polyline","line","defs","linearGradient","radialGradient","stop","clipPath"}
ATTRS = {"width","height","viewBox","x","y","x1","y1","x2","y2","cx","cy","r","rx","ry","fx","fy","d","points","id","fill","stroke","stroke-width","stroke-linecap","stroke-linejoin","fill-rule","clip-rule","clip-path","opacity","fill-opacity","stroke-opacity","transform","gradientTransform","gradientUnits","spreadMethod","offset","stop-color","stop-opacity","preserveAspectRatio"}
NUM = re.compile(r"[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?")
SAFE = re.compile(r"[a-zA-Z0-9#., %()+\-]*\Z")
RID = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,80}\Z")
def sha(b): return hashlib.sha256(b).hexdigest()
def size(v):
    if type(v) is not int or not 64 <= v <= 4096: raise ValueError("dimensao 64..4096 inteira")
    return v
def parse(svg):
    if not isinstance(svg,str) or len(svg.encode("utf8"))>250000 or "<!" in svg or "<?" in svg: raise ValueError("SVG limitado sem DTD, entidades ou instrucoes")
    root=ET.fromstring(svg)
    if root.tag!=NS+"svg": raise ValueError("SVG com namespace padrao obrigatorio")
    el=list(root.iter())
    if len(el)>1200: raise ValueError("SVG excede 1200 elementos")
    ids=set(); refs=[]
    for node in el:
        if not node.tag.startswith(NS) or node.tag[len(NS):] not in ALLOWED: raise ValueError("elemento SVG nao permitido")
        if (node.text or "").strip() or (node.tail or "").strip(): raise ValueError("texto SVG nao permitido")
        if len(node.attrib)>30: raise ValueError("atributos excedentes")
        for k,v in node.attrib.items():
            if k not in ATTRS or len(v)>20000: raise ValueError("atributo SVG nao permitido")
            if k=="id":
                if not RID.fullmatch(v) or v in ids: raise ValueError("id invalido/duplicado")
                ids.add(v); continue
            if v.startswith("url("):
                m=re.fullmatch(r"url\(#([A-Za-z_][A-Za-z0-9_.-]{0,80})\)",v)
                if k not in ("fill","stroke","clip-path") or not m: raise ValueError("referencia externa proibida")
                refs.append(m[1]); continue
            if not SAFE.fullmatch(v): raise ValueError("valor SVG nao permitido")
            if "url" in v.lower(): raise ValueError("referencia externa proibida")
            if k in {"d","points","x","y","width","height","cx","cy","r","rx","ry","x1","y1","x2","y2","fx","fy","stroke-width","viewBox","transform","gradientTransform"}:
                for token in NUM.findall(v):
                    n=float(token)
                    if not math.isfinite(n) or abs(n)>100000: raise ValueError("coordenada excedente")
    if any(i not in ids for i in refs): raise ValueError("referencia local ausente")
    w=size(int(root.attrib["width"])); h=size(int(root.attrib["height"]))
    if root.attrib.get("viewBox","").replace(","," ").split()!=["0","0",str(w),str(h)]: raise ValueError("viewBox deve coincidir com dimensoes")
    # Full-canvas visible opaque background is required so bounding box matches the page.
    ch=list(root)
    first=next((n for n in ch if n.tag!=NS+"defs"),None)
    if first is None or first.tag!=NS+"rect" or any(first.attrib.get(k,d)!=v for k,d,v in [("x","0","0"),("y","0","0"),("width","","%s"%w),("height","","%s"%h)]) or not re.fullmatch("#[0-9A-Fa-f]{6}",first.attrib.get("fill","")) or any(k in first.attrib for k in ("transform","opacity","fill-opacity","stroke","clip-path","rx","ry")):
        raise ValueError("primeiro elemento deve ser fundo retangular opaco integral")
    return w,h,len(el)-1
def plan(d):
    if not isinstance(d,dict): raise ValueError("dados devem ser objeto")
    allowed={"svg","modo","nome_saida","largura_saida","altura_saida","dpi"}
    if any(k not in allowed for k in d): raise ValueError("campo desconhecido")
    svg=d["svg"];w,h,count=parse(svg)
    name=d.get("nome_saida","composicao")
    if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,39}",name): raise ValueError("nome_saida seguro obrigatorio")
    mode=d.get("modo","planejar")
    if mode not in ("planejar","executar"): raise ValueError("modo invalido")
    out={"schema":"motriz-corel-"+KIND+"-v1","backend":"CorelDRAW.Application.26","entrada_sha256":sha(svg.encode()),"dimensoes_origem":[w,h],"elementos_svg":count,"nome_saida":name}
    if KIND=="raster":
        ow=size(d.get("largura_saida",w));oh=size(d.get("altura_saida",h));dpi=d.get("dpi",300)
        if type(dpi) is not int or not 72<=dpi<=600 or ow*oh>16777216: raise ValueError("dpi 72..600, ate 16MP")
        if abs(ow*h-oh*w)>max(w,h): raise ValueError("proporcao deve ser preservada")
        out.update(dimensoes_saida=[ow,oh],dpi=dpi,formatos=["PNG"])
    else:
        if any(k in d for k in ("largura_saida","altura_saida","dpi")): raise ValueError("resolucao raster pertence ao outro motor")
        out.update(formatos=["CDR","SVG"])
    return out, svg, mode
def active():
    proc=subprocess.run([str(Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"tasklist.exe"),"/FI","IMAGENAME eq CorelDRW.exe","/FO","CSV","/NH"],capture_output=True,text=True,timeout=8)
    if proc.returncode!=0: raise RuntimeError("nao foi possivel verificar Corel aberto")
    return "coreldrw.exe" in proc.stdout.lower()
def fileinfo(p):
    b=p.read_bytes()
    if not b: raise RuntimeError("arquivo vazio")
    return {"arquivo":p.name,"bytes":len(b),"sha256":sha(b)}
def pnginfo(p):
    with p.open("rb") as f: b=f.read(33)
    if len(b)!=33 or b[:8]!=b"\x89PNG\r\n\x1a\n" or b[12:16]!=b"IHDR": raise RuntimeError("PNG invalido")
    return list(struct.unpack(">II",b[16:24]))
def worker(d):
    import ctypes
    from ctypes import wintypes
    # Same mutex for both motors prevents simultaneous automation probes.
    k=ctypes.WinDLL("kernel32",use_last_error=True);k.CreateMutexW.restype=wintypes.HANDLE
    k.CreateMutexW.argtypes=[wintypes.LPVOID,wintypes.BOOL,wintypes.LPCWSTR]
    k.ReleaseMutex.argtypes=[wintypes.HANDLE];k.CloseHandle.argtypes=[wintypes.HANDLE]
    handle=k.CreateMutexW(None,True,"Local\\MotrizCorel26Bridge")
    if not handle: raise RuntimeError("mutex COM indisponivel")
    if ctypes.get_last_error()==183:
        k.CloseHandle(handle);raise RuntimeError("automacao Corel em uso")
    corel=None;doc=None
    try:
        if active(): raise RuntimeError("CorelDRAW ja aberto; nenhuma sessao existente sera acessada")
        req={"svg":d["svg"],"nome_saida":d["plan"]["nome_saida"]}
        if KIND=="raster": req.update(largura_saida=d["plan"]["dimensoes_saida"][0],altura_saida=d["plan"]["dimensoes_saida"][1],dpi=d["plan"]["dpi"])
        expected,_,_=plan(req)
        if expected!=d["plan"]: raise RuntimeError("plano do worker divergente")
        safe=Path(__file__).resolve().parent/"saidas"/expected["nome_saida"]
        if Path(d["dir"])!=safe or safe.resolve()!=safe or not safe.is_dir() or any(safe.iterdir()): raise RuntimeError("destino do worker invalido ou ocupado")
        import win32com.client
        corel=win32com.client.Dispatch("CorelDRAW.Application.26")
        if corel.Documents.Count!=0:
            corel=None
            raise RuntimeError("Corel ja contem documentos; nenhuma alteracao realizada")
        # Never use OpenDocument or modify an existing document.
        version=str(corel.Version)
        doc=corel.CreateDocument()
        doc.Unit=3 # cdrMillimeter (VGCoreAuto 26)
        p=Path(d["dir"]);w,h=d["plan"]["dimensoes_origem"]
        if KIND=="raster":
            ow,oh=d["plan"]["dimensoes_saida"];dpi=d["plan"]["dpi"]
            mw,mh=ow/dpi*25.4,oh/dpi*25.4
        else: mw,mh=w/96*25.4,h/96*25.4
        page=doc.ActivePage;page.SetSize(mw,mh)
        source=p/"entrada.svg";source.write_text(d["svg"],encoding="utf8")
        layer=doc.ActiveLayer;layer.Import(str(source),1345,corel.CreateStructImportOptions()) # cdrSVG
        sr=page.Shapes.All()
        if sr.Count<1: raise RuntimeError("nenhuma forma importada")
        sr.SetSize(mw,mh);sr.CenterX=mw/2;sr.CenterY=mh/2
        def leaves(shapes):
            result=[]
            for i in range(1,shapes.Count+1):
                s=shapes.Item(i);typ=int(s.Type)
                if typ==7: result.extend(leaves(s.Shapes))
                else: result.append(typ)
            return result
        types=leaves(page.Shapes)
        if len(types)<2 or 5 in types: raise RuntimeError("importacao nao comprovou formas editaveis sem bitmap")
        doc_name=d["plan"]["nome_saida"]
        files=[]
        if KIND=="vector":
            cdr=p/(doc_name+".cdr");svg=p/(doc_name+".svg")
            doc.SaveAs(str(cdr),corel.CreateStructSaveAsOptions())
            f=doc.ExportEx(str(svg),1345,1,corel.CreateStructExportOptions(),corel.CreateStructPaletteOptions());f.Finish()
            files=[fileinfo(cdr),fileinfo(svg)]
        else:
            png=p/(doc_name+".png")
            f=doc.ExportBitmap(str(png),802,1,4,ow,oh,dpi,dpi,1,False,False,True,False,0,corel.CreateStructPaletteOptions(),corel.CreateRect(0,0,mw,mh))
            f.Finish()
            if pnginfo(png)!=[ow,oh]: raise RuntimeError("dimensoes PNG divergentes")
            files=[dict(fileinfo(png),dimensoes=[ow,oh])]
        # Close own new document only. Dirty raster doc is a fresh synthetic input.
        doc.Dirty=False
        doc.Close();doc=None
        if corel.Documents.Count==0: corel.Quit()
        corel=None
        return {"versao":version,"tipos_formas":types,"arquivos":files,"diretorio":str(p)}
    finally:
        if doc is not None:
            try: doc.Dirty=False;doc.Close()
            except Exception: pass
        if corel is not None:
            try:
                if corel.Documents.Count==0: corel.Quit()
            except Exception: pass
        k.ReleaseMutex(handle);k.CloseHandle(handle)
def worker_python():
    if not getattr(sys,"frozen",False):
        return sys.executable,"python-fonte"
    # Configuration belongs to trusted local launcher, never to SVG/request/parameters.
    raw=os.environ.get("MOTRIZ_COREL_PYTHON","")
    expected=os.environ.get("MOTRIZ_COREL_PYTHON_SHA256","").lower()
    if not raw or not re.fullmatch(r"[0-9a-f]{64}",expected):
        raise RuntimeError("executor empacotado requer MOTRIZ_COREL_PYTHON e SHA256 na configuracao local confiavel")
    p=Path(raw)
    if not p.is_absolute() or not re.fullmatch(r"[A-Za-z]:",p.drive) or p.name.lower()!="python.exe":
        raise RuntimeError("Python local requer caminho absoluto python.exe")
    p=p.resolve(strict=True)
    import ctypes
    if not re.fullmatch(r"[A-Za-z]:",p.drive) or ctypes.windll.kernel32.GetDriveTypeW(str(p.anchor))!=3:
        raise RuntimeError("Python configurado deve estar em disco fixo local")
    if p.name.lower()!="python.exe" or not p.is_file() or not 0<p.stat().st_size<=134217728:
        raise RuntimeError("executavel Python local invalido")
    digest=hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(1048576),b""): digest.update(block)
    if digest.hexdigest()!=expected:
        raise RuntimeError("SHA256 do Python local nao corresponde a configuracao")
    return str(p),"python-local-configurado-verificado"

def executar(entrada,parametros):
    try:
        if not isinstance(entrada,dict): raise ValueError("entrada deve ser objeto")
        d=entrada.get("dados");out,svg,mode=plan(d)
        if mode=="planejar":
            return {"resultado":dict(out,status="PLANEJADO_SEM_COM"),"etapas":["Validar SVG e referencias internas","Validar dimensoes e destino","Preparar plano sem acessar CorelDRAW"]}
        if os.name!="nt": return {"erro":"COM requer Windows"}
        python_worker,launch_mode=worker_python()
        if active(): return {"erro":"CorelDRAW ja aberto; execucao adiada sem acessar sessao existente"}
        root=Path(__file__).resolve().parent
        output=root/"saidas"/out["nome_saida"]
        if output.resolve()!=output: return {"erro":"destino indireto ou redirecionado nao permitido"}
        if output.exists(): return {"erro":"destino ja existe; escolha nome_saida diferente"}
        output.mkdir(parents=True,exist_ok=False)
        data=json.dumps({"plan":out,"svg":svg,"dir":str(output)},ensure_ascii=False)
        try:
            r=subprocess.run([python_worker,"-E","-B",str(Path(__file__).resolve()),"--worker"],input=data.encode(),capture_output=True,timeout=45)
            if r.returncode!=0: return {"erro":"Falha COM; saida parcial isolada","detalhes":r.stderr.decode(errors="replace")[-800:]}
            proof=json.loads(r.stdout.decode())
        except subprocess.TimeoutExpired:
            return {"erro":"Tempo COM excedido; cliente encerrado; CorelDRAW nao foi forcado a encerrar","diretorio":str(output)}
        if "erro" in proof:return proof
        proof["launcher"]=launch_mode
        return {"resultado":dict(out,status="EXECUTADO_COM",prova=proof),"etapas":["Validar entrada","Criar documento novo","Importar vetores","Exportar e conferir arquivos","Fechar somente documento proprio"]}
    except (ValueError,KeyError,TypeError,ET.ParseError,OSError,RuntimeError,OverflowError) as e: return {"erro":str(e)}
if __name__=="__main__" and sys.argv[1:]==["--worker"]:
    try: result=worker(json.loads(sys.stdin.buffer.read()))
    except Exception as e: 
        import traceback
        result={"erro":"COM nao concluido: "+str(e),"etapa":traceback.format_exc(limit=3)}
    sys.stdout.buffer.write(json.dumps(result).encode())

