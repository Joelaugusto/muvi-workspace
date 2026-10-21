#!/usr/bin/env python3
"""Configure a activação de vendedores com permissões limitadas no Keycloak local."""
import json
from pathlib import Path
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request


def main():
    root = Path(__file__).resolve().parent.parent
    config = root / ".env"
    values = {}
    for raw in config.read_text().splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value.strip().strip("\"'")
    base = "http://localhost:8081"
    credentials = urllib.parse.urlencode({
        "client_id": "admin-cli", "grant_type": "password",
        "username": values.get("KEYCLOAK_ADMIN_USERNAME", "admin"),
        "password": values["KEYCLOAK_ADMIN_PASSWORD"],
    }).encode()
    with urllib.request.urlopen(urllib.request.Request(base + "/realms/master/protocol/openid-connect/token", data=credentials), timeout=15) as response:
        token = json.load(response)["access_token"]

    def api(path, method="GET", data=None):
        request = urllib.request.Request(base + "/admin/realms/muvi" + path, method=method,
            data=None if data is None else json.dumps(data).encode(),
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=15) as response:
            raw = response.read()
            return json.loads(raw) if raw else None

    client_id = "muvi-seller-onboarding"
    clients = api("/clients?clientId=" + client_id)
    if not clients:
        api("/clients", "POST", {"clientId": client_id, "name": "Activação de vendedores Muvi",
            "enabled": True, "publicClient": False, "serviceAccountsEnabled": True,
            "standardFlowEnabled": False, "directAccessGrantsEnabled": False,
            "fullScopeAllowed": False, "secret": secrets.token_urlsafe(48)})
        clients = api("/clients?clientId=" + client_id)
    client = clients[0]
    if client.get("publicClient") or not client.get("serviceAccountsEnabled") or client.get("standardFlowEnabled") or client.get("directAccessGrantsEnabled"):
        raise SystemExit("O cliente existente não corresponde à conta de serviço esperada.")
    service = api("/clients/" + client["id"] + "/service-account-user")
    # Nunca atribua manage-users ou realm-admin: apenas mapear o papel vendedor.
    api("", "PUT", {"adminPermissionsEnabled": True})
    admin = api("/clients?clientId=admin-permissions")[0]
    authz = "/clients/" + admin["id"] + "/authz/resource-server"
    policy_name = "muvi-seller-onboarding-service"
    policies = api(authz + "/policy?name=" + policy_name)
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
        found = api(authz + "/permission/scope?name=" + permission["name"])
        exact = next((item for item in found if item["name"] == permission["name"]), None)
        if exact:
            permission["id"] = exact["id"]
            api(authz + "/permission/scope/" + exact["id"], "PUT", permission)
        else:
            api(authz + "/permission/scope", "POST", permission)
    secret = api("/clients/" + client["id"] + "/client-secret")["value"]
    updates = {"MUVI_SELLER_KEYCLOAK_URL": base, "MUVI_SELLER_CLIENT_ID": client_id,
        "MUVI_SELLER_CLIENT_SECRET": secret, "MUVI_SELLER_ROLE_ID": role["id"]}
    lines = config.read_text().splitlines()
    for key, value in updates.items():
        prefix = key + "="
        lines = [line for line in lines if not line.startswith(prefix)]
        lines.append(prefix + value)
    config.write_text("\n".join(lines) + "\n")
    print("Activação de vendedores configurada. Credencial guardada apenas no .env local; reinicie a API.")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as error:
        sys.exit(f"Não foi possível configurar a activação: HTTP {error.code}.")
    except urllib.error.URLError:
        sys.exit("Não foi possível contactar o Keycloak local.")
