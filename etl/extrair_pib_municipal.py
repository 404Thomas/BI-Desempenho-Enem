"""
Extração do PIB municipal (IBGE - PIB dos Municípios) e da população residente
via API SIDRA, cálculo do PIB per capita e deflação pelo IPCA, para o período de
análise do projeto de BI (2014-2023).

População:
  - Estimativas de População (tabela 6579) nos anos em que existem;
  - Censo Demográfico 2022 (tabela 4709) para 2022, quando não houver estimativa;
  - anos sem nenhuma das duas (ex.: 2023) são interpolados linearmente entre os
    anos vizinhos do mesmo município, ou repetem o ano mais próximo nas pontas.
  A coluna "fonte_populacao" registra a origem de cada valor.

Camadas geradas:
  dados/raw/ibge/pib_<tabela>_<ano>.json   -> resposta bruta da API (reprodutibilidade)
  dados/raw/ibge/ipca_<ano>.json
  dados/raw/ibge/pop_<tabela>_<ano>.json
  dados/processed/pib_municipal.csv        -> tabela tratada, pronta para o DW

Uso:
  pip install requests pandas
  python etl/extrair_pib_municipal.py
  python etl/extrair_pib_municipal.py --inicio 2014 --fim 2023 --ano-base 2023
"""

import argparse
import json
import sys
import time
import unicodedata
from pathlib import Path

import pandas as pd
import requests

API_SIDRA = "https://apisidra.ibge.gov.br/values"
API_META = "https://servicodados.ibge.gov.br/api/v3/agregados"

# Tabelas do PIB dos Municípios. A 5938 é a série principal (referência 2010).
# Se o IBGE publicar 2022-2023 em outra tabela, adicione o número aqui:
# o script consulta os períodos de cada uma e usa a primeira que tiver o ano.
TABELAS_PIB = [5938]

TABELA_IPCA = 1737  # IPCA - série histórica mensal (número-índice)

TABELA_POP_ESTIMATIVA = 6579  # Estimativas de População (população residente estimada)
TABELA_POP_CENSO = 4709       # Censo 2022 - população residente
ANO_CENSO = 2022

RAIZ = Path(__file__).resolve().parent.parent  # raiz do repositório
DIR_RAW = RAIZ / "dados" / "raw" / "ibge"
DIR_PROC = RAIZ / "dados" / "processed"


# --------------------------------------------------------------------------- #
# Utilidades de acesso à API
# --------------------------------------------------------------------------- #
def get_json(url: str, tentativas: int = 4, espera: float = 5.0):
    """GET com retentativas: a API do IBGE às vezes responde 500/timeout."""
    for i in range(1, tentativas + 1):
        try:
            resp = requests.get(url, timeout=120)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as erro:
            print(f"  [tentativa {i}/{tentativas}] falhou: {erro}")
            if i == tentativas:
                raise
            time.sleep(espera * i)


def normalizar(texto: str) -> str:
    """Minúsculas e sem acento, para buscar variáveis pelo nome."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower()


def metadados(tabela: int) -> dict:
    return get_json(f"{API_META}/{tabela}/metadados")


def periodos_disponiveis(tabela: int) -> set[int]:
    return {int(p["id"][:4]) for p in get_json(f"{API_META}/{tabela}/periodos")}


def achar_variavel(meta: dict, *termos: str, excluir: tuple = ()) -> dict | None:
    """Encontra a variável cujo nome contém todos os termos (sem depender do ID fixo)."""
    for var in meta["variaveis"]:
        nome = normalizar(var["nome"])
        if all(t in nome for t in termos) and not any(e in nome for e in excluir):
            return var
    return None


def sidra_para_df(dados: list) -> pd.DataFrame:
    """
    A API SIDRA devolve uma lista em que o 1º elemento é o cabeçalho
    (ex.: {"D1N": "Município", "D2N": "Variável", ...}). Usamos esse
    cabeçalho para renomear as colunas de forma robusta.
    """
    cabecalho, linhas = dados[0], dados[1:]
    df = pd.DataFrame(linhas)
    return df.rename(columns=cabecalho)


# --------------------------------------------------------------------------- #
# Extração
# --------------------------------------------------------------------------- #
def extrair_pib(inicio: int, fim: int) -> pd.DataFrame:
    # Descobre, para cada tabela, quais anos ela tem e quais são as variáveis
    catalogo = []
    for tab in TABELAS_PIB:
        meta = metadados(tab)
        var_pib = achar_variavel(meta, "produto interno bruto", "correntes",
                                 excluir=("per capita", "participacao"))
        var_pc = achar_variavel(meta, "per capita")
        anos = periodos_disponiveis(tab)
        print(f"Tabela {tab}: {meta['nome'][:80]}...")
        print(f"  anos disponíveis: {min(anos)}-{max(anos)}")
        print(f"  PIB: {var_pib and var_pib['id']} | PIB per capita: {var_pc and var_pc['id']}")
        if var_pib is None:
            print("  AVISO: variável de PIB não encontrada; tabela ignorada.")
            continue
        catalogo.append((tab, anos, var_pib, var_pc))

    partes, faltando = [], []
    for ano in range(inicio, fim + 1):
        fonte = next((c for c in catalogo if ano in c[1]), None)
        if fonte is None:
            faltando.append(ano)
            continue
        tab, _, var_pib, var_pc = fonte
        ids = [str(var_pib["id"])] + ([str(var_pc["id"])] if var_pc else [])

        # Um ano por requisição: a API limita o número de valores por consulta
        url = f"{API_SIDRA}/t/{tab}/n6/all/v/{','.join(ids)}/p/{ano}"
        print(f"Baixando PIB {ano} (tabela {tab})...")
        dados = get_json(url)
        (DIR_RAW / f"pib_{tab}_{ano}.json").write_text(
            json.dumps(dados, ensure_ascii=False), encoding="utf-8")

        df = sidra_para_df(dados)
        df["tabela_origem"] = tab
        partes.append(df)

    if faltando:
        print(f"\nAVISO: anos sem dados em nenhuma tabela configurada: {faltando}")
        print("Confira em https://sidra.ibge.gov.br/pesquisa/pib-munic/tabelas "
              "e adicione a tabela em TABELAS_PIB.\n")
    if not partes:
        sys.exit("Nenhum dado de PIB foi baixado.")
    return pd.concat(partes, ignore_index=True)


def extrair_ipca(inicio: int, fim: int) -> pd.Series:
    """Média anual do número-índice do IPCA (base dez/1993 = 100)."""
    meta = metadados(TABELA_IPCA)
    var = achar_variavel(meta, "numero-indice")
    if var is None:
        sys.exit("Variável 'número-índice' do IPCA não encontrada.")

    medias = {}
    for ano in range(inicio, fim + 1):
        meses = ",".join(f"{ano}{m:02d}" for m in range(1, 13))
        dados = get_json(f"{API_SIDRA}/t/{TABELA_IPCA}/n1/all/v/{var['id']}/p/{meses}")
        (DIR_RAW / f"ipca_{ano}.json").write_text(
            json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        valores = pd.to_numeric(sidra_para_df(dados)["Valor"], errors="coerce")
        medias[ano] = valores.mean()
    return pd.Series(medias, name="ipca_indice_medio")


def extrair_populacao(inicio: int, fim: int) -> pd.DataFrame:
    """
    Devolve (co_municipio, ano, populacao, fonte_populacao) para inicio..fim.
    Busca também o ano seguinte ao fim, se existir, para poder interpolar o último ano.
    """
    meta = metadados(TABELA_POP_ESTIMATIVA)
    var_est = achar_variavel(meta, "populacao residente estimada") or achar_variavel(meta, "populacao")
    if var_est is None:
        sys.exit("Variável de população estimada não encontrada na tabela 6579.")
    anos_est = periodos_disponiveis(TABELA_POP_ESTIMATIVA)
    print(f"Tabela {TABELA_POP_ESTIMATIVA}: estimativas disponíveis em "
          f"{sorted(a for a in anos_est if inicio - 1 <= a <= fim + 2)}")

    partes = []
    # Um ano antes e dois depois do período servem só de apoio à interpolação
    for ano in sorted(a for a in anos_est if inicio - 1 <= a <= fim + 2):
        print(f"Baixando população estimada {ano}...")
        dados = get_json(f"{API_SIDRA}/t/{TABELA_POP_ESTIMATIVA}/n6/all/v/{var_est['id']}/p/{ano}")
        (DIR_RAW / f"pop_{TABELA_POP_ESTIMATIVA}_{ano}.json").write_text(
            json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        df = sidra_para_df(dados)
        df["fonte_populacao"] = "estimativa"
        partes.append(df)

    if inicio <= ANO_CENSO <= fim + 2 and ANO_CENSO not in anos_est:
        meta_c = metadados(TABELA_POP_CENSO)
        var_c = achar_variavel(meta_c, "populacao residente", excluir=("densidade", "%"))
        if var_c is None:
            sys.exit(f"Variável de população não encontrada na tabela {TABELA_POP_CENSO}.")
        print(f"Baixando população do Censo {ANO_CENSO} (tabela {TABELA_POP_CENSO})...")
        dados = get_json(f"{API_SIDRA}/t/{TABELA_POP_CENSO}/n6/all/v/{var_c['id']}/p/{ANO_CENSO}")
        (DIR_RAW / f"pop_{TABELA_POP_CENSO}_{ANO_CENSO}.json").write_text(
            json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        df = sidra_para_df(dados)
        df["fonte_populacao"] = f"censo_{ANO_CENSO}"
        partes.append(df)

    if not partes:
        sys.exit("Nenhum dado de população foi baixado.")

    pop = pd.concat(partes, ignore_index=True).rename(columns={
        "Município (Código)": "co_municipio", "Ano": "ano", "Valor": "populacao"})
    pop["co_municipio"] = pop["co_municipio"].astype(int)
    pop["ano"] = pop["ano"].astype(int)
    pop["populacao"] = pd.to_numeric(pop["populacao"], errors="coerce")
    return completar_populacao(pop[["co_municipio", "ano", "populacao", "fonte_populacao"]],
                               inicio, fim)


def completar_populacao(pop: pd.DataFrame, inicio: int, fim: int) -> pd.DataFrame:
    """Preenche os anos sem dado: interpolação linear no meio, valor mais próximo nas pontas."""
    anos = sorted(set(pop["ano"]) | set(range(inicio, fim + 1)))
    largo = (pop.pivot_table(index="co_municipio", columns="ano", values="populacao", aggfunc="first")
                .reindex(columns=anos))
    fonte = (pop.pivot_table(index="co_municipio", columns="ano", values="fonte_populacao",
                             aggfunc="first")
                .reindex(index=largo.index, columns=anos))

    interp = largo.T.interpolate(method="index", limit_area="inside").T
    fonte = fonte.mask(fonte.isna() & interp.notna(), "interpolada")
    completo = interp.T.ffill().bfill().T
    fonte = fonte.mask(fonte.isna() & completo.notna(), "repetida_ano_vizinho")

    saida = (completo.round().stack().rename("populacao").reset_index()
             .merge(fonte.stack().rename("fonte_populacao").reset_index(),
                    on=["co_municipio", "ano"], how="left"))
    saida = saida[saida["ano"].between(inicio, fim)].copy()
    saida["populacao"] = saida["populacao"].astype("Int64")

    resumo = saida.groupby(["ano", "fonte_populacao"]).size().unstack(fill_value=0)
    print("Origem da população por ano:")
    print(resumo.to_string())
    return saida.reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Transformação
# --------------------------------------------------------------------------- #
def transformar(bruto: pd.DataFrame, ipca: pd.Series, populacao: pd.DataFrame,
                ano_base: int) -> pd.DataFrame:
    df = bruto.rename(columns={
        "Município (Código)": "co_municipio",
        "Município": "no_municipio",
        "Ano": "ano",
        "Variável": "variavel",
        "Valor": "valor",
    })

    # SIDRA usa símbolos para ausência: "-" (zero absoluto), "..." / "X" (não disponível / sigilo)
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df["ano"] = df["ano"].astype(int)
    df["co_municipio"] = df["co_municipio"].astype(int)

    df["variavel"] = df["variavel"].map(
        lambda v: "pib_per_capita" if "per capita" in normalizar(v) else "pib_mil_reais")

    tabela = (df.pivot_table(index=["co_municipio", "no_municipio", "ano"],
                             columns="variavel", values="valor", aggfunc="first")
                .reset_index())
    tabela.columns.name = None

    # "Alegre - ES" -> nome e UF em colunas separadas
    partes = tabela["no_municipio"].str.rsplit(" - ", n=1, expand=True)
    tabela["no_municipio"], tabela["sg_uf"] = partes[0], partes[1]

    # População e PIB per capita (R$ correntes). Se a tabela do PIB já trouxer o
    # per capita oficial, ele é mantido; senão, é calculado com a população.
    tabela = tabela.merge(populacao, on=["co_municipio", "ano"], how="left")
    calculado = tabela["pib_mil_reais"] * 1000 / tabela["populacao"].astype(float)
    if "pib_per_capita" in tabela:
        tabela["pib_per_capita"] = tabela["pib_per_capita"].fillna(calculado)
    else:
        tabela["pib_per_capita"] = calculado

    # Deflação: valores a preços constantes do ano-base
    fator = ipca[ano_base] / tabela["ano"].map(ipca)
    tabela["pib_mil_reais_real"] = tabela["pib_mil_reais"] * fator
    tabela["pib_per_capita_real"] = tabela["pib_per_capita"] * fator

    # Marca a mudança de metodologia populacional/série informada pelo IBGE
    tabela["flag_serie_revisavel"] = tabela["ano"] >= 2022

    return tabela.sort_values(["co_municipio", "ano"]).reset_index(drop=True)


def validar(df: pd.DataFrame, inicio: int, fim: int) -> None:
    print("\n=== Validação ===")
    print(f"Linhas: {len(df):,} | Municípios distintos: {df['co_municipio'].nunique():,}")
    print("Municípios por ano:")
    print(df.groupby("ano")["co_municipio"].nunique().to_string())
    nulos = df.isna().sum()
    print("Valores nulos por coluna:")
    print(nulos[nulos > 0].to_string() if nulos.any() else "  nenhum")
    duplicados = df.duplicated(["co_municipio", "ano"]).sum()
    print(f"Duplicidades (município, ano): {duplicados}")
    codigos_invalidos = (~df["co_municipio"].between(1_000_000, 5_399_999)).sum()
    print(f"Códigos IBGE fora do padrão de 7 dígitos: {codigos_invalidos}")
    anos = set(df["ano"])
    faltando = sorted(set(range(inicio, fim + 1)) - anos)
    print(f"Anos ausentes: {faltando or 'nenhum'}")
    sem_pop = df["populacao"].isna().sum()
    print(f"Municípios-ano sem população: {sem_pop}")
    pc = df["pib_per_capita_real"]
    print(f"PIB per capita real: min {pc.min():,.0f} | mediana {pc.median():,.0f} | max {pc.max():,.0f}")


# --------------------------------------------------------------------------- #
def main():
    parser = argparse.ArgumentParser(description="Extrai PIB e população municipal do IBGE (SIDRA).")
    parser.add_argument("--inicio", type=int, default=2014)
    parser.add_argument("--fim", type=int, default=2023)
    parser.add_argument("--ano-base", type=int, default=2023,
                        help="ano de referência para os valores deflacionados")
    args = parser.parse_args()

    DIR_RAW.mkdir(parents=True, exist_ok=True)
    DIR_PROC.mkdir(parents=True, exist_ok=True)

    bruto = extrair_pib(args.inicio, args.fim)
    ipca = extrair_ipca(args.inicio, args.fim)
    populacao = extrair_populacao(args.inicio, args.fim)
    tratado = transformar(bruto, ipca, populacao, args.ano_base)
    validar(tratado, args.inicio, args.fim)

    saida = DIR_PROC / "pib_municipal.csv"
    tratado.to_csv(saida, index=False, encoding="utf-8")
    print(f"\nArquivo gerado: {saida}")


if __name__ == "__main__":
    main()
