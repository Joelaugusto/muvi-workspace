#!/usr/bin/env python3
"""Execute a API com o .env local do workspace, sem imprimir credenciais."""
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent.parent
config = root / ".env"
if not config.exists():
    raise SystemExit("Crie .env a partir de .env.example e configure as credenciais locais.")
values = {}
for raw in config.read_text().splitlines():
    line = raw.strip()
    if line and not line.startswith("#") and "=" in line:
        key, value = line.split("=", 1)
        values[key] = value.strip().strip("\"'")
required = ("MUVI_DB_PASSWORD", "MUVI_S3_ACCESS_KEY", "MUVI_S3_SECRET_KEY")
if any(not values.get(key) for key in required):
    raise SystemExit("Configure as variáveis MUVI_DB_PASSWORD, MUVI_S3_ACCESS_KEY e MUVI_S3_SECRET_KEY.")
env = os.environ.copy()
if env.get("JAVA_HOME"):
    env["PATH"] = str(Path(env["JAVA_HOME"]) / "bin") + os.pathsep + env.get("PATH", "")
env.update({
    "SPRING_DATASOURCE_URL": "jdbc:postgresql://localhost:" + values.get("MUVI_DB_PORT", "5434") + "/muvi",
    "SPRING_DATASOURCE_USERNAME": "muvi",
    "SPRING_DATASOURCE_PASSWORD": values["MUVI_DB_PASSWORD"],
    "MUVI_FILES_STORAGE": "s3",
    "MUVI_S3_ENDPOINT": "http://localhost:9000",
    "MUVI_S3_ACCESS_KEY": values["MUVI_S3_ACCESS_KEY"],
    "MUVI_S3_SECRET_KEY": values["MUVI_S3_SECRET_KEY"],
    "MUVI_S3_CREATE_BUCKET": "true",
    "KEYCLOAK_ISSUER": "http://localhost:8081/realms/muvi",
    "KEYCLOAK_JWKS": "http://localhost:8081/realms/muvi/protocol/openid-connect/certs",
})
env["MUVI_COMMISSION_RATE"] = values.get("MUVI_COMMISSION_RATE", "0")
for key in ("MUVI_SELLER_KEYCLOAK_URL", "MUVI_SELLER_REALM", "MUVI_SELLER_CLIENT_ID", "MUVI_SELLER_CLIENT_SECRET", "MUVI_SELLER_ROLE_ID"):
    if values.get(key):
        env[key] = values[key]
wrapper = "mvnw.cmd" if os.name == "nt" else "./mvnw"
try:
    result = subprocess.run(
        [wrapper, "spring-boot:run", "-Dspring-boot.run.profiles=local"],
        cwd=root / "muvi-api", env=env, check=False,
    )
    sys.exit(result.returncode)
except KeyboardInterrupt:
    sys.exit(130)
