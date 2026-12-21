import argparse,json,os
from pathlib import Path
from . import Engine
from .demo import seed

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',default=str(Path(os.environ.get('LOCALAPPDATA',Path.home()/'.local/share'))/'MNEMOS'/'memory.sqlite')); p.add_argument('action',choices=['demo','stats','studio']); a=p.parse_args(); e=Engine(a.db)
    if a.action=='studio':
        from .webstudio import launch
        launch(e)
    else: print(json.dumps(seed(e) if a.action=='demo' else e.stats(),indent=2,ensure_ascii=False))
if __name__=='__main__': main()
