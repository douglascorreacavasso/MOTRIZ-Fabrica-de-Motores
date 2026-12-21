"""Packaged entry point. GUI is served only on loopback."""
from multiprocessing import freeze_support
import argparse,os,sys,tempfile,threading,http.client,json
from pathlib import Path

def main():
    freeze_support()
    from heureka.server import main as serve,make_server
    from heureka.workspace import Workspace
    p=argparse.ArgumentParser()
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--native-status',action='store_true')
    p.add_argument('--native-self-test',action='store_true')
    p.add_argument('--db')
    p.add_argument('--check-channel',action='store_true')
    p.add_argument('--download-update',metavar='NEW_DIRECTORY')
    p.add_argument('--no-browser',action='store_true')
    p.add_argument('--port',type=int,default=0)
    p.add_argument('--backup',metavar='NEW_SQLITE')
    p.add_argument('--stage-update',nargs=3,metavar=('INSTALLER_EXE','SHA256','NEW_DIRECTORY'))
    p.add_argument('--verify-update',nargs=2,metavar=('INSTALLER_EXE','SHA256'))
    p.add_argument('--restore-copy',nargs=3,metavar=('SNAPSHOT','NEW_SQLITE','SHA256'))
    args=p.parse_args()
    default=Path(os.environ.get('LOCALAPPDATA',Path.home()/'.local'/'share'))/'HEUREKA'/'heureka.sqlite'
    db=Path(args.db) if args.db else default
    db.parent.mkdir(parents=True,exist_ok=True)
    if args.check_channel or args.download_update:
        from heureka.updater import check_channel,download_channel
        print(json.dumps(download_channel(db,args.download_update) if args.download_update else check_channel(),ensure_ascii=False));return
    if args.native_status:
        from heureka.native_runtime import bundled_info,probe
        info=bundled_info()
        if info is None:raise SystemExit('Runtime privado não instalado')
        print(json.dumps({'manifest':info,'probe':probe()},ensure_ascii=False));return
    if args.native_self_test:
        from heureka.native_selftest import run
        print(json.dumps(run(),ensure_ascii=False));return
    if args.stage_update:
        from heureka.updater import stage_update
        print(json.dumps(stage_update(db,*args.stage_update),ensure_ascii=False));return
    if args.verify_update:
        from heureka.updater import verify_installer
        print(json.dumps(verify_installer(*args.verify_update),ensure_ascii=False));return
    if args.backup or args.restore_copy:
        from heureka.recovery import backup,restore_copy
        print(json.dumps(backup(db,args.backup) if args.backup else restore_copy(*args.restore_copy),ensure_ascii=False));return
    if args.self_test:
        w=Workspace(db);r=w.run(4,{'x':list(range(20)),'y':[2+3*x for x in range(20)]})
        assert r['status']=='executado' and r['result']['rmse_test']<1e-8
        with make_server(0,db) as server:
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            try:
                c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=15)
                c.request('GET','/');response=c.getresponse()
                assert response.status==200 and b'HEUREKA' in response.read()
                c.close()
            finally:server.shutdown();t.join()
        print(json.dumps({'status':'ok','db':str(db),'evidence_id':r['id'],'engine':r['result']['engine']}));return
    sys.argv=[sys.argv[0],'--db',str(db),'--port',str(args.port)]+(['--no-browser'] if args.no_browser else [])
    serve()

if __name__=='__main__':main()
