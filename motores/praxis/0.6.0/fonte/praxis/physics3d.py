"""Experimental 3D kinematic arm and translational sphere dynamics, SI units.
No hardware, rigid-body rotations, finger contacts or arm torque simulation.
"""
from math import sin, cos, atan2, acos, hypot, sqrt, isfinite, pi
from dataclasses import dataclass, asdict
BASE=(0.,0.,.40); L=(.55,.48); DT=1/240; G=9.81; R=.045

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,k): return tuple(x*k for x in a)
def norm(a): return sqrt(sum(x*x for x in a))
def dist(a,b): return norm(sub(a,b))
def fk(q):
    yaw,a,b=q
    def v(l,p): return (l*cos(p)*cos(yaw),l*cos(p)*sin(yaw),l*sin(p))
    e=add(BASE,v(L[0],a)); return (BASE,e,add(e,v(L[1],a+b)))
def ik(p):
    x,y,z=sub(p,BASE); r=hypot(x,y); c=(r*r+z*z-L[0]**2-L[1]**2)/(2*L[0]*L[1])
    if not -1<=c<=1: raise ValueError('Ponto fora do alcance 3D')
    b=-acos(c); a=atan2(z,r)-atan2(L[1]*sin(b),L[0]+L[1]*cos(b)); q=(atan2(y,x),a,b)
    if abs(a)>2.8 or abs(b)>2.85: raise ValueError('Limite articular 3D')
    return q

def segment_distance(p,a,b):
    d=sub(b,a); den=sum(x*x for x in d); t=max(0,min(1,sum(x*y for x,y in zip(sub(p,a),d))/den)) if den else 0
    return dist(p,add(a,mul(d,t)))

@dataclass(frozen=True)
class Scenario:
    name:str
    source:tuple=(.48,.24,R)
    target:tuple=(.48,-.32,R)
    obstacle:tuple|None=None # center xyz + radius
    mass:float=.25
    friction:float=.6
    normal:float=8.
    height:float=.32

SCENES3={s.name:s for s in [Scenario('Transporte'),Scenario('Obstáculo elevado',obstacle=(.48,-.04,.13,.085)),Scenario('Carga pesada',mass=2.),Scenario('Baixa aderência',friction=.06),Scenario('Inalcançável 3D',target=(1.4,0,R))]}

def check_arm(points, obstacle):
    if min(p[2] for p in points)<.025: return False
    if obstacle:
        c=obstacle[:3]; r=obstacle[3]
        if any(segment_distance(c,a,b)<r+.025 for a,b in zip(points,points[1:])): return False
    return True

def simulate(s:Scenario, waypoints=()):
    if len(s.source)!=3 or len(s.target)!=3 or (s.obstacle is not None and (len(s.obstacle)!=4 or s.obstacle[3]<=0)):
        raise ValueError('Geometria inválida')
    if len(waypoints)>8 or any(len(p)!=3 or not all(isfinite(v) and abs(v)<=1.1 for v in p) or not .15<=p[2]<=s.height for p in waypoints):
        raise ValueError('Pontos intermediários inválidos')
    vals=(*s.source,*s.target,s.mass,s.friction,s.normal,s.height,*(s.obstacle or ()))
    if not all(isfinite(v) for v in vals) or not (.05<=s.mass<=3 and 0<=s.friction<=1.5 and 0<=s.normal<=30 and .15<=s.height<=.65): raise ValueError('Parâmetros físicos inválidos')
    if s.source[2]!=R or s.target[2]!=R: raise ValueError('Fonte e destino devem estar sobre a mesa')
    above=lambda p:(p[0],p[1],s.height)
    start=(.40,.38,.30); src=s.source; dst=s.target
    # Preflight every integration sample, before executing any phase.
    stages=[('APROXIMAR',start,above(src),.8,False),('DESCER',above(src),src,.8,False),('SEGURAR',src,src,.4,True),('LEVANTAR',src,above(src),1.,True),('TRANSPORTAR',above(src),above(dst),1.5,True),('BAIXAR',above(dst),dst,1.,True),('SOLTAR',dst,dst,.15,False),('RECUAR',dst,above(dst),.8,False),('ESTABILIZAR',above(dst),above(dst),.6,False)]
    if waypoints:
        travel=[above(src),*waypoints,above(dst)]
        stages[4:5]=[('TRANSPORTAR',a,b,max(.8,1.5*dist(a,b)/max(dist(above(src),above(dst)),.1)),True) for a,b in zip(travel,travel[1:])]
    path=[]
    previous_tip=start
    if not check_arm(fk(ik(start)),s.obstacle): raise ValueError('Posição inicial em colisão')
    for phase,a,b,duration,hold in stages:
        n=round(duration/DT)
        for i in range(1,n+1):
            t=i/n; u=t**3*(10+t*(-15+6*t)); p=add(a,mul(sub(b,a),u)); q=ik(p); points=fk(q)
            if not check_arm(points,s.obstacle): raise ValueError('Trajetória do braço intercepta obstáculo ou mesa')
            if hold and s.obstacle and segment_distance(s.obstacle[:3],previous_tip,p)<R+s.obstacle[3]+.015: raise ValueError('Carga planejada intercepta obstáculo')
            path.append((phase,p,q,points,hold)); previous_tip=p
    pos=src; vel=(0.,0.,0.); prev=start; frames=[]; active=False; failed=None; picked=False; peak=0.; maxz=R; floor=0; cap=2*s.friction*s.normal; maxgap=0.; prevphase=None
    for i,(phase,p,q,points,hold) in enumerate(path):
        pv=mul(sub(p,prev),1/DT); prev=p
        if phase=='SEGURAR' and prevphase!=phase:
            active=dist(pos,p)<.012 and cap>=s.mass*G
            if not active: failed='Preensão insuficiente para sustentar a carga'
        if not hold: active=False
        force=(0.,0.,0.)
        if active:
            desired=add(add(mul(sub(p,pos),s.mass*180),mul(sub(pv,vel),s.mass*25)),(0,0,s.mass*G))
            f=norm(desired); force=mul(desired,min(1,cap/max(f,1e-12))); peak=max(peak,norm(force)); gap=dist(pos,p); maxgap=max(maxgap,gap)
            if gap>.065: active=False; force=(0.,0.,0.); failed='Carga escapou da preensão'
        old_pos=pos
        acc=add(mul(force,1/s.mass),(0.,0.,-G)); vel=add(vel,mul(acc,DT)); pos=add(pos,mul(vel,DT))
        if pos[2]<R:
            pos=(pos[0],pos[1],R); vel=(vel[0],vel[1],max(0,vel[2])); speed=hypot(*vel[:2]); k=max(0,1-.45*G*DT/max(speed,1e-12)); vel=(vel[0]*k,vel[1]*k,vel[2]); floor+=1
        if s.obstacle and segment_distance(s.obstacle[:3],old_pos,pos)<R+s.obstacle[3]:
            failed='Contato da carga com obstáculo: execução interrompida'; active=False
        maxz=max(maxz,pos[2]); picked |= pos[2]>R+.08
        if i%8==0 or prevphase!=phase or i==len(path)-1 or failed and 'obstáculo' in failed:
            frames.append(dict(t=round((i+1)*DT,4),phase=phase,points=points,q=q,object=pos,force=norm(force),grasp=active,velocity=vel))
        prevphase=phase
        if failed and 'obstáculo' in failed: break
    error=dist(pos,dst); success=not failed and picked and error<.025 and norm(vel)<.025
    return dict(engine='PRÁXIS 3D experimental',scene=asdict(s),frames=frames,success=success,reason=failed or ('Transporte concluído' if success else 'Destino não atingido'),metrics=dict(error_m=error,peak_force_n=peak,grasp_limit_n=cap,max_height_m=maxz,steps=i+1,dt_s=DT,floor_steps=floor,max_grasp_gap_m=maxgap,final_speed_m_s=norm(vel)))
