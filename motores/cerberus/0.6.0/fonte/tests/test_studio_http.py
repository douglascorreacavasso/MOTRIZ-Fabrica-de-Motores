import subprocess,sys,json,urllib.request,urllib.error
from pathlib import Path
from cerberus.core import dump,load

def test_local_auth_and_legacy_migration(tmp_path):
    home=tmp_path/'data'; home.mkdir(); old={'7':{'values':['old']},'10':{'values':['legacy security plan']},'6':{'values':['keep']}}; dump(home/'studio-plans.json',old)
    proc=subprocess.Popen([sys.executable,'-m','cerberus.studio','--home',str(home),'--no-browser'],stdout=subprocess.PIPE,text=True)
    try:
        base,token=proc.stdout.readline().strip().split('#')
        def get(path,headers={}):
            try:
                with urllib.request.urlopen(urllib.request.Request(base.rstrip('/')+path,headers=headers),timeout=5) as r: return r.status,json.loads(r.read())
            except urllib.error.HTTPError as e: return e.code,None
        assert get('/api/banks')[0]==404
        assert get('/api/banks',{'X-Cerberus-Token':token,'Host':'example.invalid'})[0]==403
        assert get('/api/banks',{'X-Cerberus-Token':token,'Origin':'https://example.invalid'})[0]==404
        status,banks=get('/api/banks',{'X-Cerberus-Token':token}); assert status==200 and len(banks)==26
        assert get('/api/plans',{'X-Cerberus-Token':token})[1]=={'6':old['6']}
        assert load(home/'studio-plans.json')==old
    finally: proc.terminate(); proc.wait(timeout=5)
