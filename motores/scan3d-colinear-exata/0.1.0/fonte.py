"""Extracted exact integer segment consolidation from own SCAN3D candidate."""
def consolidate_exact(segments):
    """Combine only consecutive collinear forward moves with exact E/axis ratio.
    Input integer micrometre XY, integer 10^-5 mm filament, feed. No float or tolerance.
    A segment is (x0,y0,x1,y1,e,f); do not use across type/layer/travel boundaries.
    """
    out=[]
    for item in segments:
        if not (isinstance(item,(list,tuple)) and len(item)==6 and all(type(v) is int for v in item)):
            raise ValueError("segmento inteiro inválido")
        x0,y0,x1,y1,e,f=item
        if e<=0 or f<=0 or (x0,y0)==(x1,y1):
            out.append(tuple(item));continue
        if out:
            a,b,c,d,E,F=out[-1]
            u=(c-a,d-b);v=(x1-x0,y1-y0)
            axis=0 if abs(u[0])>=abs(u[1]) else 1
            if ((c,d)==(x0,y0) and F==f and E>0 and u[0]*v[1]==u[1]*v[0]
                and u[0]*v[0]+u[1]*v[1]>0 and E*v[axis]==e*u[axis]):
                out[-1]=(a,b,x1,y1,E+e,f);continue
        out.append(tuple(item))
    return out
