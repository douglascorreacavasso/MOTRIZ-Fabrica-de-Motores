"""Peças de pesquisadorregras-rede: separar, ip_sensivel."""
from __future__ import annotations

import ipaddress

from urllib.parse import urlsplit

def separar(url):
    if not isinstance(url, str) or not url or '\\' in url or any(ord(c) < 32 or ord(c) == 127 or c.isspace() for c in url):
        raise ValueError('endereço inválido')
    p = urlsplit(url)
    if p.scheme not in ('http', 'https') or not p.hostname or p.username is not None or p.password is not None or p.port == 0:
        raise ValueError('endereço HTTP(S) sem credenciais obrigatório')
    if '%' in p.hostname:
        raise ValueError('zona ou escape no host não permitido')
    return p

def ip_sensivel(valor):
    ip = ipaddress.ip_address(valor)
    ip = getattr(ip, 'ipv4_mapped', None) or ip
    return ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast or ip.is_reserved
