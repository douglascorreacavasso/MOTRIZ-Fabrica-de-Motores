"""Explicit XYZ field mapping from a local LeRobot dataset; no hardware/training.
Only works if the selected feature is verified Cartesian XYZ in metres in PRÁXIS frame.
"""
import argparse,json,math,os
from pathlib import Path


def convert_rows(rows,field,indices):
    points=[]
    for row in rows:
        v=row[field]; p=[float(v[i]) for i in indices]
        if not all(math.isfinite(x) and abs(x)<=1.1 for x in p):raise ValueError('XYZ inválido')
        points.append(p)
        if len(points)>8:raise ValueError('Selecione até 8 amostras')
    if not points:raise ValueError('Sem amostras')
    return dict(schema='praxis.route3d.v1',waypoints=points)


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--repo-id',required=True);p.add_argument('--field',required=True);p.add_argument('--indices',nargs=3,type=int,required=True);p.add_argument('--samples',nargs='+',type=int,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--confirm-xyz-metres-praxis-frame',action='store_true');a=p.parse_args()
    if not a.confirm_xyz_metres_praxis_frame or not 1<=len(a.samples)<=8 or min(a.samples)<0 or min(a.indices)<0 or len(set(a.indices))!=3:raise ValueError('Confirme a semântica XYZ e selecione índices válidos')
    if not (a.root/'meta'/'info.json').is_file():raise ValueError('Dataset local incompleto')
    os.environ['HF_HUB_OFFLINE']='1';os.environ['HF_DATASETS_OFFLINE']='1'
    from lerobot.datasets import LeRobotDataset
    ds=LeRobotDataset(a.repo_id,root=a.root,download_videos=False)
    if max(a.samples)>=len(ds):raise ValueError('Amostra fora do dataset')
    r=convert_rows((ds[i] for i in a.samples),a.field,a.indices)
    r['provenance']=dict(dataset=a.repo_id,field=a.field,samples=a.samples,indices=a.indices)
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2)
    print(a.output)
if __name__=='__main__':main()
