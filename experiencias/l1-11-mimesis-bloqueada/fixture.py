"""L1-11 independent LAPIDADOR N0 fixture, synthetic decorative cube geometry only.
No photographs, third-party model, reconstruction claim or MIMESIS execution."""
from pathlib import Path
import sys,json,math,collections
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-01-genesis-candidato'))
from adapter import native
def mesh(level):
    v=[(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]
    f=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    for _ in range(level):
        nc=[];lookup={p:i for i,p in enumerate(v)}
        def mid(a,b):
            q=tuple((x+y)/2 for x,y in zip(v[a],v[b]))
            if q not in lookup:lookup[q]=len(v);v.append(q)
            return lookup[q]
        for a,b,c in f:
            ab=mid(a,b);bc=mid(b,c);ca=mid(c,a)
            nc.extend([(a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)])
        f=nc
    return v,f
def independent(v,f):
    edges=collections.Counter(tuple(sorted((a,b))) for tri in f for a,b in zip(tri,tri[1:]+tri[:1]))
    vol=0
    for a,b,c in f:
        x,y,z=v[a];u,w,k=v[b];i,j,l=v[c]
        vol+=(x*(w*l-k*j)+y*(k*i-u*l)+z*(u*j-w*i))/6
    used={i for tri in f for i in tri}
    return {'volume':vol,'closed':all(n==2 for n in edges.values()),'euler':len(used)-len(edges)+len(f)}
def main():
    tests=[]
    for lev,target in ((1,12),(2,24)):
        v,f=mesh(lev);base=independent(v,f);assert abs(base['volume']-1)<1e-9 and base['closed']
        r=native('lapidador',{'vertices':v,'faces':f,'faces_desejadas':target,'erro_max':.005},{})
        out=independent(r['vertices'],r['faces'])
        tests.append({'faces_before':len(f),'faces_after':len(r['faces']),'target':target,'native_max_deviation':r['maior_desvio'],'independent':out,'pass':out['closed'] and out['euler']==2 and abs(out['volume']-1)<.002 and r['maior_desvio']<=.0051 and len(r['faces'])<=target})
    try:native('lapidador',{'vertices':[[0,0,0],[0,1,0],[1,0,0]],'faces':[[0,1,9]],'faces_desejadas':1},{})
    except RuntimeError:bad=True
    else:bad=False
    tests.append({'case':'invalid_face_index','pass':bad})
    rec={'scope':'LAPIDADOR N0 fixture, not MIMESIS photogrammetry; source partial dense_colmap.py lacks motor.py and COLMAP not available','tests':tests,'gate':all(x['pass'] for x in tests)}
    (ROOT/'receipt-l1-11-fixture.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()

