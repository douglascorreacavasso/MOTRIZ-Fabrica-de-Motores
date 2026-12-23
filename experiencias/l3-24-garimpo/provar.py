from pathlib import Path
import sys,json,re,unicodedata,ast,hashlib
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PESQ=BASE/'L2-24-leitor-datasheet'/'pesquisador-source.py'
ns={'re':re,'unicodedata':unicodedata,'urlsplit':urlsplit,'urlunsplit':urlunsplit,'parse_qsl':parse_qsl,'urlencode':urlencode}
for file,names in [(ROOT/'baixador-source.py',{'nome_seguro','_RESERVADOS'}),(PESQ,{'canonical_url'})]:
    for n in ast.parse(file.read_text(encoding='utf-8-sig')).body:
        if isinstance(n,ast.FunctionDef) and n.name in names:exec(compile(ast.Module(body=[n],type_ignores=[]),'pure_meta','exec'),ns)
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_RESERVADOS' for t in n.targets) and '_RESERVADOS' in names:exec(compile(ast.Module(body=[n],type_ignores=[]),'pure_names','exec'),ns)
def main():
    titles=['CON','../demo:title','A'*140];names=[ns['nome_seguro'](t) for t in titles]
    urls=['https://example.invalid/video','https://example.invalid/video?utm_source=test#f'];canon=[ns['canonical_url'](u) for u in urls]
    checks={'reserved_name_safe':names[0]=='_CON','path_separators_removed':all(c not in names[1] for c in '/\\:'),'length_bound':len(names[2])<=120,'duplicate_url':len(set(canon))==1}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'names':names[:2],'declared_references':len(urls),'unique_labels':len(set(canon)),'source_hashes':{'baixador':hashlib.sha256((ROOT/'baixador-source.py').read_bytes()).hexdigest(),'pesquisador':hashlib.sha256(PESQ.read_bytes()).hexdigest()},'scope':'BAIXAR VIDEOS filename sanitizer AST and Pesquisador canonical URL pure synthetic labels only; no download, streaming, scraping, DRM, browsers, files from user, or rights verification; integration blocked/partial'}
    (ROOT/'receipt-l3-24.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
