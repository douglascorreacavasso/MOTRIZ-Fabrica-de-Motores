import tempfile,unittest
from pathlib import Path
from heureka.recovery import sha256
from heureka.updater import verify_installer

class UpdateTests(unittest.TestCase):
    def test_integrity_check_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.exe';p.write_bytes(b'test fixture, not executable')
            self.assertTrue(verify_installer(p,sha256(p))['verified'])
            with self.assertRaises(ValueError):verify_installer(p,'0'*64)
            with self.assertRaises(ValueError):verify_installer(p,'bad')

    def test_stage_update_and_preserve_database(self):
        import sqlite3
        from heureka.updater import stage_update
        from heureka.recovery import integrity
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); db=root/'original.sqlite'; p=root/'candidate.exe'
            with sqlite3.connect(db) as c:c.execute('CREATE TABLE test (value INTEGER)');c.execute('INSERT INTO test VALUES (42)')
            c.close(); p.write_bytes(b'fixture installer; never executed'); before=sha256(db)
            info=stage_update(db,p,sha256(p),root/'staged')
            self.assertEqual(sha256(db),before)
            self.assertEqual(sha256(info['installer']),sha256(p))
            integrity(info['snapshot']['path'])
            with self.assertRaises(FileExistsError):stage_update(db,p,sha256(p),root/'staged')
            with self.assertRaises(ValueError):stage_update(db,p,'0'*64,root/'invalid')
            self.assertFalse((root/'invalid').exists())

    def test_channel_download_and_tamper(self):
        import io,json,sqlite3,hashlib
        from heureka.updater import check_channel,download_channel,API,REPO
        blob=b'fictional installer test fixture';hashval=hashlib.sha256(blob).hexdigest()
        url=f'https://github.com/{REPO}/releases/download/v1.1.0/Instalar_Windows.exe'
        asset={'name':'Instalar_Windows.exe','browser_download_url':url,'digest':'sha256:'+hashval,'size':len(blob)}
        release={'tag_name':'v1.1.0','draft':False,'prerelease':False,'assets':[asset]}
        def opener(address):
            self.assertIn(address,[API,url])
            return io.BytesIO(json.dumps(release).encode() if address==API else blob)
        self.assertEqual(check_channel('1.0.0',opener)['state'],'disponivel')
        self.assertEqual(check_channel('1.1.0',opener)['state'],'atualizado')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/'a.sqlite'
            with sqlite3.connect(db) as c:c.execute('CREATE TABLE evidence (id INTEGER)')
            c.close()
            r=download_channel(db,p/'staged','1.0.0',opener,'1.1.0')
            self.assertEqual(sha256(r['installer']),hashval);self.assertTrue(Path(r['snapshot']['path']).exists())
            asset['digest']='sha256:'+'0'*64
            with self.assertRaises(ValueError):download_channel(db,p/'invalid','1.0.0',opener)
            self.assertFalse((p/'invalid').exists())
        asset['browser_download_url']='https://example.org/file.exe'
        with self.assertRaises(ValueError):check_channel('1.0.0',opener)
