from pathlib import Path
import sys,json,ast,re,hashlib
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'deps-numpy-audit'))
import numpy as np
ns={'np':np,'urlsplit':urlsplit,'urlunsplit':urlunsplit,'parse_qsl':parse_qsl,'urlencode':urlencode}
for file,name in [('ocr-source.py','associate'),('pesquisador-source.py','canonical_url')]:
    tree=ast.parse((ROOT/file).read_text(encoding='utf-8-sig'))
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'selected_pure','exec'),ns)
def extract(words,mask,source):
    src=ns['canonical_url'](source)
    rows=ns['associate'](words,mask)
    facts=[]
    for row in rows:
        mat=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?) (mm|cm)',row['text'])
        if row['layer']=='foreground' and mat:
            value=float(mat[1])*(10 if mat[2]=='cm' else 1)
            facts.append({'value_mm':value,'source_label_unverified':src,'box':row['box'],'ocr_supplied':True})
    return facts
def main():
    mask=np.zeros((24,24),np.uint8);mask[:12,:]=255
    words=[{'text':'10 cm','box':[1,1,10,5]},{'text':'25 mm','box':[1,15,10,20]},{'text':'garbage','box':[10,1,20,5]}]
    out=extract(words,mask,'https://example.invalid/demo?utm_source=test#abc')
    try:extract([{'text':'1 mm','box':[0,0,100,100]}],mask,'https://example.invalid/demo')
    except ValueError:bad=True
    else:bad=False
    checks={'known_unit':len(out)==1 and out[0]['value_mm']==100,'background_ignored':len(out)==1,'invalid_text_ignored':len(out)==1,'normalized_reference':out[0]['source_label_unverified']=='https://example.invalid/demo','invalid_box':bad,'explicit_ocr_supplied':out[0]['ocr_supplied'] is True}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'facts':out,'source_sha':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('ocr-source.py','pesquisador-source.py')},'scope':'own OCROTA associate and Pesquisador canonical URL pure AST, supplied artificial OCR boxes only; no OCR executable, external lookup, file/image acquisition or verified datasource; datasheet gate partial'}
    (ROOT/'receipt-l2-24.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
