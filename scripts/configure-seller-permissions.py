#!/usr/bin/env python3
"""Aplica as permissões mínimas da activação de vendedores (map-roles do papel vendedor).

Usado pelo Terraform (infra/terraform/keycloak). Idempotente; não escreve ficheiros nem imprime segredos.
Variáveis: KEYCLOAK_URL, KEYCLOAK_REALM, SELLER_ONBOARDING_ID e KEYCLOAK_ADMIN_CLIENT
com KEYCLOAK_ADMIN_SECRET (client_credentials) ou KEYCLOAK_ADMIN_USER/KEYCLOAK_ADMIN_PASS.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


def main():
    env = os.environ
    base = env["KEYCLOAK_URL"].rstrip("/")
    if not base.startswith("https://") and urllib.parse.urlsplit(base).hostname not in ("localhost", "127.0.0.1", "::1"):
        raise SystemExit("Use HTTPS para administrar um Keycloak remoto.")
    realm = urllib.parse.quote(env.get("KEYCLOAK_REALM", "muvi"), safe="")
    client_id = env.get("SELLER_ONBOARDING_ID", "muvi-seller-onboarding")
    form = {"client_id": env.get("KEYCLOAK_ADMIN_CLIENT", "admin-cli")}
    if env.get("KEYCLOAK_ADMIN_SECRET"):
        form.update(grant_type="client_credentials", client_secret=env["KEYCLOAK_ADMIN_SECRET"])
    elif env.get("KEYCLOAK_ADMIN_PASS"):
        form.update(grant_type="password", username=env.get("KEYCLOAK_ADMIN_USER", "admin"), password=env["KEYCLOAK_ADMIN_PASS"])
    else:
        raise SystemExit("Indique a credencial de administração do Keycloak.")
    with urllib.request.urlopen(urllib.request.Request(
        base + "/realms/master/protocol/openid-connect/token", data=urllib.parse.urlencode(form).encode()
    ), timeout=15) as response:
        token = json.load(response)["access_token"]

    def api(path, method="GET", data=None):
        request = urllib.request.Request(
            base + "/admin/realms/" + realm + path, method=method,
            data=None if data is None else json.dumps(data).encode(),
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=15) as response:
            raw = response.read()
            return json.loads(raw) if raw else None

    clients = api("/clients?" + urllib.parse.urlencode({"clientId": client_id}))
    if not clients:
        raise SystemExit("Cliente não encontrado: " + client_id)
    client = clients[0]
    if client.get("publicClient") or not client.get("serviceAccountsEnabled") or client.get("standardFlowEnabled") or client.get("directAccessGrantsEnabled"):
        raise SystemExit("O cliente existente não corresponde à conta de serviço esperada.")
    service = api("/clients/" + client["id"] + "/service-account-user")
    # Nunca atribua manage-users ou realm-admin: apenas mapear o papel vendedor.
    # Preserve as restantes definições do realm: o PUT inclui só o campo necessário.
    api("", "PUT", {"adminPermissionsEnabled": True})
    admin = api("/clients?clientId=admin-permissions")[0]
    authz = "/clients/" + admin["id"] + "/authz/resource-server"
    policy_name = "muvi-seller-onboarding-service"
    policies = [p for p in api(authz + "/policy?name=" + policy_name) if p["name"] == policy_name]
    policy = {"name": policy_name, "logic": "POSITIVE", "users": [service["id"]]}
    if policies:
        policy["id"] = policies[0]["id"]
        api(authz + "/policy/user/" + policy["id"], "PUT", policy)
    else:
        api(authz + "/policy/user", "POST", policy)
    role = api("/roles/vendedor")
    for permission in [
        {"name": "muvi-seller-map-users", "resourceType": "Users", "scopes": ["map-roles"], "policies": [policy_name]},
        {"name": "muvi-seller-map-role", "resourceType": "Roles", "resources": [role["id"]], "scopes": ["map-role"], "policies": [policy_name]},
    ]:
        found = api(authz + "/permission/scope?name=" + urllib.parse.quote(permission["name"]))
        exact = next((item for item in found if item["name"] == permission["name"]), None)
        if exact:
            permission["id"] = exact["id"]
            api(authz + "/permission/scope/" + exact["id"], "PUT", permission)
        else:
            api(authz + "/permission/scope", "POST", permission)
    print("Permissões mínimas de activação de vendedores aplicadas.")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as error:
        sys.exit(f"Não foi possível aplicar as permissões: HTTP {error.code}.")
    except urllib.error.URLError:
        sys.exit("Não foi possível contactar o Keycloak.")
