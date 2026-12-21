"""COLMAP SfM → dense MVS → mesh. Requires real local COLMAP with dense backend."""
import argparse, json, shutil, subprocess, time
from pathlib import Path
import numpy as np
import trimesh
from motor import sha,jsonwrite

def run(images,out,exe='colmap',max_size=1600,timeout=7200):
    images=Path(images).resolve();out=Path(out).resolve();binary=shutil.which(str(exe))
    if not binary: raise FileNotFoundError('COLMAP não encontrado; instale a edição com suporte CUDA.')
    if Path(binary).suffix.lower() in ('.bat','.cmd'): raise ValueError('Selecione o colmap.exe real, não o wrapper BAT.')
    if not images.is_dir() or out==images or images in out.parents or out in images.parents: raise ValueError('Pastas de entrada e saída independentes.')
    files=[p for p in sorted(images.iterdir()) if p.is_file() and p.suffix.lower() in ('.jpg','.jpeg','.png','.tif','.tiff')]
    if len(files)<2 or not 256<=max_size<=4000 or timeout<=0: raise ValueError('Entradas/parâmetros inválidos.')
    out.mkdir(parents=True,exist_ok=False); staged=out/'images';staged.mkdir();sparse=out/'sparse';sparse.mkdir();dense=out/'dense';dense.mkdir();txt=out/'text';txt.mkdir();db=out/'database.db';start=time.monotonic()
    report={'status':'running','inputs':{},'commands':[],'units':'relative; no metric scale assumed','chamfer':None}
    def cmd(*args):
        c=[binary,*map(str,args)];report['commands'].append(c)
        with (out/'engine.log').open('a',encoding='utf8') as log:
            log.write('\n'+json.dumps(c)+'\n');log.flush();subprocess.run(c,cwd=out,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=max(1,timeout-(time.monotonic()-start)))
    def flag(command,old,new):
        p=subprocess.run([binary,command,'-h'],capture_output=True,text=True,timeout=20);s=p.stdout+p.stderr
        for f in (new,old):
            if f in s:return f
        raise RuntimeError('Opção CPU não reconhecida: '+command)
    try:
        for p in files:
            dst=staged/p.name;shutil.copy2(p,dst);report['inputs'][p.name]=sha(dst)
        cmd('feature_extractor','--database_path',db,'--image_path',staged,flag('feature_extractor','--SiftExtraction.use_gpu','--FeatureExtraction.use_gpu'),0)
        cmd('exhaustive_matcher','--database_path',db,flag('exhaustive_matcher','--SiftMatching.use_gpu','--FeatureMatching.use_gpu'),0)
        cmd('mapper','--database_path',db,'--image_path',staged,'--output_path',sparse)
        models=[]
        for i,p in enumerate(sorted(sparse.iterdir())):
            if not (p/'points3D.bin').is_file():continue
            t=txt/str(i);t.mkdir();cmd('model_converter','--input_path',p,'--output_path',t,'--output_type','TXT')
            rows=[l.split() for l in (t/'points3D.txt').read_text().splitlines() if l.strip() and not l.startswith('#')]
            errors=[float(r[7]) for r in rows];models.append((len(rows),p,errors))
        if not models or not max(m[0] for m in models):raise RuntimeError('Sem pontos SfM')
        n,model,errors=max(models,key=lambda x:x[0]);report.update(sparse_points=n,mean_reprojection_px=float(np.mean(errors)),selected_model=model.name)
        cmd('image_undistorter','--image_path',staged,'--input_path',model,'--output_path',dense,'--output_type','COLMAP','--max_image_size',max_size)
        cmd('patch_match_stereo','--workspace_path',dense,'--workspace_format','COLMAP','--PatchMatchStereo.geom_consistency','true','--PatchMatchStereo.max_image_size',max_size)
        cloud=dense/'fused.ply';mesh=dense/'mesh.ply'
        cmd('stereo_fusion','--workspace_path',dense,'--workspace_format','COLMAP','--input_type','geometric','--output_path',cloud)
        cmd('poisson_mesher','--input_path',cloud,'--output_path',mesh)
        pc=trimesh.load(cloud,process=False);m=trimesh.load(mesh,force='mesh',process=False)
        if not len(pc.vertices) or not len(m.faces) or not np.isfinite(pc.vertices).all() or not np.isfinite(m.vertices).all():raise RuntimeError('Geometria densa inválida')
        m.export(out/'model.glb');report.update(status='complete',dense_points=len(pc.vertices),triangles=len(m.faces),outputs={str(p.relative_to(out)):sha(p) for p in (cloud,mesh,out/'model.glb')});return report
    except Exception as e:report.update(status='failed',error=str(e));raise
    finally:report['elapsed_seconds']=time.monotonic()-start;jsonwrite(out/'manifest.json',report)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('images');p.add_argument('--out',required=True);p.add_argument('--exe',default='colmap');p.add_argument('--max-size',type=int,default=1600);p.add_argument('--timeout',type=int,default=7200);a=p.parse_args();print(json.dumps(run(a.images,a.out,a.exe,a.max_size,a.timeout),indent=2))
