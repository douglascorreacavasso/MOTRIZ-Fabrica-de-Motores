"""L1-07 DEDALO source partial; independent virtual toy linkage fixture using GARRA N0.
No real hardware, no deployment or weapon-related purpose.
"""
from pathlib import Path
import sys,json,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-01-genesis-candidato'))
from adapter import native
E=[{'eixo':'y','ate_o_proximo':[0,0,.20],'min':-120,'max':120},
   {'eixo':'y','ate_o_proximo':[0,0,.20],'min':-120,'max':120}]
START=[15,25]
def points(q):
    a,b=map(math.radians,q);p=[.2*math.sin(a),0,.2*math.cos(a)]
    return [[0,0,0],p,[p[0]+.2*math.sin(a+b),0,p[2]+.2*math.cos(a+b)]]
def call(target,ob=None,start=START):
    return native('garra',{'elos':E,'angulos_agora':start,'alvo':target,'obstaculos':ob or [],'raio_do_braco':.01},
                  {'semente':23,'margem_m':.005})
def main():
    tests=[]
    for q in ([40,30],[-35,45],[5,-50]):
        target=points(q)[-1];r=call(target)
        if r.get('conseguiu'):
            path=r['caminho_graus'];times=r['tempos_s'];e=math.dist(points(path[-1])[-1],target)
            limits=all(all(-120<=a<=120 for a in q) for q in path)
            timing=len(times)==len(path) and all(a<=b for a,b in zip(times,times[1:]))
            tests.append({'case':'virtual_articulated_toy','target_fixture':target,'error':e,'limits':limits,'time_order':timing,'pass':e<.002 and limits and timing and r['giro_total_rad']<=r['giro_antes_de_encurtar_rad']+1e-4})
        else:tests.append({'case':'virtual_articulated_toy','pass':False,'reason':r})
    collision=call(points([40,30])[-1],[{'centro':points(START)[1],'raio':.03}])
    far=call([1,0,1])
    tests.append({'case':'initial_overlap_refused','pass':not collision.get('conseguiu'),'response':collision})
    tests.append({'case':'out_of_reach_refused','pass':not far.get('conseguiu'),'response':far})
    try:call(points([40,30])[-1],start=[150,25])
    except RuntimeError:invalid=True
    else:invalid=False
    tests.append({'case':'joint_limit_invalid','pass':invalid})
    rec={'scope':'GARRA N0 fixture only virtual two-link toy; NOT DEDALO integration; historical delta source requires missing v0.5 base topology/kinematics. No external dependencies executed','tests':tests,'gate':all(x['pass'] for x in tests)}
    (ROOT/'receipt-l1-07-fixture.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    print(json.dumps(rec))
if __name__=='__main__':main()

