"""Peças de escribariscos-estaveis: iou."""
from __future__ import annotations

def iou(a,b):
    x,y,X,Y=a;u,v,U,V=b
    i=max(0,min(X,U)-max(x,u))*max(0,min(Y,V)-max(y,v))
    return i/((X-x)*(Y-y)+(U-u)*(V-v)-i)
