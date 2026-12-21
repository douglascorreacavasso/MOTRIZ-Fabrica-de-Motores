"""Optional dependency probe. Does not drive the PRAXIS simulator or hardware."""
import json

def probe():
    import mujoco
    xml='''<mujoco model="praxis_contact_probe"><option timestep="0.002" gravity="0 0 -9.81"/><worldbody><geom type="plane" size="1 1 .1"/><body name="payload" pos="0 0 .4"><freejoint/><geom type="sphere" size=".045" mass=".25"/></body></worldbody></mujoco>'''
    m=mujoco.MjModel.from_xml_string(xml);d=mujoco.MjData(m)
    mujoco.mj_forward(m,d);start=float(d.qpos[2]); contacts=0
    for _ in range(1000):
        mujoco.mj_step(m,d);contacts+=int(d.ncon>0)
    z=float(d.qpos[2]);passed=abs(z-.045)<.015 and contacts>0
    return dict(engine='MuJoCo',version=mujoco.__version__,initial_z=start,final_z=z,contact_steps=contacts,passed=passed)

if __name__=='__main__':
    try: r=probe()
    except ImportError as e: r={'passed':False,'status':'dependency unavailable','error':str(e)}
    print(json.dumps(r,indent=2));raise SystemExit(0 if r['passed'] else 1)
