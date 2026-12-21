"""Persistent local scheduler: recalibrate only with a changed return series."""
import json, time, uuid, hashlib, threading
from contextlib import closing
from .storage import connect
from .core import InputError, number, integer, financial, series

def set_watch(path,p):
    if not isinstance(p,dict): raise InputError('Objeto exigido')
    rid=p.get('id') or uuid.uuid4().hex
    if not isinstance(rid,str) or len(rid)!=32 or any(c not in '0123456789abcdef' for c in rid): raise InputError('ID inválido')
    r=series(p.get('returns'),'Retornos',20); financial(r)
    body={'returns':r,'limit':number(p.get('limit'),'Limite VaR',0,10),'window':integer(p.get('window',60),'Janela',20,1000),'interval':integer(p.get('interval',3600),'Intervalo segundos',1,86400)}
    if len(r)<body['window']: raise InputError('Janela maior que série')
    with closing(connect(path)) as con,con:
        con.execute('INSERT INTO watches VALUES (?,?,?,NULL,NULL) ON CONFLICT(id) DO UPDATE SET body=excluded.body,due=excluded.due',(rid,json.dumps(body),time.time()))
    return {'id':rid,**{k:v for k,v in body.items() if k!='returns'}}

def tick(path,now=None):
    now=time.time() if now is None else now
    with closing(connect(path)) as con,con:
        con.execute('BEGIN IMMEDIATE')
        rows=con.execute('SELECT id,body,last_hash,last_state FROM watches WHERE due<=? LIMIT 100',(now,)).fetchall()
        for rid,body,oldhash,oldstate in rows:
            p=json.loads(body); h=hashlib.sha256(json.dumps([p['returns'],p['window']],separators=(',',':')).encode()).hexdigest(); f=financial(p['returns'][-p['window']:]); v=f['var95_loss']; state='above' if v>p['limit'] else 'below'; events=['recalibrated' if h!=oldhash else 'no_new_data'];
            if state=='above' and oldstate!='above': events.append('threshold_alert')
            if state=='below' and oldstate=='above': events.append('threshold_recovered')
            detail={'var95':v,'es95':f['es95_loss'],'limit':p['limit'],'state':state,'series_hash':h,'window':p['window'],'n':len(p['returns'])}
            for event in events: con.execute('INSERT INTO watch_log(watch_id,created,event,body) VALUES (?,?,?,?)',(rid,now,event,json.dumps(detail)))
            con.execute('UPDATE watches SET due=?,last_hash=?,last_state=? WHERE id=?',(now+p['interval'],h,state,rid))
        return len(rows)

def status(path):
    with closing(connect(path)) as con:
        watches=[{'id':i,'due':d,'state':s,**{k:v for k,v in json.loads(b).items() if k!='returns'}} for i,b,d,s in con.execute('SELECT id,body,due,last_state FROM watches')]
        logs=[{'watch_id':i,'created':t,'event':e,**json.loads(b)} for i,t,e,b in con.execute('SELECT watch_id,created,event,body FROM watch_log ORDER BY id DESC LIMIT 100')]
    return {'watches':watches,'log':logs}

def worker(path,stop):
    while not stop.is_set():
        try: tick(path)
        except Exception as e: print('Monitor local:',type(e).__name__,flush=True)
        stop.wait(1)
