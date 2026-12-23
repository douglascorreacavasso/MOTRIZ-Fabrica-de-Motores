"""L1-03 fixture-only; independent periodic convolution oracle for Lenia-like BIOMA N0."""
from pathlib import Path
import sys,json,math,random
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-01-genesis-candidato'))
from adapter import native
N=24; R=4
def reference(a,steps,mu=.2,si=.08,dt=.1):
    weights=[]
    for y in range(-R,R+1):
        for x in range(-R,R+1):
            r=math.hypot(x,y)/R
            if 0<r<1:weights.append((y,x,math.exp(4-1/(r*(1-r)))))
    z=sum(w for y,x,w in weights)
    for _ in range(steps):
        a=[[min(1,max(0,a[y][x]+dt*(2*math.exp(-.5*((sum(w*a[(y+dy)%N][(x+dx)%N] for dy,dx,w in weights)/z-mu)/si)**2)-1))) for x in range(N)] for y in range(N)]
        if sum(map(sum,a))<1e-3: break
    return a
def run(a,steps=5):
    return native('bioma',{'raio':R,'centro':.2,'largura':.08,'ritmo':10,'comeco':a},
                  {'tamanho':N,'passos':steps,'quadros':0,'altura_mm':None,'semente':9})
def main():
    rng=random.Random(93);tests=[]
    cases=[[[v]*N for _ in range(N)] for v in (0.,.2,.83)]
    cases+= [[[rng.uniform(0,.65) for x in range(N)] for y in range(N)] for _ in range(3)]
    for i,a in enumerate(cases):
        y=run(a);pred=reference(a,5)
        mae=sum(abs(y['desenho'][r][c]-pred[r][c]) for r in range(N) for c in range(N))/(N*N)
        err=max(abs(y['desenho'][r][c]-pred[r][c]) for r in range(N) for c in range(N))
        assert err<=.000501 and abs(y['massa']-sum(map(sum,pred)))<=.000501
        tests.append({'case':i,'mae':mae,'max_abs_error':err,'native_type':y['tipo'],'steps':y['passos_vividos']})
    a=cases[-1];shift=lambda v:[[v[(y-3)%N][(x-5)%N] for x in range(N)] for y in range(N)]
    equiv=run(shift(a))['desenho']==shift(run(a)['desenho'])
    assert equiv
    bad=False
    try:native('bioma',{'raio':20,'comeco':[[0.1]]},{'tamanho':24,'passos':1})
    except RuntimeError:bad=True
    assert bad
    rec={'scope':'fixture BIOMA N0, NOT MORFOGENESE integration. Consumer source missing, only manifesto 0.5.0; Lenia/Evolution Gym static study, no third party code executed.',
         'cases':tests,'translation_equivariant_periodic':equiv,'invalid_radius_rejected':bad,'cells_compared':6*N*N,'max_error':max(x['max_abs_error'] for x in tests)}
    (ROOT/'receipt-l1-03-fixture.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    print(json.dumps(rec))
if __name__=='__main__':main()

