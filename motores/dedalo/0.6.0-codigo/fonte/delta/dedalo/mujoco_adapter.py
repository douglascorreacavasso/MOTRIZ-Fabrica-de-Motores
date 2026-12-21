"""Optional explicit MuJoCo backend. No fallback to planar results."""
import math
from .assembly import Assembly, mjcf
from .core import Genome

def run(genome, seconds=3, terrain='piso'):
    a=Assembly.from_genome(genome) if isinstance(genome,Genome) else genome.validate()
    if not isinstance(seconds,(int,float)) or not math.isfinite(seconds) or not .1<=seconds<=30:raise ValueError('Duração: 0,1 a 30 s')
    try:import mujoco
    except ImportError as e:raise RuntimeError('MuJoCo ausente ou incompleto. Instale requirements-mujoco.txt; não houve simulação 3D.') from e
    model=mujoco.MjModel.from_xml_string(mjcf(a,terrain));d=mujoco.MjData(model);dt=float(model.opt.timestep);work=0.;path=[];max_tilt=0.
    mujoco.mj_forward(model,d)
    for _ in range(round(.5/dt)):mujoco.mj_step(model,d)
    start=d.qpos[:3].copy();target=a.speed/a.radius
    for step in range(round(seconds/dt)):
        for i in range(model.nu):d.ctrl[i]=max(-a.torque,min(a.torque,.35*(target-float(d.actuator_velocity[i]))))
        mujoco.mj_step(model,d)
        if not all(math.isfinite(float(v)) for v in list(d.qpos)+list(d.qvel)):raise RuntimeError('Estado físico não finito')
        work+=sum(abs(float(f*v)) for f,v in zip(d.actuator_force,d.actuator_velocity))*dt
        qw,qx,qy,qz=map(float,d.qpos[3:7]); tilt=math.acos(max(-1,min(1,1-2*(qx*qx+qy*qy))));max_tilt=max(max_tilt,tilt)
        if step%max(1,round(.05/dt))==0:path.append([float(d.time-.5),*map(float,d.qpos[:3])])
    end=d.qpos[:3].copy();return dict(backend='mujoco',version=mujoco.__version__,seconds=seconds,terrain=terrain,assembly_id=a.id,position_m=end.tolist(),displacement_m=(end-start).tolist(),work_j=work,max_tilt_deg=math.degrees(max_tilt),path=path,warning_count=sum(int(w.number) for w in d.warning),terrain_note='cascalho representa somente atrito reduzido, não partículas')


def check_topology(topology, values=None):
    """Compare actual MuJoCo forward geometry to DÉDALO, without time integration."""
    from . import kinematics as kin
    expected=kin.forward(topology,values)
    try:import mujoco
    except ImportError as e:raise RuntimeError('MuJoCo ausente; não houve simulação 3D.') from e
    m=mujoco.MjModel.from_xml_string(kin.mjcf(topology));d=mujoco.MjData(m)
    for name,value in (values or {}).items():
        i=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_JOINT,name+'_joint')
        if i<0:raise RuntimeError('Junta não encontrada: '+name)
        d.qpos[m.jnt_qposadr[i]]=value
    mujoco.mj_forward(m,d);errors={}
    for name,p in expected.items():
        i=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_GEOM,name+'_geom')
        if i<0:raise RuntimeError('Geometria não encontrada: '+name)
        errors[name]=math.dist(d.geom_xpos[i],p.center)
    return dict(backend='mujoco_forward',version=mujoco.__version__,max_error_m=max(errors.values()),errors_m=errors,passed=max(errors.values())<=1e-7)
