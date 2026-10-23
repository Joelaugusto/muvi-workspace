#!/usr/bin/env python3
"""Configure SMTP e recuperação no realm existente, apenas quando explicitamente executado."""
import json
import os
from pathlib import Path
import sys
import urllib.request
import urllib.parse
import urllib.error

def main():
    root=Path(__file__).resolve().parent.parent
    values={}
    if (root/'.env').exists():
        for raw in (root/'.env').read_text().splitlines():
            if raw.strip() and not raw.lstrip().startswith('#') and '=' in raw:
                k,v=raw.strip().split('=',1);values[k]=v.strip().strip('\"\'')
    values.update(os.environ)
    def get(k,default=''): return values.get(k,default)
    if get('MUVI_EMAIL_ENABLED','false').lower()!='true':
        sys.exit('Active MUVI_EMAIL_ENABLED e configure SMTP antes de executar este script.')
    if not get('MUVI_SMTP_HOST') or not get('MUVI_EMAIL_FROM') or not get('KEYCLOAK_ADMIN_PASSWORD'):
        sys.exit('Configure SMTP, remetente e credencial administrativa local no ambiente do servidor.')
    base=get('MUVI_KEYCLOAK_ADMIN_URL','http://localhost:8081').rstrip('/')
    url=urllib.parse.urlparse(base)
    if url.scheme!='https' and url.hostname not in ('localhost','127.0.0.1'):
        sys.exit('A administração remota do Keycloak exige HTTPS.')
    if get('MUVI_SMTP_STARTTLS','true')!='true' and get('MUVI_SMTP_SSL','false')!='true' and get('MUVI_INTEGRATIONS_ALLOW_HTTP','false')!='true':
        sys.exit('Configure TLS no SMTP.')
    body=urllib.parse.urlencode({'client_id':'admin-cli','grant_type':'password','username':get('KEYCLOAK_ADMIN_USERNAME','admin'),'password':get('KEYCLOAK_ADMIN_PASSWORD')}).encode()
    with urllib.request.urlopen(urllib.request.Request(base+'/realms/master/protocol/openid-connect/token',data=body),timeout=15) as r: token=json.load(r)['access_token']
    headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
    smtp={'host':get('MUVI_SMTP_HOST'),'port':get('MUVI_SMTP_PORT','587'),'from':get('MUVI_EMAIL_FROM'),'auth':get('MUVI_SMTP_AUTH','true'),'starttls':get('MUVI_SMTP_STARTTLS','true'),'ssl':get('MUVI_SMTP_SSL','false'),'user':get('MUVI_SMTP_USERNAME'),'password':get('MUVI_SMTP_PASSWORD')}
    changes={'smtpServer':smtp,'resetPasswordAllowed':get('MUVI_KEYCLOAK_RESET_PASSWORD','false').lower()=='true'}
    endpoint=base+'/admin/realms/'+urllib.parse.quote(get('MUVI_SELLER_REALM','muvi'),safe='')
    with urllib.request.urlopen(urllib.request.Request(endpoint,method='PUT',data=json.dumps(changes).encode(),headers=headers),timeout=15) as r:
        if r.status!=204:sys.exit('O Keycloak não confirmou a configuração.')
    print('SMTP e opção de recuperação configurados no realm existente. Valide a entrega com uma conta de teste.')
if __name__=='__main__':
    try:main()
    except urllib.error.HTTPError as e:sys.exit(f'Configuração não concluída: HTTP {e.code}.')
    except (urllib.error.URLError,TimeoutError):sys.exit('Não foi possível contactar o Keycloak.')
