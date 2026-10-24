#!/usr/bin/env python3
"""Verifique um backup e restaure apenas numa base nova com prefixo muvi_restore_."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from backup import config, digest, run

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backup',type=Path)
    parser.add_argument('--database',default='muvi_restore_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d_%H%M%S'))
    parser.add_argument('--drop-after-check',action='store_true')
    args=parser.parse_args();v=config();os.umask(0o077)
    if not re.fullmatch(r'muvi_restore_[a-z0-9_]{1,40}',args.database):sys.exit('A recuperação só é permitida numa nova base muvi_restore_*.')
    root=args.backup.resolve();manifest=json.loads((root/'manifest.json').read_text())
    if manifest.get('format')!=1 or root.name.endswith('.partial'):sys.exit('Formato de backup inválido ou incompleto.')
    files=manifest.get('files',{})
    if 'database.dump' not in files or not set(files).issubset({'database.dump','files.tar','keycloak-data.tar'}):sys.exit('Manifesto de backup inválido.')
    if root.stat().st_mode&0o077:sys.exit('O backup deve permanecer privado (0700).')
    for name,expected in files.items():
        path=root/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size!=expected['bytes'] or digest(path)!=expected['sha256']:sys.exit('Falha de integridade no backup.')
        if name.endswith('.tar'):
            with tarfile.open(path) as archive:
                for member in archive:
                    if member.name.startswith('/') or '..' in Path(member.name).parts:sys.exit('Arquivo contém percurso inseguro.')
    container=v.get('MUVI_BACKUP_POSTGRES_CONTAINER','muvi-local-postgres-1');user=v.get('MUVI_BACKUP_DB_USER','muvi')
    created=False;success=False
    try:
        run(['docker','exec',container,'createdb','-U',user,args.database]);created=True
        with (root/'database.dump').open('rb') as f:run(['docker','exec','-i',container,'pg_restore','-U',user,'-d',args.database,'--exit-on-error','--single-transaction','--no-owner','--no-acl'],stdin=f,stdout=subprocess.PIPE)
        query="select 'accounts',count(*) from accounts union all select 'orders',count(*) from orders union all select 'journal_lines',count(*) from journal_lines union all select 'products',count(*) from products;"
        result=run(['docker','exec',container,'psql','-U',user,'-d',args.database,'-At','-v','ON_ERROR_STOP=1','-c',query],stdout=subprocess.PIPE,text=True)
        balance=run(['docker','exec',container,'psql','-U',user,'-d',args.database,'-At','-v','ON_ERROR_STOP=1','-c',"select count(*) from (select operation_id,currency from journal_lines group by operation_id,currency having sum(case when debit then amount else -amount end)<>0) unbalanced"],stdout=subprocess.PIPE,text=True)
        if balance.stdout.strip()!='0':raise RuntimeError('Journal desequilibrado.')
        success=True;print('Recuperação verificada na base isolada '+args.database+'; journal equilibrado.\n'+result.stdout.strip())
    except Exception:sys.exit('Verificação falhou. A base original não foi alterada; a base isolada criada foi preservada para diagnóstico.')
    finally:
        if created and success and args.drop_after_check:run(['docker','exec',container,'dropdb','-U',user,args.database])
if __name__=='__main__':main()
