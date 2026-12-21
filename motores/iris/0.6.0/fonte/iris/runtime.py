"""Explicit optional neural runtime; no download or silent fallback."""
import os
from pathlib import Path
from threading import RLock
from importlib.util import find_spec
from .sam import SAM2
from .core import automatic, grabcut, box_checked

_lock=RLock()
_model=None
_key=None

def checkpoint_path():
    variant=os.getenv('IRIS_SAM_VARIANT','small')
    if variant not in ('tiny','small','base_plus','large'): raise ValueError('Variante desconhecida')
    return Path(os.getenv('IRIS_SAM_CHECKPOINT') or Path(__file__).resolve().parents[1]/'models'/f'sam2.1_hiera_{variant}.pt')

def status():
    path=checkpoint_path()
    return {'engine':'sam2.1','package':find_spec('sam2') is not None,
            'checkpoint':path.is_file(),'checkpoint_path':str(path),
            'variant':os.getenv('IRIS_SAM_VARIANT','small'),
            'device':os.getenv('IRIS_SAM_DEVICE','cpu'),
            'loaded':_model is not None}

def segment(image, engine, *, box=None, positive=(), negative=(), min_area=64):
    global _model,_key
    if engine=='opencv':
        return [grabcut(image,box,positive,negative)] if box is not None else automatic(image,min_area)
    if engine!='sam2.1': raise ValueError('Motor desconhecido')
    if min_area<1: raise ValueError('Área mínima inválida')
    path=checkpoint_path()
    if not path.is_file(): raise RuntimeError('SAM 2.1: configure um checkpoint local confiável em IRIS_SAM_CHECKPOINT. Nenhum fallback executado.')
    variant=os.getenv('IRIS_SAM_VARIANT','small'); device=os.getenv('IRIS_SAM_DEVICE','cpu')
    if device not in ('cpu','cuda'): raise ValueError('Dispositivo deve ser cpu ou cuda')
    key=(str(Path(path).resolve()),variant,device)
    with _lock:
        if _model is None or _key!=key:
            _model=SAM2(*key); _key=key
        if box is not None or positive or negative:
            return [_model.segment(image,box,positive,negative)]
        rs=_model.automatic(image)
        return sorted((r for r in rs if r.mask.sum()>=min_area),key=lambda r:-int(r.mask.sum()))[:32]
