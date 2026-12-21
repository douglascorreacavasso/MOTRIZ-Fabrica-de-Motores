"""Compile distribution on host OS; native scientific libraries remain optional."""
from pathlib import Path
import os,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--name','HEUREKA',
     '--add-data',str(ROOT/'heureka/ui')+os.pathsep+'heureka/ui',
     '--exclude-module','pysr','--exclude-module','pysindy','--exclude-module','dowhy',
     '--exclude-module','pandas','--exclude-module','scipy','--exclude-module','matplotlib',
     str(ROOT/'launcher.py')]
if os.name=='nt':cmd[4:4]=['--icon',str(ROOT/'heureka/ui/assets/icone.ico')]
subprocess.run(cmd,cwd=ROOT,check=True)
