import json, threading, urllib.request
from mnemos import Engine
from mnemos.webstudio import server

def test_api(tmp_path):
    e=Engine(tmp_path/'api.sqlite')
    s=server(e)
    thread=threading.Thread(target=s.serve_forever,daemon=True)
    thread.start()
    u=f'http://127.0.0.1:{s.server_port}'
    try:
        assert b'MNEMOS' in urllib.request.urlopen(u+'/').read()
        assert b'quarantine' in urllib.request.urlopen(u+'/app.js').read()
        assert b'<svg' in urllib.request.urlopen(u+'/icon.svg').read()
        token=json.load(urllib.request.urlopen(u+'/api/session'))['token']
        def action(a,**kw):
            req=urllib.request.Request(u+'/api/action',data=json.dumps({'action':a,**kw}).encode(),headers={'X-Mnemos-Session':token,'Content-Type':'application/json'})
            return json.load(urllib.request.urlopen(req))['result']
        assert action('demo')['accepted']
        assert action('state')['events']==700
        assert action('quarantine_stage',id='q1',x={'x':.2,'z':.1},y=1,reason='review')['state']=='pending'
        assert action('quarantine_review',id='q1',approve=True,note='checked')['state']=='approved'
    finally:
        s.shutdown()
        s.server_close()
        thread.join()
