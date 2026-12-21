"""Private runtime entry: accepts only request/result file paths from the parent."""
from pathlib import Path
import sys
import site
root=Path(__file__).resolve().parent.parent
# Explicit vendor search paths independent of the user/site Python installation.
sys.path.insert(0,str(root/'worker'))
site.addsitedir(str(root/'Lib'/'site-packages'))
from heureka.native_worker import main
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Uso interno: request.json result.json')
    main(sys.argv[1],sys.argv[2])
