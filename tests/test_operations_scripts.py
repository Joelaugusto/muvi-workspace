"""As guardas de recuperação devem falhar antes de invocar Docker ou alterar dados."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
class RecoveryGuards(unittest.TestCase):
    def command(self,*args):
        return subprocess.run([sys.executable,str(ROOT/'scripts/restore-check.py'),*map(str,args)],capture_output=True,text=True)
    def test_rejects_live_and_invalid_names_before_reading_backup(self):
        for name in ['muvi','postgres','muvi_restore_../muvi','muvi_restore_','-f']:
            r=self.command('/nonexistent','--database='+name)
            self.assertNotEqual(r.returncode,0)
            self.assertIn('nova base muvi_restore_',r.stderr)
    def test_rejects_modified_backup_and_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'database.dump').write_bytes(b'not a database')
            manifest={'format':1,'files':{'database.dump':{'bytes':14,'sha256':'0'*64}}}
            (p/'manifest.json').write_text(json.dumps(manifest))
            r=self.command(p,'--database','muvi_restore_guard')
            self.assertNotEqual(r.returncode,0);self.assertIn('integridade',r.stderr)
            manifest['files']['../outside']={'bytes':0,'sha256':'0'*64}
            (p/'manifest.json').write_text(json.dumps(manifest))
            r=self.command(p,'--database','muvi_restore_guard')
            self.assertNotEqual(r.returncode,0);self.assertIn('Manifesto',r.stderr)
    def test_incomplete_backup_is_rejected(self):
        with tempfile.TemporaryDirectory(suffix='.partial') as tmp:
            p=Path(tmp);(p/'manifest.json').write_text(json.dumps({'format':1,'files':{}}))
            r=self.command(p,'--database','muvi_restore_guard')
            self.assertNotEqual(r.returncode,0);self.assertIn('incompleto',r.stderr)
if __name__=='__main__':unittest.main()
