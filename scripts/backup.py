#!/usr/bin/env python3
"""Backup privado via Docker. A cópia integral exige manutenção explícita e serviços parados."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parent.parent

def config():
    values={}
    if (ROOT/'.env').exists():
        for raw in (ROOT/'.env').read_text().splitlines():
            if raw.strip() and not raw.lstrip().startswith('#') and '=' in raw:
                k,v=raw.strip().split('=',1);values[k]=v.strip().strip('\"\'')
    values.update(os.environ)
    return values

def run(args, **kwargs):
    return subprocess.run(args,check=True,stderr=subprocess.PIPE,**kwargs)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope',choices=['database','full'],default='database')
    args=parser.parse_args();v=config()
    os.umask(0o077)
    container=v.get('MUVI_BACKUP_POSTGRES_CONTAINER','muvi-local-postgres-1')
    database=v.get('MUVI_BACKUP_DB','muvi');user=v.get('MUVI_BACKUP_DB_USER','muvi')
    if not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]*',database) or not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]*',user):sys.exit('Nome de base/utilizador inválido.')
    storage=v.get('MUVI_BACKUP_MINIO_CONTAINER','muvi-local-minio-1');identity=v.get('MUVI_BACKUP_KEYCLOAK_CONTAINER','muvi-local-keycloak-1')
    if args.scope=='full':
        if v.get('MUVI_BACKUP_MAINTENANCE')!='true':sys.exit('A cópia integral exige MUVI_BACKUP_MAINTENANCE=true e janela de manutenção.')
        for service in ['muvi-api-local.service','muvi-web-local.service']:
            if subprocess.run(['systemctl','--user','is-active','--quiet',service],capture_output=True).returncode==0:sys.exit('Pare os serviços da aplicação durante a cópia integral.')
        for name in [storage,identity,v.get('MUVI_BACKUP_API_CONTAINER','muvi-local-api-1'),v.get('MUVI_BACKUP_WEB_CONTAINER','muvi-local-web-1')]:
            result=subprocess.run(['docker','inspect','--format','{{.State.Running}}',name],capture_output=True,text=True)
            if result.returncode==0 and result.stdout.strip()=='true':sys.exit('A cópia integral exige aplicação, MinIO e Keycloak parados.')
    directory=Path(v.get('MUVI_BACKUP_DIR',str(ROOT/'var/backups'))).expanduser().resolve()
    directory.mkdir(parents=True,exist_ok=True,mode=0o700)
    if directory.stat().st_mode&0o077:sys.exit('O directório de backups deve ter permissões 0700.')
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    path=directory/(stamp+'.partial');path.mkdir(mode=0o700)
    try:
        with (path/'database.dump').open('xb') as f:run(['docker','exec',container,'pg_dump','-U',user,'-d',database,'--format=custom','--no-owner','--no-acl'],stdout=f)
        images={}
        if args.scope=='full':
            for name,folder,filename in [(storage,'/data/.','files.tar'),(identity,'/opt/keycloak/data/.','keycloak-data.tar')]:
                images[filename]=run(['docker','inspect','--format','{{.Config.Image}}',name],stdout=subprocess.PIPE,text=True).stdout.strip()
                with (path/filename).open('xb') as f:run(['docker','cp',name+':'+folder,'-'],stdout=f)
        manifest={'format':1,'createdAt':dt.datetime.now(dt.timezone.utc).isoformat(),'scope':args.scope,'database':database,'images':images,'files':{p.name:{'sha256':digest(p),'bytes':p.stat().st_size} for p in path.iterdir()},'secretsIncluded':False,'notes':'Database-only excludes files, identity and secrets. Full identity snapshot requires the recorded Keycloak image. Secrets must be backed up separately.'}
        (path/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        final=directory/stamp;path.rename(final)
        print('Backup concluído ('+args.scope+'): '+str(final))
    except Exception:
        sys.exit('Backup incompleto; conservado com sufixo .partial. Consulte os serviços e repita; não utilize esta cópia para recuperação.')
if __name__=='__main__':main()
