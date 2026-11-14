#!/usr/bin/env python3
"""Prepara o mapa de Moçambique para o OSRM (perfil carro, algoritmo MLD).

Descarrega o extracto do OpenStreetMap da Geofabrik, confirma o MD5 publicado e
prepara os ficheiros numa pasta nova; só no fim substitui a pasta de destino,
para o servidor em execução nunca ler ficheiros a meio. Reinicie o serviço
`osrm` depois de terminar. Dados © contribuidores do OpenStreetMap (ODbL).
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

SOURCE = "https://download.geofabrik.de/africa/mozambique-latest.osm.pbf"
IMAGE = "ghcr.io/project-osrm/osrm-backend:v5.27.1"


def download(url: str, target: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "muvi-osrm-prepare"})
    with urllib.request.urlopen(request, timeout=120) as response, target.open("wb") as out:
        shutil.copyfileobj(response, out, length=1 << 20)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=root / "var" / "osrm")
    parser.add_argument("--image", default=IMAGE)
    args = parser.parse_args()
    output = args.output.resolve()
    work = output.with_name(output.name + ".next")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    pbf = work / "mozambique-latest.osm.pbf"
    print("A descarregar o extracto de Moçambique da Geofabrik…")
    download(SOURCE, pbf)
    md5 = work / "mozambique-latest.osm.pbf.md5"
    download(SOURCE + ".md5", md5)
    expected = md5.read_text().split()[0]
    actual = hashlib.md5(pbf.read_bytes()).hexdigest()
    if actual != expected:
        shutil.rmtree(work, ignore_errors=True)
        raise SystemExit("O MD5 do extracto não confere. Tente novamente.")
    docker = ["docker", "run", "--rm", "-v", f"{work}:/data", args.image]
    for step in (
        ["osrm-extract", "-p", "/opt/car.lua", "/data/mozambique-latest.osm.pbf"],
        ["osrm-partition", "/data/mozambique-latest.osrm"],
        ["osrm-customize", "/data/mozambique-latest.osrm"],
    ):
        print("A executar", step[0], "…")
        subprocess.run(docker + step, check=True)
    pbf.unlink()
    previous = output.with_name(output.name + ".previous")
    shutil.rmtree(previous, ignore_errors=True)
    if output.exists():
        output.rename(previous)
    work.rename(output)
    shutil.rmtree(previous, ignore_errors=True)
    print(f"Mapa preparado em {output}. Reinicie o serviço osrm.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
