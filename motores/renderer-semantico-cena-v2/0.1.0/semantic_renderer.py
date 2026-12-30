"""Semantic scene renderer v2. Explicit human-confirmed hypothesis, no auto recognition.
Analytic ray/cylinder 2D optical cross-section, Snell and Schlick, volumetric emission
through refracted chord, directional fog, beveled material relief and lamp mounts.
CPU-only. This is an illustrative reconstruction, not measured physical recovery."""
from pathlib import Path
import json,hashlib,time,copy,math
import numpy as np
import cv2
from PIL import Image,ImageDraw
def smooth(a,b,v):
    q=np.clip((v-a)/(b-a),0,1)
    return q*q*(3-2*q)
def srgb_to_linear(x):
    return np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4)
def linear_to_srgb(x):
    x=np.maximum(x,0)
    return np.clip(np.where(x<.0031308,x*12.92,1.055*x**(1/2.4)-.055),0,1)
def g(x,s): return cv2.GaussianBlur(x,(0,0),s)
def fbm(rng,shape):
    h,w=shape
    out=np.zeros(shape,np.float32)
    for n,a in [(9,.42),(22,.27),(48,.14),(96,.09),(220,.055),(450,.025)]:
        q=cv2.resize(rng.normal(size=(n,n)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)
        out+=a*q
    return out
def coords(X,Y,a,b):
    dx,dy=np.array(b)-a
    L=np.hypot(dx,dy)
    u=(X-a[0])*dx/L+(Y-a[1])*dy/L
    v=-(X-a[0])*dy/L+(Y-a[1])*dx/L
    return u,v,L
def segment_dist(X,Y,a,b):
    u,v,L=coords(X,Y,a,b)
    return np.hypot(v,np.maximum(np.maximum(-u,u-L),0))

ROOT=Path(__file__).parent
cv2.setNumThreads(2)
F=np.float32
def rgb(a): return np.array(a,dtype=F)
def validate_scene(raw,*,accept_semantic=False):
    if accept_semantic is not True: raise ValueError("explicit opt-in required")
    if not isinstance(raw,dict) or raw.get("schema_version")!="1.0": raise ValueError("schema")
    if raw.get("requires_explicit_opt_in") is not True or raw.get("source",{}).get("semantic_materials")!="confirmado_usuario": raise ValueError("provenance")
    def num(v,lo,hi):
        if type(v) not in (float,int) or not math.isfinite(v) or not lo<=v<=hi: raise ValueError("invalid number")
        return float(v)
    def point(v):
        if not isinstance(v,list) or len(v)!=2: raise ValueError("point")
        return [num(x,-.25,1.25)*384 for x in v]
    def emission(v):
        if not isinstance(v,list) or len(v)!=3: raise ValueError("emission")
        return [num(x,0,3) for x in v]
    objs=raw.get("objects")
    if not isinstance(objs,list) or len(objs)!=3: raise ValueError("requires 3 explicit objects")
    lamp=None; rods=[]; ids=set(); orders=set()
    for o in objs:
        if not isinstance(o,dict) or not isinstance(o.get("id"),str) or o["id"] in ids: raise ValueError("ID")
        ids.add(o["id"])
        a,b=point(o.get("a")),point(o.get("b")); radius=num(o.get("radius"),.004,.08)*384
        L=np.linalg.norm(np.array(b)-a)
        if L<5: raise ValueError("zero length")
        e=emission(o.get("emission_rgb_linear"))
        z=o.get("occlusion_order")
        if type(z) is not int or z not in (0,1,2) or z in orders: raise ValueError("depth order")
        orders.add(z)
        if o.get("material")=="metal_neon_orange" and o.get("primitive")=="capsule":
            if lamp or z!=0: raise ValueError("lamp order")
            lamp=dict(a=a,b=b,radius=radius,e=e)
        elif o.get("material")=="cristal_plasma_azul" and o.get("primitive")=="cylinder":
            if z==0: raise ValueError("rod order")
            collars=o.get("collars_axial",[])
            if not isinstance(collars,list) or len(collars)>8: raise ValueError("collars")
            collars=[num(x,0,L/384)*384 for x in collars]
            rods.append(dict(a=a,b=b,radius=radius,e=e,phase=num(o.get("phase"),0,6.3),collars=collars,z=z,id=o["id"]))
        else: raise ValueError("unsupported material/primitive")
    if lamp is None or len(rods)!=2: raise ValueError("lamp + two rods required")
    rods.sort(key=lambda x:x["z"])
    intersections=raw.get("intersections")
    if not isinstance(intersections,list) or len(intersections)!=1 or set(intersections[0].get("objects",[]))!={r["id"] for r in rods} or intersections[0].get("classification")!="projected_overlap": raise ValueError("intersection")
    wall=raw.get("wall",{})
    if wall.get("material")!="concreto_vermelho_indireto": raise ValueError("wall")
    seams,relief=wall.get("seams_x"),wall.get("relief_segments")
    if not isinstance(seams,list) or len(seams)>10 or not isinstance(relief,list) or len(relief)>30: raise ValueError("wall geometry")
    rel=[]
    for pair in relief:
        if not isinstance(pair,list) or len(pair)!=2: raise ValueError("relief")
        a,b=map(point,pair)
        if np.linalg.norm(np.array(b)-a)<1: raise ValueError("zero relief length")
        rel.append((a,b))
    return dict(lamp=lamp,rods=rods,seams_x=[num(x,0,1)*384 for x in seams],relief_segments=rel)
def detect_peaks(ref,rod):
    # Measure local B/G excess relative to warm red background. Axial maxima, NMS;
    # no plasma locations generated without positive source evidence.
    Y,X=np.mgrid[:384,:384]
    u,v,L=coords(X,Y,rod["a"],rod["b"])
    c=ref.astype(F)
    chrom=np.maximum(c[:,:,2]-c[:,:,0],0)+.7*np.maximum(c[:,:,1]-c[:,:,0],0)
    profile=np.zeros(int(L)+1,F)
    for i in range(len(profile)):
        z=chrom[(np.abs(u-i)<1.6)&(np.abs(v)<rod["radius"]+7)]
        if z.size:profile[i]=np.percentile(z,90)
    profile=g(profile[None,:],2)[0]
    candidates=[i for i in range(3,len(profile)-3) if profile[i]>=44 and profile[i]>=np.max(profile[i-3:i+4])]
    chosen=[]
    for i in sorted(candidates,key=lambda k:float(profile[k]),reverse=True):
        if all(abs(i-j)>=22 for j in chosen):
            chosen.append(i)
    peaks=[]
    for i in sorted(chosen):
        peaks.append({"axial_px":i,"score":float(profile[i]),"position_xy":[float(rod["a"][0]+(rod["b"][0]-rod["a"][0])*i/L),float(rod["a"][1]+(rod["b"][1]-rod["a"][1])*i/L)]})
    return peaks,profile
def render(ref8,raw,*,accept_semantic=False,seed=39073):
    scene=validate_scene(raw,accept_semantic=accept_semantic)
    if raw.get("roi_sha256_rgb") != hashlib.sha256(ref8.tobytes()).hexdigest(): raise ValueError("ROI SHA256 RGB mismatch")
    if ref8.shape!=(384,384,3) or ref8.dtype!=np.uint8: raise ValueError("RGB uint8 384x384")
    rng=np.random.default_rng(seed)
    ss=2
    Y,X=np.mgrid[:768,:768].astype(F)/ss
    ry,rx=np.mgrid[:384,:384].astype(F)
    hidden=np.zeros((384,384),F)
    # Remove old cylinder silhouettes only, infer surface under replacement.
    for rod in scene["rods"]:
        dist=segment_dist(rx,ry,rod["a"],rod["b"])
        hidden=np.maximum(hidden,1-smooth(rod["radius"]+7,rod["radius"]+15,dist))
    lamp=scene["lamp"]
    dl=segment_dist(rx,ry,lamp["a"],lamp["b"])
    hidden=np.maximum(hidden,1-smooth(lamp["radius"]+2,lamp["radius"]+6,dl))
    under=cv2.inpaint(ref8,(hidden>.35).astype(np.uint8)*255,6,cv2.INPAINT_TELEA)
    ref=srgb_to_linear(cv2.resize(ref8,(768,768),interpolation=cv2.INTER_CUBIC).astype(F)/255)
    under=srgb_to_linear(cv2.resize(under,(768,768),interpolation=cv2.INTER_CUBIC).astype(F)/255)
    a=cv2.resize(hidden,(768,768),interpolation=cv2.INTER_LINEAR)
    bg=ref*(1-a[...,None])+under*a[...,None]
    n=fbm(rng,(768,768)); fine=rng.normal(size=n.shape).astype(F)
    # 3D concrete normal, grazing incidence and pore-scale microrelief.
    pores=np.maximum(0,-n-.52)**2
    relief=np.zeros_like(n)
    for p,q in scene["relief_segments"]:
        d=segment_dist(X,Y,p,q)
        relief=np.maximum(relief,np.exp(-(d/2.1)**2))
    seams=np.zeros_like(n)
    for x in scene["seams_x"]:seams=np.maximum(seams,np.exp(-((X-x)/1.3)**2))
    H=.42*n-.72*pores+.07*fine-.65*seams+.92*relief
    gy,gx=np.gradient(H)
    normalz=1/np.sqrt(1+(3*gx)**2+(3*gy)**2)
    d=segment_dist(X,Y,lamp["a"],lamp["b"])
    lx=(lamp["a"][0]-X);ly=(np.clip(Y,lamp["a"][1],lamp["b"][1])-Y)
    lr=np.sqrt(lx*lx+ly*ly+22**2)
    ndotl=np.maximum(.06,normalz*(22-3*gx*lx-3*gy*ly)/lr)
    indirect=(.22+1.7*ndotl)*(42**2/(d*d+42**2))
    concrete=g(bg,6)*np.clip(1+.50*n+.085*fine-.55*pores,.45,1.65)[...,None]
    concrete+=indirect[...,None]*rgb([.060,.011,.002])
    concrete*=1-.57*seams[...,None]+.30*relief[...,None]
    # Wall face plus behind-lamp support; feather only at perimeter.
    mask=smooth(123,146,X)*smooth(359,339,X)*smooth(1,18,Y)*smooth(384,366,Y)
    lm=(1-smooth(22,40,d))*.76
    mask=np.maximum(mask,lm)
    bg=bg*(1-mask[...,None])+concrete*mask[...,None]
    # Raised relief highlights on left. Derivative defines bevel shading, no arbitrary line extension.
    bg*=1-.29*relief[...,None]
    bg+=np.maximum(0,gx-.04)[...,None]*relief[...,None]*rgb([.05,.012,.007])
    # Mounted lamp: curved tubular envelope, circular caps and visible metallic brackets.
    u,v,L=coords(X,Y,lamp["a"],lamp["b"]);r=lamp["radius"]
    cap=np.hypot(v,np.maximum(np.maximum(-u,u-L),0))
    backing=np.zeros_like(cap) # no invented full-length frame
    sh=1-.09*np.exp(-((segment_dist(X-3,Y-2,lamp["a"],lamp["b"])-r-2)/4)**2)
    bg*=sh[...,None]
    edge=np.clip((cap-r)/5,0,1)
    shell=(.35+.8*np.exp(-((edge-.75)/.13)**2)+.06*n)[...,None]*rgb([.105,.030,.015])
    bg=bg*(1-backing[...,None])+shell*backing[...,None]
    bulb=smooth(r+.4,r-.4,cap)
    normal=np.sqrt(np.maximum(0,1-(v/r)**2))
    fil=(.61+.50*normal)*(.94+.025*np.sin(u*.21)+.015*n)
    bulb_color=fil[...,None]*rgb(lamp["e"])*rgb([1.00,1.54,1.45])
    # shoulder highlights and terminations on mounts; glow bleeds around metal ends.
    shoulder=np.exp(-((v+r*.64)/.62)**2)*bulb
    bulb_color+=shoulder[...,None]*rgb([.85,.39,.10])
    bg=bg*(1-bulb[...,None])+bulb_color*bulb[...,None]
    for pos in (): # no visually unconfirmed brackets
        band=smooth(3.7,2.9,np.abs(u-pos))*smooth(r+2.7,r+1.8,np.abs(v))
        met=(.36+.62*np.exp(-((v+r*.74)/1.05)**2)+.2*normal)[...,None]*rgb([.28,.11,.040])
        bg=bg*(1-band[...,None])+met*band[...,None]
    lamp_energy=bulb*fil
    bg+= (g(lamp_energy,4)*.16+g(lamp_energy,13)*.22+g(lamp_energy,32)*.10)[...,None]*rgb([1,.26,.032])
    # rods back to front per validated occlusion order. Perspective diameter taper is modest; axes fixed to crop.
    peaks_info=[]
    for rod in scene["rods"]:
        peaks,profile=detect_peaks(ref8,rod)
        peaks_info.append({"id":rod["id"],"peaks":peaks,"profile":profile.tolist()})
        u,v,L=coords(X,Y,rod["a"],rod["b"])
        r=rod["radius"]*(.92+.12*np.clip(u/L,0,1))
        cov=smooth(r+.5,r-.5,np.abs(v))*smooth(-.5,.5,u)*smooth(L+.5,L-.5,u)
        q=np.clip(v/r,-.9999,.9999)
        cosi=np.sqrt(1-q*q)
        ior=1.47
        thetai=np.arcsin(q);thetat=np.arcsin(q/ior)
        # Snell's law at entry/exit, actual chord direction in cylinder cross-section.
        # Outgoing ray deflection is approximated on projected backing at finite gap.
        bend=np.clip(np.tan(np.clip(2*(thetai-thetat),-.82,.82))*3.1,-6,6)
        dx,dy=np.array(rod["b"])-rod["a"]
        xn=-dy/L;yn=dx/L
        refr=cv2.remap(bg,(X*ss+bend*xn*ss).astype(F),(Y*ss+bend*yn*ss).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        z0=r*cosi
        chord=2*r*np.cos(thetat)
        alpha=thetai-thetat
        velv=-np.sin(alpha);velz=-np.cos(alpha)
        v0=v
        trans=np.ones_like(n); color=np.zeros_like(bg)
        # cloud density uses coherent multi-scale 3D trigonometric turbulence with axial advection.
        # Inside the refracted chord, emissive filaments form uneven writhing bundles.
        phase=rod["phase"]
        emit=rgb(rod["e"])
        for k in range(28):
            t=(k+.5)/28
            vv=v0+velv*chord*t; zz=z0+velz*chord*t
            cloud=np.clip(.52+.22*np.sin(.24*u+.40*vv-.35*zz)+.15*np.sin(.51*u-.79*vv+.63*zz),0,1)
            sphere=np.zeros_like(n); tail=np.zeros_like(n)
            for peak in peaks:
                du=u-peak["axial_px"]
                sphere_r=3.5+1.1*np.clip((peak["score"]-44)/100,0,1)
                rr=np.sqrt(du*du+vv*vv+zz*zz)
                sphere=np.maximum(sphere,np.exp(-(rr/sphere_r)**2))
                # A short diffuse trail exists only behind a proven peak, not through gaps.
                tail=np.maximum(tail,np.exp(-((du+4)/5.4)**2-(vv/2.4)**2-(zz/3.0)**2)*(.48+.52*cloud))
            density=.016+.035*cloud**2+.44*sphere+.16*tail
            step=chord/28
            tau=np.exp(-density*step*.52)
            intensity=.012+.035*cloud+2.6*sphere+.66*tail
            hue=rgb([.41,.52,.66])+sphere[...,None]*rgb([.11,.20,.34])
            color+=trans[...,None]*(1-tau[...,None])*intensity[...,None]*hue
            trans*=tau
        # Fresnel Schlick, dielectric contamination, environment reflections from curved glass surface.
        R0=((ior-1)/(ior+1))**2
        fres=R0+(1-R0)*(1-cosi)**5
        # roughness broadens specular strips; intensity and tint follow underlying lamp position.
        warm=np.exp(-((q-.77-.04*np.sin(u*.06))/.075)**2)*(.22+.78*42**2/(d*d+42**2))
        cool=np.exp(-((q+.80+.02*np.sin(u*.11))/.045)**2)*(.45+.55*(.5+.5*np.sin(u*.021+phase)))
        glint=np.exp(-((q+.61)/.025)**2)*(.12+.88*(.5+.5*np.sin(u*.17))**6)
        coat=np.exp(-((np.abs(q)-.94)/.032)**2)
        glass=color+trans[...,None]*refr*(1-fres[...,None])*.88
        glass+=cosi[...,None]*rgb([.015,.018,.022]) # slightly milky glass
        glass+=fres[...,None]*rgb([.042,.047,.050])
        glass+=cool[...,None]*rgb([.16,.18,.20])+warm[...,None]*rgb([.19,.064,.019])+glint[...,None]*rgb([.10,.12,.14])
        glass+=coat[...,None]*rgb([.025,.030,.035])
        for at in (): # no confirmed bands
            # Collar follows cylindrical contour, small highlights and narrow bevels.
            plate=smooth(3.1,2.3,np.abs(u-at))
            beveled=np.exp(-((np.abs(u-at)-2.5)/.55)**2)
            metal=(.22+.44*cosi+.66*cool+.25*warm)[...,None]*rgb([.09,.12,.155])+beveled[...,None]*rgb([.10,.13,.16])
            glass=glass*(1-plate[...,None])+metal*plate[...,None]
        bg=bg*(1-cov[...,None])+glass*cov[...,None]
        # Directional atmospheric scattering beyond glass silhouette. Anisotropic axial wisps.
        energy=np.mean(color,axis=2)*cov
        fog_base=g(energy,5)
        fog_mod=.75+.23*np.sin(u*.12+v*.22+1.3*n)+.13*np.sin(u*.29-v*.39+2*n)
        fog=(g(energy,1.7)*.27+fog_base*.52+g(energy,14)*.21)*fog_mod
        bg+=fog[...,None]*rgb([.038,.29,.57])
    # gentle compression only highlights, not global grading; preserve unaffected pixels.
    lin=cv2.resize(bg,(384,384),interpolation=cv2.INTER_AREA)
    clip=np.maximum(lin-0.93,0)
    lin=np.minimum(lin,.93)+.07*(1-np.exp(-clip/.07))
    out=np.round(linear_to_srgb(lin)*255).astype(np.uint8)
    mask=np.max(np.abs(out.astype(np.int16)-ref8.astype(np.int16)),axis=2)>2
    out[~mask]=ref8[~mask]
    return out,mask,{"peak_evidence":peaks_info,"semantic_origin":"confirmado_usuario","roi_sha256_rgb":raw["roi_sha256_rgb"],"no_lamp_frame":True,"continuous_plasma":False}
def render_scene(reference_rgb,scene,*,accept_semantic=False,seed=39073):
    return render(reference_rgb,scene,accept_semantic=accept_semantic,seed=seed)

