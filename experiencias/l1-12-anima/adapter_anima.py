"""ANIMA source partial: cross-check output clips only in exact original Rig module."""
from pathlib import Path
import sys,json,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-01-genesis-candidato'))
from adapter import native
B=[{'id':'root','parent':None,'offset':[0,0,0]},
   {'id':'joint','parent':'root','offset':[.4,0,0]},
   {'id':'tip','parent':'joint','offset':[.35,0,0]}]
E=[{'pai':-1 if i==0 else i-1,'osso':b['offset']} for i,b in enumerate(B)]
N=60
def q(z):
    t=math.radians(z)/2;return [math.cos(t),0,0,math.sin(t)]
def clip(keys):
    return {'schema':'anima.clip/1','name':'fixture','duration':2,'keys':keys}
def main():
    a=[[20*math.sin(i/59*2*math.pi),30*math.sin(i/59*math.pi),0] for i in range(N)]
    original=clip([{'bone':b['id'],'t':i*2/(N-1),'rotation':[0,0,a[i][j]]} for i in range(N) for j,b in enumerate(B)])
    r=native('coreografo',{'esqueleto':E,'quadros':[[q(x) for x in row] for row in a]},{'erro_max_m':.003})
    keys=[]
    for j,channel in enumerate(r['chaves']):
        for k,w,x,y,z in channel:
            # Explicitly single-axis only; no arbitrary quaternion/Euler conversion.
            assert abs(x)<1e-6 and abs(y)<1e-6
            if w<0:w,z=-w,-z
            angle=math.degrees(2*math.atan2(z,w))
            assert -180<=angle<=180
            keys.append({'bone':B[j]['id'],'t':k*2/(N-1),'rotation':[0,0,angle]})
    data={'bones':B,'original':original,'compressed':clip(keys),'tests':[i*2/(2*(N-1)) for i in range(2*N-1)],'compression_native':r}
    (ROOT/'fixture.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    print(r['chaves_antes'],r['chaves_depois'],r['erro_na_ponta_m'])
if __name__=='__main__':main()

