#!/usr/bin/env python3
"""Execute a API com o .env local do workspace, sem imprimir credenciais.

Com --demonstracao usa a base de dados muvi_showcase e guarda os ficheiros em
var/demonstracao, sem tocar nos dados da base muvi.
"""
import os
from pathlib import Path
import subprocess
import sys

showcase = "--demonstracao" in sys.argv[1:]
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
    "SPRING_DATASOURCE_URL": "jdbc:postgresql://localhost:" + values.get("MUVI_DB_PORT", "5434")
        + ("/muvi_showcase" if showcase else "/muvi"),
    "SPRING_DATASOURCE_USERNAME": "muvi",
    "SPRING_DATASOURCE_PASSWORD": values["MUVI_DB_PASSWORD"],
    "SPRING_FLYWAY_OUT_OF_ORDER": values.get("MUVI_LOCAL_FLYWAY_OUT_OF_ORDER", "true"),
    # Armazenamento do .env; vazio usa o MinIO local exposto em localhost:9000.
    "MUVI_FILES_STORAGE": values.get("MUVI_FILES_STORAGE") or "s3",
    "MUVI_S3_ENDPOINT": values.get("MUVI_S3_ENDPOINT") or "http://localhost:9000",
    "MUVI_S3_ACCESS_KEY": values["MUVI_S3_ACCESS_KEY"],
    "MUVI_S3_SECRET_KEY": values["MUVI_S3_SECRET_KEY"],
    "MUVI_S3_BUCKET": values.get("MUVI_S3_BUCKET") or "muvi",
    "MUVI_S3_CREATE_BUCKET": values.get("MUVI_S3_CREATE_BUCKET") or "true",
    "KEYCLOAK_ISSUER": "http://localhost:8081/realms/muvi",
    "KEYCLOAK_JWKS": "http://localhost:8081/realms/muvi/protocol/openid-connect/certs",
})
env["MUVI_COMMISSION_RATE"] = values.get("MUVI_COMMISSION_RATE", "0")
# Links in order e-mails point to the local web app unless .env says otherwise.
env["MUVI_APP_ORIGIN"] = values.get("MUVI_APP_ORIGIN", "http://localhost:3000")
for key in ("MUVI_ROUTING_URL", "MUVI_ROUTING_MAX_OFFSET_M"):
    if values.get(key):
        env[key] = values[key]
# O arranque local respeita os mesmos parâmetros de integração do Compose.
# Os canais continuam desligados quando as variáveis não estiverem definidas.
integration_prefixes = (
    "MUVI_SELLER_", "MUVI_PAYMENT_", "MUVI_EMAIL_", "MUVI_SMS_", "MUVI_PUSH_",
    "MUVI_SMTP_", "MUVI_NOTIFICATION_", "MUVI_METRICS_", "MUVI_CLAMD_",
    "MUVI_MANAGEMENT_", "MUVI_INTEGRATIONS_", "MUVI_CHAT_",
)
for key, value in values.items():
    if key.startswith(integration_prefixes):
        env[key] = value
if showcase:
    env["MUVI_DEMO_SHOWCASE"] = str(root / "demonstracao")
    env["MUVI_FILES_STORAGE"] = "filesystem"
    env["MUVI_FILES_DIRECTORY"] = str(root / "var" / "demonstracao")
    # Vendedores e compradores inventados não devem gerar mensagens para fora.
    for channel in ("EMAIL", "SMS", "PUSH"):
        env.pop(f"MUVI_{channel}_ENABLED", None)
wrapper = "mvnw.cmd" if os.name == "nt" else "./mvnw"
try:
    result = subprocess.run(
        [wrapper, "spring-boot:run", "-Dspring-boot.run.profiles=local"],
        cwd=root / "muvi-api", env=env, check=False,
    )
    sys.exit(result.returncode)
except KeyboardInterrupt:
    sys.exit(130)
