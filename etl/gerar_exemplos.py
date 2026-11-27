"""
Gera docs/etapa2/exemplos_antes_depois.md: exemplos reais de registros antes
(microdados do INEP e resposta da API do IBGE) e depois das transformações
(linhas no DW, já com chaves substitutas e rótulos das dimensões).

Mostra, para um ano:
  - ENEM: inscritos mantidos (presente, ausente, eliminado, questionário em
    branco) e inscritos descartados pelos filtros do grão;
  - Censo Escolar: uma escola mantida e escolas descartadas;
  - PIB: o município do primeiro exemplo, da API SIDRA até a fato_municipio;
  - integração: como o mesmo aluno se liga às escolas e ao PIB do município;
  - o funil de linhas do ano, lido de meta_log_etl.

Pré-requisito: ter rodado o ETL (python etl/run_etl.py) com os dados brutos
ainda em dados/raw/.

Uso:
  python etl/gerar_exemplos.py               # último ano carregado no DW
  python etl/gerar_exemplos.py --ano 2019
"""

import argparse
import json
import sys
from pathlib import Path

import duckdb

from mapeamentos import COLUNAS_CENSO, COLUNAS_ENEM
from transformar_censo import arquivo_censo
from transformar_enem import arquivo_enem
from utils_etl import ARQ_DW, DIR_PROC, DIR_RAW, RAIZ, fmt, fonte_csv, projecao, resolver_colunas

ARQ_SAIDA = RAIZ / "docs" / "etapa2" / "exemplos_antes_depois.md"
VAZIO = "*(vazio)*"


# --------------------------------------------------------------------------- #
# Formatação
# --------------------------------------------------------------------------- #
def txt(valor) -> str:
    if valor is None:
        return VAZIO
    if isinstance(valor, float):
        return f"{valor:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return str(valor).replace("|", "\\|")


def tabela(cabecalho: list[str], linhas: list[list]) -> str:
    saida = ["| " + " | ".join(cabecalho) + " |", "|" + "---|" * len(cabecalho)]
    saida += ["| " + " | ".join(txt(v) if not isinstance(v, str) else v for v in linha) + " |"
              for linha in linhas]
    return "\n".join(saida)


def bruto(cols: dict, linha: dict, *canonicos: str) -> tuple[str, str]:
    """('NOME_REAL_1<br>NOME_REAL_2', 'valor1<br>valor2') de colunas do microdado."""
    nomes = [f"`{cols[c] or c + ' (ausente no layout)'}`" for c in canonicos]
    valores = [txt(linha.get(c)) for c in canonicos]
    return "<br>".join(nomes), "<br>".join(valores)


def uma_linha(con, sql: str, params=None) -> dict | None:
    cur = con.execute(sql, params or [])
    linha = cur.fetchone()
    if linha is None:
        return None
    return dict(zip([d[0] for d in cur.description], linha))


# --------------------------------------------------------------------------- #
# ENEM
# --------------------------------------------------------------------------- #
GRAO = "TRY_CAST(st_conclusao AS INTEGER) = 2 AND co_municipio_esc IS NOT NULL"
PRESENCAS = ["presenca_cn", "presenca_ch", "presenca_lc", "presenca_mt"]

CASOS_ENEM = [
    ("Concluinte presente nas 4 provas", f"{GRAO} AND " + " AND ".join(f"{p} = '1'" for p in PRESENCAS)),
    ("Concluinte que faltou a uma das provas", f"{GRAO} AND presenca_mt = '0' AND presenca_cn = '1'"),
    ("Concluinte eliminado em uma prova", f"{GRAO} AND '2' IN ({', '.join(PRESENCAS)})"),
    ("Concluinte com o questionário socioeconômico em branco",
     f"{GRAO} AND (faixa_renda IS NULL OR escolaridade_pai IS NULL OR escolaridade_mae IS NULL)"),
    ("Descartado: não é concluinte do ensino médio", "TRY_CAST(st_conclusao AS INTEGER) IS DISTINCT FROM 2"),
    ("Descartado: concluinte sem o município da escola",
     "TRY_CAST(st_conclusao AS INTEGER) = 2 AND co_municipio_esc IS NULL"),
]

SQL_DW_ENEM = """
SELECT f.*, l.co_municipio_ibge, l.no_municipio, l.sg_uf, l.no_regiao,
       r.dependencia_adm, r.localizacao, p.*
FROM dw.fato_desempenho_enem f
JOIN dw.dim_localidade l USING (sk_localidade)
JOIN dw.dim_rede r USING (sk_rede)
JOIN dw.dim_perfil p USING (sk_perfil)
WHERE f.sk_tempo = ? AND f.nu_inscricao = ?
"""


def exemplo_enem(cols: dict, b: dict, d: dict | None) -> str:
    """Tabela antes × depois de um inscrito."""
    if d is None:
        st = txt(b.get("st_conclusao"))
        motivo = ("TP_ST_CONCLUSAO = " + st + " (só entra 2 = concluinte no ano)"
                  if b.get("st_conclusao") != "2" else "município da escola vazio (fora do grão)")
        linhas = [[*bruto(cols, b, c)] for c in
                  ("nu_inscricao", "st_conclusao", "co_municipio_esc", "tp_dependencia", "tp_localizacao",
                   *PRESENCAS, "nota_mt")]
        return (tabela(["Coluna no microdado", "Valor bruto"], linhas)
                + f"\n\n**Resultado:** não entra no DW. Motivo: {motivo}.")

    def pres(v):
        return f"{v} ({'presente' if v == 1 else 'ausente'})"

    linhas = [
        [*bruto(cols, b, "nu_inscricao"), "`nu_inscricao` (dimensão degenerada)", d["nu_inscricao"]],
        [*bruto(cols, b, "st_conclusao"), "filtro do grão", "mantido (concluinte)"],
        [*bruto(cols, b, "co_municipio_esc"), "`sk_localidade` → `dim_localidade`",
         f"{d['sk_localidade']} → {d['no_municipio']} / {d['sg_uf']} / {d['no_regiao']}"],
        [*bruto(cols, b, "tp_dependencia", "tp_localizacao"), "`sk_rede` → `dim_rede`",
         f"{d['sk_rede']} → {d['dependencia_adm']} / {d['localizacao']}"],
    ]
    for area in ("cn", "ch", "lc", "mt"):
        linhas.append([*bruto(cols, b, f"presenca_{area}"), f"`in_presente_{area}`",
                       pres(d[f"in_presente_{area}"])])
    linhas.append(["*(derivado)*", "", "`in_presente_4_provas`", pres(d["in_presente_4_provas"])])
    for area in ("cn", "ch", "lc", "mt", "redacao"):
        linhas.append([*bruto(cols, b, f"nota_{area}"), f"`nota_{area}`", txt(d[f"nota_{area}"])])
    linhas.append(["*(derivado)*", "", "`nota_media`",
                   txt(d["nota_media"]) if d["nota_media"] is not None
                   else f"{VAZIO} (só para presentes nas 4 provas)"])
    for canon, rotulo in (("sexo", "sexo"), ("cor_raca", "cor_raca"), ("faixa_etaria", "faixa_etaria"),
                          ("faixa_renda", "faixa_renda"), ("escolaridade_pai", "escolaridade_pai"),
                          ("escolaridade_mae", "escolaridade_mae")):
        canon_bruto = canon if cols.get(canon) or canon != "faixa_etaria" else "idade"
        linhas.append([*bruto(cols, b, canon_bruto), f"`dim_perfil.{rotulo}`",
                       f"{d['cd_' + rotulo]} → {d[rotulo]}"])
    return (tabela(["Coluna no microdado", "Valor bruto", "Coluna no DW", "Valor no DW"], linhas)
            + f"\n\n**Resultado:** 1 linha na `fato_desempenho_enem` (`sk_perfil` = {d['sk_perfil']}).")


def secao_enem(con, ano: int) -> tuple[str, dict | None]:
    caminho = arquivo_enem(ano)
    fonte = fonte_csv(caminho)
    cols = resolver_colunas(con, fonte, COLUNAS_ENEM, caminho.name)
    print(f"Lendo {caminho.name}...")
    con.execute(f"CREATE OR REPLACE TEMP TABLE tmp_enem AS SELECT {projecao(cols)} FROM {fonte}")

    partes = [f"## 1. ENEM {ano}: inscritos antes e depois\n",
              f"Fonte bruta: `{caminho.relative_to(RAIZ).as_posix()}` (texto, separador `;`). "
              "Destino: `fato_desempenho_enem` com as dimensões. As notas chegam como texto e "
              "viram número; os códigos do questionário viram rótulos na `dim_perfil`.\n"]
    usados, primeiro = [], None
    for i, (titulo, condicao) in enumerate(CASOS_ENEM, 1):
        excluir = " AND nu_inscricao NOT IN ({})".format(", ".join(f"'{u}'" for u in usados)) if usados else ""
        b = uma_linha(con, f"SELECT * FROM tmp_enem WHERE {condicao}{excluir} "
                           "ORDER BY hash(nu_inscricao) LIMIT 1")
        partes.append(f"### 1.{i}. {titulo}\n")
        if b is None:
            partes.append("Nenhum caso assim neste ano.\n")
            continue
        usados.append(b["nu_inscricao"])
        d = uma_linha(con, SQL_DW_ENEM, [ano, b["nu_inscricao"]])
        if d is None and not titulo.startswith("Descartado"):
            partes.append(f"Inscrição {b['nu_inscricao']} não foi encontrada no DW: "
                          "o DW foi carregado com outros anos?\n")
            continue
        if primeiro is None and d is not None:
            primeiro = d
        partes.append(exemplo_enem(cols, b, d) + "\n")
    con.execute("DROP TABLE tmp_enem")
    return "\n".join(partes), primeiro


# --------------------------------------------------------------------------- #
# Censo Escolar
# --------------------------------------------------------------------------- #
ITENS = [("in_biblioteca", "biblioteca"), ("in_lab_informatica", "laboratório de informática"),
         ("in_lab_ciencias", "laboratório de ciências"), ("in_quadra", "quadra de esportes"),
         ("in_internet", "internet")]

SQL_DW_CENSO = """
SELECT f.*, l.no_municipio, l.sg_uf, r.dependencia_adm, r.localizacao
FROM dw.fato_infraestrutura f
JOIN dw.dim_localidade l USING (sk_localidade)
JOIN dw.dim_rede r USING (sk_rede)
WHERE f.sk_tempo = ? AND f.co_entidade = ?
"""


def secao_censo(con, ano: int) -> str:
    caminho = arquivo_censo(ano)
    fonte = fonte_csv(caminho)
    cols = resolver_colunas(con, fonte, COLUNAS_CENSO, caminho.name)
    print(f"Lendo {caminho.name}...")
    con.execute(f"CREATE OR REPLACE TEMP TABLE tmp_censo AS SELECT {projecao(cols)} FROM {fonte}")
    em = "TRY_CAST(in_med AS INTEGER) = 1" if cols["in_med"] else "TRY_CAST(qt_mat_med AS INTEGER) > 0"

    partes = [f"## 2. Censo Escolar {ano}: escolas antes e depois\n",
              f"Fonte bruta: `{caminho.relative_to(RAIZ).as_posix()}` (uma linha por escola, "
              "com centenas de colunas). Destino: `fato_infraestrutura`, só com as escolas "
              "em atividade que oferecem ensino médio e o índice de infraestrutura (`iie`).\n"]

    b = uma_linha(con, f"SELECT * FROM tmp_censo WHERE TRY_CAST(tp_situacao AS INTEGER) = 1 AND {em} "
                       "AND in_lab_ciencias = '0' ORDER BY hash(co_entidade) LIMIT 1") or \
        uma_linha(con, f"SELECT * FROM tmp_censo WHERE TRY_CAST(tp_situacao AS INTEGER) = 1 AND {em} "
                       "ORDER BY hash(co_entidade) LIMIT 1")
    partes.append("### 2.1. Escola em atividade com ensino médio\n")
    if b:
        d = uma_linha(con, SQL_DW_CENSO, [ano, int(b["co_entidade"])])
        if d is None:
            partes.append(f"Escola {b['co_entidade']} não encontrada no DW.\n")
        else:
            linhas = [
                [*bruto(cols, b, "co_entidade"), "`co_entidade` (dimensão degenerada)", str(d["co_entidade"])],
                [*bruto(cols, b, "tp_situacao", "in_med"), "filtro do grão", "mantida"],
                [*bruto(cols, b, "co_municipio"), "`sk_localidade` → `dim_localidade`",
                 f"{d['sk_localidade']} → {d['no_municipio']} / {d['sg_uf']}"],
                [*bruto(cols, b, "tp_dependencia", "tp_localizacao"), "`sk_rede` → `dim_rede`",
                 f"{d['sk_rede']} → {d['dependencia_adm']} / {d['localizacao']}"],
            ]
            for col, _ in ITENS:
                linhas.append([*bruto(cols, b, col), f"`{col}`", txt(d[col])])
            soma = sum(d[c] or 0 for c, _ in ITENS)
            linhas.append(["*(derivado)*", "", "`iie`",
                           f"{d['iie']:.2f} (média dos itens: {soma} de {len(ITENS)})".replace(".", ",")
                           if d["iie"] is not None else VAZIO])
            linhas.append([*bruto(cols, b, "qt_mat_med"), "`qt_mat_med`", txt(d["qt_mat_med"])])
            linhas.append([*bruto(cols, b, "qt_doc_med"), "`qt_doc_med`", txt(d["qt_doc_med"])])
            partes.append(tabela(["Coluna no microdado", "Valor bruto", "Coluna no DW", "Valor no DW"], linhas)
                          + "\n\n**Resultado:** 1 linha na `fato_infraestrutura`.\n")

    descartes = [
        ("Descartada: em atividade, mas sem ensino médio",
         f"TRY_CAST(tp_situacao AS INTEGER) = 1 AND NOT ({em})"),
        ("Descartada: escola paralisada ou extinta", "TRY_CAST(tp_situacao AS INTEGER) IS DISTINCT FROM 1"),
    ]
    for i, (titulo, condicao) in enumerate(descartes, 2):
        b = uma_linha(con, f"SELECT * FROM tmp_censo WHERE {condicao} ORDER BY hash(co_entidade) LIMIT 1")
        partes.append(f"### 2.{i}. {titulo}\n")
        if b is None:
            partes.append("Nenhum caso assim neste ano.\n")
            continue
        linhas = [[*bruto(cols, b, c)] for c in ("co_entidade", "tp_situacao", "in_med", "qt_mat_med")]
        partes.append(tabela(["Coluna no microdado", "Valor bruto"], linhas)
                      + "\n\n**Resultado:** não entra no DW (`TP_SITUACAO_FUNCIONAMENTO` 1 = em atividade; "
                        "`IN_MED` 1 = oferece ensino médio).\n")
    con.execute("DROP TABLE tmp_censo")
    return "\n".join(partes)


# --------------------------------------------------------------------------- #
# PIB e integração
# --------------------------------------------------------------------------- #
def linhas_sidra(padrao: str, co_municipio: int) -> list[dict]:
    """Linhas da resposta bruta da API SIDRA para um município (o 1º item é o cabeçalho)."""
    saida = []
    for arq in sorted(DIR_RAW.glob(f"ibge/{padrao}")):
        dados = json.loads(arq.read_text(encoding="utf-8"))
        cab = dados[0]
        chave_mun = next((k for k, v in cab.items() if v == "Município (Código)"), None)
        for linha in dados[1:]:
            if chave_mun and str(linha.get(chave_mun)) == str(co_municipio):
                saida.append({"arquivo": arq.name, **{cab.get(k, k): v for k, v in linha.items()}})
    return saida


def secao_pib(con, ano: int, aluno: dict | None) -> str:
    if aluno is None:
        return "## 3. PIB municipal\n\nSem exemplo do ENEM para escolher o município.\n"
    mun = aluno["co_municipio_ibge"]
    partes = [f"## 3. PIB municipal {ano}: {aluno['no_municipio']} / {aluno['sg_uf']}\n",
              "Mesmo município do exemplo 1.1, para mostrar a integração das três fontes.\n",
              "### 3.1. Antes: resposta da API SIDRA (JSON)\n"]
    brutos = linhas_sidra(f"pib_*_{ano}.json", mun) + linhas_sidra(f"pop_*_{ano}.json", mun)
    if brutos:
        partes.append(tabela(["Arquivo", "Município", "Variável", "Unidade", "Valor (texto)"],
                             [[f"`{b['arquivo']}`", b.get("Município", "?"), b.get("Variável", "?"),
                               b.get("Unidade de Medida", "?"), b.get("Valor", "?")] for b in brutos]))
        partes.append("\nO valor vem como texto, o nome do município traz a UF junto (`Nome - UF`) e "
                      "cada variável é uma linha. Símbolos do IBGE (`-`, `...`, `X`) viram nulo.\n")
    else:
        partes.append("Respostas brutas da API não encontradas em `dados/raw/ibge/` para este município.\n")

    arq_pib = (DIR_PROC / "pib_municipal.csv").as_posix()
    p = uma_linha(con, f"SELECT * FROM read_csv('{arq_pib}', header=true) "
                       "WHERE co_municipio = ? AND ano = ?", [mun, ano])
    d = uma_linha(con, """SELECT m.*, l.no_municipio, l.sg_uf, l.no_regiao FROM dw.fato_municipio m
                          JOIN dw.dim_localidade l USING (sk_localidade)
                          WHERE m.sk_tempo = ? AND l.co_municipio_ibge = ?""", [ano, mun])
    if p and d:
        fator = p["pib_mil_reais_real"] / p["pib_mil_reais"] if p["pib_mil_reais"] else None
        partes.append("### 3.2. Depois: `dados/processed/pib_municipal.csv` e `fato_municipio`\n")
        partes.append(tabela(["Atributo", "Valor", "Como foi obtido"], [
            ["`sk_localidade`", f"{d['sk_localidade']} → {d['no_municipio']} / {d['sg_uf']} / {d['no_regiao']}",
             "código IBGE ligado à `dim_localidade`; UF e região derivadas dos 2 primeiros dígitos"],
            ["`pib_mil_reais`", txt(d["pib_mil_reais"]), "texto da API convertido para número (R$ mil correntes)"],
            ["`populacao`", fmt(d["populacao"]), f"origem: `{d['fonte_populacao']}`"],
            ["fator IPCA", f"{fator:.4f}".replace(".", ",") if fator else VAZIO,
             "média anual do IPCA do ano-base ÷ média anual do IPCA do ano"],
            ["`pib_real`", txt(d["pib_real"]), "PIB × fator IPCA (R$ mil a preços do ano-base)"],
            ["`pib_per_capita_real`", txt(d["pib_per_capita_real"]), "PIB real × 1000 ÷ população (R$)"],
        ]))
        partes.append("")
    else:
        partes.append("Município não encontrado no PIB tratado ou no DW.\n")

    # Integração: o mesmo aluno ligado às escolas e ao PIB pela chave município + rede + ano
    esc = uma_linha(con, """SELECT count(*) AS n, avg(iie) AS iie FROM dw.fato_infraestrutura
                            WHERE sk_tempo = ? AND sk_localidade = ? AND sk_rede = ?""",
                    [ano, aluno["sk_localidade"], aluno["sk_rede"]])
    partes.append("## 4. Integração das três fontes\n")
    partes.append(
        f"O inscrito do exemplo 1.1 (`{aluno['nu_inscricao']}`) se liga às outras fontes pelas "
        f"chaves conformadas `sk_tempo` = {ano}, `sk_localidade` = {aluno['sk_localidade']} e "
        f"`sk_rede` = {aluno['sk_rede']}:\n")
    partes.append(tabela(["Fonte", "O que se obtém para esse inscrito"], [
        ["ENEM (`fato_desempenho_enem`)", f"nota média {txt(aluno['nota_media'])}"],
        ["Censo (`fato_infraestrutura`)",
         f"{esc['n']} escola(s) da rede {aluno['dependencia_adm']} / {aluno['localizacao']} no município, "
         f"`iie` médio {esc['iie']:.2f}".replace(".", ",") if esc and esc["n"] else "nenhuma escola dessa rede no município"],
        ["IBGE (`fato_municipio`)",
         f"PIB per capita real {txt(d['pib_per_capita_real'])}" if d else "sem PIB no ano"],
    ]))
    return "\n".join(partes) + "\n"


def secao_funil(con, ano: int) -> str:
    linhas = con.execute("""
        SELECT etapa, descricao, linhas_entrada, linhas_saida FROM dw.meta_log_etl
        WHERE ano = ? ORDER BY ordem""", [ano]).fetchall()
    corpo = [[e, desc, fmt(ent), fmt(sai),
              f"{(ent - sai) / ent:.1%}" if ent and sai is not None and e.startswith("filtro") else ""]
             for e, desc, ent, sai in linhas]
    return (f"## 5. Antes e depois em números ({ano})\n\n"
            "Lido da tabela `meta_log_etl`, que o ETL grava a cada execução.\n\n"
            + tabela(["Etapa", "Transformação", "Linhas antes", "Linhas depois", "Removidas"], corpo) + "\n")


# --------------------------------------------------------------------------- #
def main():
    p = argparse.ArgumentParser(description="Gera exemplos de dados antes e depois do ETL.")
    p.add_argument("--ano", type=int, help="ano dos exemplos (padrão: o último carregado no DW)")
    args = p.parse_args()

    if not ARQ_DW.exists():
        sys.exit(f"{ARQ_DW.relative_to(RAIZ)} não existe. Rode python etl/run_etl.py antes.")
    con = duckdb.connect()
    con.execute(f"ATTACH '{ARQ_DW.as_posix()}' AS dw (READ_ONLY)")
    ano = args.ano or con.execute("SELECT max(sk_tempo) FROM dw.dim_tempo").fetchone()[0]
    for arq in (arquivo_enem(ano), arquivo_censo(ano)):
        if not arq.exists():
            sys.exit(f"{arq.relative_to(RAIZ)} não existe: os exemplos precisam do dado bruto.")

    texto_enem, aluno = secao_enem(con, ano)
    partes = [
        f"# Exemplos de dados antes e depois das transformações ({ano})\n",
        "> Gerado por `python etl/gerar_exemplos.py --ano {0}` a partir dos microdados em "
        "`dados/raw/` e do DW em `dw/bi_enem.duckdb`. Os registros são escolhidos de forma "
        "determinística (mesma execução, mesmos exemplos). As regras aplicadas estão em "
        "[transformacoes.md](transformacoes.md).\n".format(ano),
        texto_enem,
        secao_censo(con, ano),
        secao_pib(con, ano, aluno),
        secao_funil(con, ano),
    ]
    ARQ_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    ARQ_SAIDA.write_text("\n".join(partes), encoding="utf-8")
    con.close()
    print(f"Exemplos gravados em {ARQ_SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
