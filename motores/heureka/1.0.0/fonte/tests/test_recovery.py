import tempfile,unittest
from pathlib import Path
from heureka.workspace import Workspace
from heureka.recovery import backup,restore_copy,sha256
from test_engines import symbolic_data

class RecoveryTests(unittest.TestCase):
    def test_backup_restore(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'live.sqlite';snapshot=root/'snapshot.sqlite';restored=root/'restored.sqlite'
            record=Workspace(source).run(4,symbolic_data());original=sha256(source)
            s=backup(source,snapshot);r=restore_copy(snapshot,restored,s['sha256'])
            self.assertEqual(r['sha256'],s['sha256']);self.assertEqual(sha256(source),original)
            self.assertEqual(Workspace(restored).get(record['id'])['result']['engine'],'numpy-polynomial')
            with self.assertRaises(FileExistsError):restore_copy(snapshot,restored,s['sha256'])
            with self.assertRaises(ValueError):restore_copy(snapshot,root/'invalid.sqlite','0'*64)
            self.assertFalse((root/'invalid.sqlite').exists())
            for path in (source,snapshot,restored):path.unlink()
            self.assertFalse(source.exists())
