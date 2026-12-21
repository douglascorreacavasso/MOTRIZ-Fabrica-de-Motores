"""Gera revisoes candidatas sem modificar os documentos oficiais."""
import argparse
from copy import copy, deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from urllib.parse import quote
from zipfile import ZipFile
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
FOLDER = Path("atualizacoes/2026-12-15/revisao-integral")
BASE = "https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/"
PRIVATE = {4, 5, 6, 8}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DOCXML = "word/document.xml"
MARK = "REVISÃO DOCUMENTAL — 15/12/2026"
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
ROW = re.compile(r"^\|\s*(\d+)\s*\|")

def digest(data):
    return sha256(data).hexdigest()

def clean(text):
    text = LINK.sub(lambda m: m[1], text)
    text = text.replace("**", "").replace(chr(96), "")
    return re.sub(r"\\([\\*_\[\]<>|])", r"\1", text)

def para(doc, text, level=0, page=False):
    p = doc.add_paragraph()
    fmt = p.paragraph_format
    fmt.space_before = Pt(10 if level else 0)
    fmt.space_after = Pt(5)
    fmt.line_spacing = 1.12
    if level:
        fmt.keep_with_next = True
        fmt.keep_together = True
    if page:
        fmt.page_break_before = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(19 if level == 1 else 13 if level else 10.5)
    r.font.bold = bool(level)
    r.font.color.rgb = RGBColor.from_string("173B55" if level else "20252B")
    return p

def markdown(doc, text):
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(chr(96)*3):
            continue
        if re.fullmatch(r"\|[\s:|\-]+\|", line):
            continue
        if line.startswith("#"):
            para(doc, clean(line.lstrip("# ").strip()), 2)
        elif line.startswith("|"):
            para(doc, "  •  ".join(clean(c.strip()) for c in line.strip("|").split("|")))
        else:
            para(doc, clean(line))

def make_section(title, source, source_url, current=None, existing=False):
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.top_margin = s.bottom_margin = Cm(2.2)
    s.left_margin = s.right_margin = Cm(2.4)
    d.core_properties.title = title
    d.core_properties.subject = "Revisão documental; candidato não homologado"
    d.core_properties.author = "Douglas Corrêa Cavasso"
    para(d, MARK, 1, page=existing)
    para(d, title, 2)
    para(d, "Candidato para revisão visual. Histórico e documentação declarada não equivalem a teste funcional independente.")
    para(d, "Fonte verificável, incluindo os links de cada commit:")
    para(d, source_url)
    if current:
        current_text, current_url = current
        para(d, "Ficha técnica corrente", 1)
        para(d, current_url)
        markdown(d, current_text)
    para(d, "Histórico de desenvolvimento", 1)
    markdown(d, source)
    return d

def parse(data):
    return etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False, no_network=True))

def body_of(root):
    body = root.find(W+"body")
    if body is None:
        raise ValueError("Documento sem corpo")
    return body

def original_children(body):
    return [etree.tostring(x, method="c14n") for x in body]

def append_existing(original, section):
    with ZipFile(io.BytesIO(original)) as src:
        if src.testzip():
            raise ValueError("ZIP original corrompido")
        names = src.namelist()
        if len(names) != len(set(names)) or any(n.startswith("_xmlsignatures/") for n in names):
            raise ValueError("Pacote duplicado ou assinado; exige revisão manual")
        if "word/settings.xml" in names:
            settings = parse(src.read("word/settings.xml"))
            if settings.find(".//"+W+"documentProtection") is not None:
                raise ValueError("Documento protegido; exige revisão manual")
        root = parse(src.read(DOCXML))
        body = body_of(root)
        if MARK in "".join(body.itertext()):
            raise ValueError("Revisão já presente; não duplicar")
        before = original_children(body)
        pos = len(body)
        if pos and body[-1].tag == W+"sectPr":
            pos -= 1
        additions = [deepcopy(x) for x in section.element.body if x.tag != W+"sectPr"]
        for i, x in enumerate(additions):
            body.insert(pos+i, x)
        data = etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)
        after = original_children(body_of(parse(data)))
        if before != after[:pos]+after[pos+len(additions):]:
            raise ValueError("Conteúdo XML original alterado")
        output = io.BytesIO()
        with ZipFile(output, "w") as dest:
            for item in src.infolist():
                dest.writestr(copy(item), data if item.filename == DOCXML else src.read(item.filename))
        result = output.getvalue()
        with ZipFile(io.BytesIO(result)) as check:
            if check.testzip() or check.namelist() != names:
                raise ValueError("Pacote resultante inválido")
            if any(src.read(n) != check.read(n) for n in names if n != DOCXML):
                raise ValueError("Parte original não documental alterada")
        return result

def unique(paths, label):
    paths = list(paths)
    if len(paths) != 1:
        raise ValueError("Esperado exatamente um arquivo: "+label)
    return paths[0]

def build(root, out, revision):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Use o SHA de origem integral")
    root, out = root.resolve(), out.resolve()
    if out == root or out in root.parents or out.exists():
        raise ValueError("Use uma pasta de saída nova, nunca a raiz do acervo")
    numbers = [int(m[1]) for l in (root/"INDICE-ATUALIZADO.md").read_text(encoding="utf-8").splitlines() if (m := ROW.match(l))]
    if numbers != list(range(1, 58)):
        raise ValueError("Índice esperado de 57 iniciativas; revisar configuração")
    out.mkdir(parents=True)
    manifest = {"source_commit": revision, "status": "candidatos_sem_revisao_visual", "projects": []}
    for n in numbers:
        entry = {"number": n}
        manifest["projects"].append(entry)
        if n in PRIVATE:
            entry["status"] = "privado_omitido"
            continue
        try:
            source = unique((root/FOLDER).glob(f"{n:02} - *.md"), str(n))
            content = source.read_text(encoding="utf-8")
            if "**Estado:** HEAD público observado." not in content:
                raise ValueError("Snapshot público não confirmado")
            original = list(root.glob(f"{n:02} - *.docx"))
            if len(original) != (1 if n <= 53 else 0):
                raise ValueError("Inventário Word diverge")
            current = None
            if n in (38,39,54,55,56,57):
                md = unique(root.glob(f"{n:02} - *.md"), f"ficha {n}")
                current = (md.read_text(encoding="utf-8"), BASE+revision+"/"+quote(md.name))
            name = original[0].name if original else md.with_suffix(".docx").name
            section = make_section(name[:-5], content, BASE+revision+"/"+quote(source.relative_to(root).as_posix()), current, bool(original))
            if original:
                before = original[0].read_bytes()
                output = append_existing(before, section)
                entry["original_sha256"] = digest(before)
                entry["preservation"] = "XML original e partes nao-documentais comparadas"
                if digest(original[0].read_bytes()) != entry["original_sha256"]:
                    raise ValueError("Original modificado")
            else:
                buff = io.BytesIO()
                section.save(buff)
                output = buff.getvalue()
                entry["preservation"] = "documento novo"
            Document(io.BytesIO(output))
            (out/name).write_bytes(output)
            entry.update(status="candidato", file=name, sha256=digest(output), source_sha256=digest(content.encode("utf-8")))
        except Exception as exc:
            entry.update(status="bloqueado", reason=str(exc))
    manifest["candidate_count"] = sum(x["status"]=="candidato" for x in manifest["projects"])
    manifest["blocked_count"] = sum(x["status"]=="bloqueado" for x in manifest["projects"])
    (out/"manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f'{manifest["candidate_count"]} candidatos; {manifest["blocked_count"]} bloqueados; 4 privados omitidos')
    return int(manifest["blocked_count"] != 0 or manifest["candidate_count"] != 53)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--revision", required=True)
    a = p.parse_args()
    return build(a.root, a.out, a.revision)

if __name__ == "__main__":
    raise SystemExit(main())
