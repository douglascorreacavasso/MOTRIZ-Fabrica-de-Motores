"""Optional MuJoCo hand contact smoke test; not yet executed against MuJoCo."""
import json
from math import sin, cos, pi


def model_xml():
    fingers=[]; actuators=[]
    for i in range(5):
        a=2*pi*i/5; x,y=.08*cos(a),.08*sin(a)
        fingers.append(f'''<body name="finger{i}" pos="{x} {y} -.06" euler="0 0 {a}">
        <joint name="j{i}a" axis="0 -1 0" range="0 1.5"/><geom type="capsule" fromto="0 0 0 0 0 .038" size=".003" mass=".02"/>
        <body pos="0 0 .038"><joint name="j{i}b" axis="0 -1 0" range="0 1.5"/><geom type="capsule" fromto="0 0 0 0 0 .027" size=".003" mass=".015"/>
        <body pos="0 0 .027"><joint name="j{i}c" axis="0 -1 0" range="0 1.5"/><geom type="capsule" fromto="0 0 0 0 0 .019" size=".004" mass=".01"/></body></body></body>''')
        for j in 'abc':actuators.append(f'<position joint="j{i}{j}" kp=".3" ctrlrange="0 1.5" forcerange="-.35 .35"/>')
    return '<mujoco model="praxis_hand"><compiler angle="radian"/><option timestep=".001" gravity="0 0 0"/><default><joint damping=".02"/><geom friction=".6 .005 .0001"/></default><worldbody><geom name="object" type="sphere" size=".045"/>'+''.join(fingers)+'</worldbody><actuator>'+''.join(actuators)+'</actuator></mujoco>'


def probe():
    import mujoco
    import numpy as np
    model=mujoco.MjModel.from_xml_string(model_xml()); data=mujoco.MjData(model)
    contact_steps=0; max_force=0.; obj=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,'object')
    for step in range(1200):
        data.ctrl[:]=np.tile([.55,.75,.70],5)*min(1.,step/450)
        mujoco.mj_step(model,data)
        found=False
        for i in range(data.ncon):
            c=data.contact[i]
            if obj in (c.geom1,c.geom2):
                f=np.zeros(6);mujoco.mj_contactForce(model,data,i,f);max_force=max(max_force,float(abs(f[0])));found=True
        contact_steps+=int(found)
    passed=bool(np.isfinite(data.qpos).all() and contact_steps>0 and max_force>0)
    return dict(engine='MuJoCo',version=mujoco.__version__,contact_steps=contact_steps,max_normal_n=max_force,joints=model.njnt,passed=passed,hardware=False)

if __name__=='__main__':
    try:r=probe()
    except Exception as e:r=dict(passed=False,error=f'{type(e).__name__}: {e}')
    print(json.dumps(r,indent=2));raise SystemExit(0 if r['passed'] else 1)
