"""
Baixa a malha municipal do Brasil (IBGE, API de malhas v3) em GeoJSON, para os mapas por
município no Tableau. Grava dados/exports/malha_municipios.geojson.

No Tableau: adicione o GeoJSON como fonte ("Arquivo espacial") e relacione o campo
`codarea` (código IBGE de 7 dígitos) com `co_municipio_ibge` dos marts.

Uso:
  python etl/baixar_malha_municipal.py                       # qualidade mínima (arquivo leve)
  python etl/baixar_malha_municipal.py --qualidade intermediaria
"""

import argparse
import json
import sys

import requests

from utils_etl import DIR_EXPORT, RAIZ

URL = "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"


def main():
    p = argparse.ArgumentParser(description="Baixa a malha municipal do IBGE em GeoJSON.")
    p.add_argument("--qualidade", default="minima",
                   choices=["minima", "intermediaria", "maxima"],
                   help="nível de detalhe dos contornos (mínima basta para dashboards)")
    args = p.parse_args()

    params = {"formato": "application/vnd.geo+json", "qualidade": args.qualidade,
              "intrarregiao": "municipio"}
    print(f"Baixando malha municipal ({args.qualidade}) do IBGE...")
    resp = requests.get(URL, params=params, timeout=300)
    resp.raise_for_status()
    malha = resp.json()

    feicoes = malha.get("features", [])
    codigos = {str(f.get("properties", {}).get("codarea", "")) for f in feicoes}
    validos = {c for c in codigos if len(c) == 7 and c.isdigit()}
    if len(validos) < 5500:
        sys.exit(f"Malha incompleta: {len(validos)} municípios com código de 7 dígitos (esperado ~5.570).")

    DIR_EXPORT.mkdir(parents=True, exist_ok=True)
    destino = DIR_EXPORT / "malha_municipios.geojson"
    destino.write_text(json.dumps(malha), encoding="utf-8")
    tamanho = destino.stat().st_size / 1e6
    print(f"OK: {len(validos):,} municípios em {destino.relative_to(RAIZ)} ({tamanho:,.1f} MB)".replace(",", "."))


if __name__ == "__main__":
    main()
