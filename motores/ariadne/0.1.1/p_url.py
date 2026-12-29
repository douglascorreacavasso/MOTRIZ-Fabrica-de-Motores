"""Peças de pesquisadorde-mar-receitas: canonical_url."""
from __future__ import annotations

from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

def canonical_url(value):
    if not isinstance(value,str) or len(value)>2048:raise ValueError("URL inválida.")
    p=urlsplit(value.strip())
    if p.scheme not in ("http","https") or not p.hostname or p.username or p.password:
        raise ValueError("Use fonte HTTP(S) sem credenciais.")
    # Fragmento e identificadores de campanhas não constituem nova evidência.
    query=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if not k.lower().startswith("utm_") and k.lower() not in ("fbclid","gclid")]
    host=p.hostname.lower()
    if ":" in host:host="["+host+"]"
    if p.port and p.port!=(443 if p.scheme=="https" else 80):host+=":"+str(p.port)
    return urlunsplit((p.scheme,host,p.path or "/",urlencode(sorted(query)), ""))
