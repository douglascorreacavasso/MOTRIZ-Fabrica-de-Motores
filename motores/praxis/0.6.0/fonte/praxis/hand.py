"""Experimental radial five-finger hand, fixed spherical object, SI.
Independent diagonal joint inertia, PD torque, unilateral normal penalty.
No coupled rigid-body dynamics, tangential contact integration or hardware.
"""
from math import sin, cos, pi, sqrt, isfinite
from .physics3d import G, norm, mul, add, sub, segment_distance

LENGTHS = (.038, .027, .019)
INERTIA = (.00012, .000055, .000025)
KP = (.32, .18, .10)
KD = (.018, .010, .006)
LIMIT = (.35, .22, .14)
NAMES = ('Indicador', 'Médio', 'Anelar', 'Mínimo', 'Polegar')
DT = .001
PAD = .004


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def fk_finger(q, azimuth, radius=.045):
    """Three flexion hinges; radial base, fixed azimuth, returns four XYZ joints."""
    radial = (cos(azimuth), sin(azimuth), 0.)
    p = add(mul(radial, radius+.035), (0., 0., -.060))
    points = [p]; a = 0.
    for length, angle in zip(LENGTHS, q):
        a += angle
        p = add(p, add(mul(radial, -length*sin(a)), (0., 0., length*cos(a))))
        points.append(p)
    return points


def jacobian(q, azimuth):
    angles = [sum(q[:i+1]) for i in range(3)]
    return [(-cos(azimuth)*sum(LENGTHS[k]*cos(angles[k]) for k in range(j,3)),
             -sin(azimuth)*sum(LENGTHS[k]*cos(angles[k]) for k in range(j,3)),
             -sum(LENGTHS[k]*sin(angles[k]) for k in range(j,3))) for j in range(3)]


def quality(contacts, radius, friction):
    """Approximate friction cones (8 edges), normalized 6D wrench hull.
    epsilon is distance from origin to boundary of the convex hull of unit
    normal-load primitives, torque scaled by radius. Requires SciPy for hull.
    A rank-deficient hull is not force closure. No soft-finger torsion.
    """
    try:
        import numpy as np
        from scipy.spatial import ConvexHull, QhullError
    except ImportError:
        return dict(epsilon=None, force_closure=None, rank=None, method='SciPy indisponível')
    w = []
    for c in contacts:
        if c['normal_n'] <= 1e-5: continue
        n = c['outward']; t = (-n[1], n[0], 0.)
        if norm(t)<1e-9: t=(1.,0.,0.)
        t=mul(t,1/norm(t)); b=cross(n,t)
        for i in range(8):
            a=2*pi*i/8
            f=add(mul(n,-1),mul(add(mul(t,cos(a)),mul(b,sin(a))),friction))
            w.append((*f,*mul(cross(c['point'],f),1/radius)))
    if len(w)<7: return dict(epsilon=0.,force_closure=False,rank=0,method='8-edge normalized wrench hull')
    a=np.asarray(w); rank=int(np.linalg.matrix_rank(a-a[0],tol=1e-9))
    if rank<6: return dict(epsilon=0.,force_closure=False,rank=rank,method='8-edge normalized wrench hull')
    try: h=ConvexHull(a)
    except QhullError: return dict(epsilon=None,force_closure=None,rank=rank,method='Hull degenerado numericamente')
    e=float(min(-h.equations[:,-1]/np.linalg.norm(h.equations[:,:-1],axis=1)))
    return dict(epsilon=max(0.,e),force_closure=e>1e-8,rank=rank,method='8-edge normalized wrench hull')


def simulate_hand(mode='power', radius=.045, mass=.25, friction=.6, pressure_limit=60000.):
    vals=(radius,mass,friction,pressure_limit)
    if mode not in ('pinch','power') or not all(isfinite(v) for v in vals) or not (.025<=radius<=.065 and .05<=mass<=3 and 0<=friction<=1.5 and 100<=pressure_limit<=1e7):
        raise ValueError('Parâmetros da mão inválidos')
    active=(0,4) if mode=='pinch' else tuple(range(5))
    az=[0.,2*pi/5,4*pi/5,6*pi/5,pi if mode=='pinch' else 8*pi/5]
    q=[[0.]*3 for _ in az]; v=[[0.]*3 for _ in az]
    frames=[]; contacts=[]; max_torque=0.; max_pen=0.; max_pressure=0.; shaft_overlap=0.
    for step in range(1201):
        contacts=[]; poses=[]; ramp=min(1.,step/450)
        for i,a in enumerate(az):
            p=fk_finger(q[i],a,radius); tip=p[-1]; d=norm(tip)
            n=mul(tip,1/max(d,1e-12)); j=jacobian(q[i],a)
            velocity=tuple(sum(j[k][axis]*v[i][k] for k in range(3)) for axis in range(3))
            pen=max(0.,radius+PAD-d) if i in active else 0.
            normal=max(0.,min(25.,1800*pen-2*dot(n,velocity))) if pen>0 else 0.
            force=mul(n,normal); max_pen=max(max_pen,pen)
            max_pressure=max(max_pressure,normal/(pi*PAD**2))
            shaft_overlap=max(shaft_overlap,*(max(0.,radius-segment_distance((0.,0.,0.),u,w)) for u,w in zip(p[:2],p[1:3])))
            goal=[.55*ramp,.75*ramp,.70*ramp] if i in active else [0.]*3
            tau=[max(-LIMIT[k],min(LIMIT[k],KP[k]*(goal[k]-q[i][k])-KD[k]*v[i][k])) for k in range(3)]
            max_torque=max(max_torque,*map(abs,tau))
            poses.append(dict(name=NAMES[i],points=p,q_rad=q[i][:],torque_nm=tau,normal_n=normal))
            if normal>1e-5: contacts.append(dict(finger=NAMES[i],outward=n,point=mul(n,radius),normal_n=normal,pressure_pa=normal/(pi*PAD**2)))
            if step<1200:
                for k in range(3):
                    v[i][k]+=DT*(tau[k]+dot(j[k],force)-.002*v[i][k])/INERTIA[k]
                    nxt=q[i][k]+DT*v[i][k]; q[i][k]=max(0.,min(1.5,nxt))
                    if q[i][k]!=nxt: v[i][k]=0.
        if step%30==0: frames.append(dict(t_s=step*DT,fingers=poses,contacts=contacts))
    metric=quality(contacts,radius,friction)
    # Optimistic vertical friction bound, NOT an equilibrium feasibility test.
    cap=sum(friction*c['normal_n']*sqrt(max(0.,1-c['outward'][2]**2)) for c in contacts)
    required=1.2*mass*G; pressure=max((c['pressure_pa'] for c in contacts),default=0.)
    return dict(model='radial-hand-fixed-sphere-v1',mode=mode,radius_m=radius,mass_kg=mass,friction=friction,
                contacts=contacts,frames=frames,quality=metric,vertical_friction_bound_n=cap,required_n=required,
                pressure_final_pa=pressure,pressure_peak_pa=max_pressure,pressure_limit_pa=pressure_limit,pressure_ok=max_pressure<=pressure_limit,
                load_bound_ok=cap>=required,contact_count=len(contacts),max_actuator_torque_nm=max_torque,
                max_penetration_m=max_pen,proximal_shaft_centerline_overlap_m=shaft_overlap,hardware=False)
