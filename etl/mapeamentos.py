"""
Mapeamentos usados pelo ETL: nomes de colunas por ano e rótulos dos códigos.

Os layouts dos microdados mudam ao longo dos anos. Cada coluna "canônica" usada
pelo ETL tem uma lista de nomes possíveis; o primeiro que existir no arquivo é
usado. Se um ano usar um nome que não está aqui, o ETL para e diz qual coluna
faltou: basta acrescentar o nome na lista correspondente.
"""

# --------------------------------------------------------------------------- #
# Colunas dos microdados
# --------------------------------------------------------------------------- #
# (nome canônico, [nomes possíveis no arquivo], obrigatória?)
COLUNAS_ENEM = [
    ("nu_inscricao",     ["NU_INSCRICAO"], True),
    ("st_conclusao",     ["TP_ST_CONCLUSAO", "ST_CONCLUSAO"], True),
    ("co_municipio_esc", ["CO_MUNICIPIO_ESC", "COD_MUNICIPIO_ESC"], True),
    ("tp_dependencia",   ["TP_DEPENDENCIA_ADM_ESC", "ID_DEPENDENCIA_ADM_ESC"], True),
    ("tp_localizacao",   ["TP_LOCALIZACAO_ESC", "ID_LOCALIZACAO_ESC"], True),
    ("presenca_cn",      ["TP_PRESENCA_CN", "IN_PRESENCA_CN"], True),
    ("presenca_ch",      ["TP_PRESENCA_CH", "IN_PRESENCA_CH"], True),
    ("presenca_lc",      ["TP_PRESENCA_LC", "IN_PRESENCA_LC"], True),
    ("presenca_mt",      ["TP_PRESENCA_MT", "IN_PRESENCA_MT"], True),
    ("nota_cn",          ["NU_NOTA_CN", "NU_NT_CN"], True),
    ("nota_ch",          ["NU_NOTA_CH", "NU_NT_CH"], True),
    ("nota_lc",          ["NU_NOTA_LC", "NU_NT_LC"], True),
    ("nota_mt",          ["NU_NOTA_MT", "NU_NT_MT"], True),
    ("nota_redacao",     ["NU_NOTA_REDACAO"], True),
    ("sexo",             ["TP_SEXO"], False),
    ("cor_raca",         ["TP_COR_RACA"], False),
    ("faixa_etaria",     ["TP_FAIXA_ETARIA"], False),
    ("idade",            ["NU_IDADE", "IDADE"], False),  # usada só se não houver TP_FAIXA_ETARIA
    ("escolaridade_pai", ["Q001"], False),
    ("escolaridade_mae", ["Q002"], False),
    ("faixa_renda",      ["Q006"], False),
]

COLUNAS_CENSO = [
    ("co_entidade",      ["CO_ENTIDADE"], True),
    ("co_municipio",     ["CO_MUNICIPIO"], True),
    ("tp_dependencia",   ["TP_DEPENDENCIA"], True),
    ("tp_localizacao",   ["TP_LOCALIZACAO"], True),
    ("tp_situacao",      ["TP_SITUACAO_FUNCIONAMENTO"], True),
    ("in_med",           ["IN_MED"], False),  # sem IN_MED, usa QT_MAT_MED > 0,
    ("in_biblioteca",    ["IN_BIBLIOTECA"], True),
    ("in_lab_informatica", ["IN_LABORATORIO_INFORMATICA"], True),
    ("in_lab_ciencias",  ["IN_LABORATORIO_CIENCIAS"], True),
    ("in_quadra",        ["IN_QUADRA_ESPORTES"], True),
    ("in_internet",      ["IN_INTERNET"], True),
    ("qt_mat_med",       ["QT_MAT_MED"], False),
    ("qt_doc_med",       ["QT_DOC_MED"], False),
]

# Valores esperados das perguntas do questionário; fora disso o ETL avisa,
# pois pode indicar que a numeração das perguntas mudou naquele ano.
DOMINIO_QUESTIONARIO = {
    "escolaridade_pai": set("ABCDEFGH"),
    "escolaridade_mae": set("ABCDEFGH"),
    "faixa_renda": set("ABCDEFGHIJKLMNOPQ"),
}

# --------------------------------------------------------------------------- #
# Rótulos
# --------------------------------------------------------------------------- #
NAO_INFORMADO = "Não informado"

SEXO = {"M": "Masculino", "F": "Feminino"}

COR_RACA = {
    "0": "Não declarado", "1": "Branca", "2": "Preta", "3": "Parda",
    "4": "Amarela", "5": "Indígena", "6": "Não dispõe da informação",
}

FAIXA_ETARIA = {
    "1": "Menor de 17 anos", "2": "17 anos", "3": "18 anos", "4": "19 anos",
    "5": "20 anos", "6": "21 anos", "7": "22 anos", "8": "23 anos", "9": "24 anos",
    "10": "25 anos", "11": "26 a 30 anos", "12": "31 a 35 anos", "13": "36 a 40 anos",
    "14": "41 a 45 anos", "15": "46 a 50 anos", "16": "51 a 55 anos",
    "17": "56 a 60 anos", "18": "61 a 65 anos", "19": "66 a 70 anos",
    "20": "Maior de 70 anos",
}

ESCOLARIDADE = {
    "A": "Nunca estudou",
    "B": "Fundamental I incompleto",
    "C": "Fundamental I completo",
    "D": "Fundamental II completo",
    "E": "Ensino médio completo",
    "F": "Superior completo",
    "G": "Pós-graduação",
    "H": "Não sabe",
}

# Q006: renda mensal da família, em salários mínimos (SM) do ano da prova
FAIXA_RENDA = {
    "A": "Nenhuma renda", "B": "Até 1 SM", "C": "1 a 1,5 SM", "D": "1,5 a 2 SM",
    "E": "2 a 2,5 SM", "F": "2,5 a 3 SM", "G": "3 a 4 SM", "H": "4 a 5 SM",
    "I": "5 a 6 SM", "J": "6 a 7 SM", "K": "7 a 8 SM", "L": "8 a 9 SM",
    "M": "9 a 10 SM", "N": "10 a 12 SM", "O": "12 a 15 SM", "P": "15 a 20 SM",
    "Q": "Mais de 20 SM",
}

DEPENDENCIA = {1: "Federal", 2: "Estadual", 3: "Municipal", 4: "Privada"}
LOCALIZACAO = {1: "Urbana", 2: "Rural"}

# Código IBGE da UF (2 primeiros dígitos do município) -> (sigla, nome, região)
UFS = {
    11: ("RO", "Rondônia", "Norte"), 12: ("AC", "Acre", "Norte"),
    13: ("AM", "Amazonas", "Norte"), 14: ("RR", "Roraima", "Norte"),
    15: ("PA", "Pará", "Norte"), 16: ("AP", "Amapá", "Norte"),
    17: ("TO", "Tocantins", "Norte"),
    21: ("MA", "Maranhão", "Nordeste"), 22: ("PI", "Piauí", "Nordeste"),
    23: ("CE", "Ceará", "Nordeste"), 24: ("RN", "Rio Grande do Norte", "Nordeste"),
    25: ("PB", "Paraíba", "Nordeste"), 26: ("PE", "Pernambuco", "Nordeste"),
    27: ("AL", "Alagoas", "Nordeste"), 28: ("SE", "Sergipe", "Nordeste"),
    29: ("BA", "Bahia", "Nordeste"),
    31: ("MG", "Minas Gerais", "Sudeste"), 32: ("ES", "Espírito Santo", "Sudeste"),
    33: ("RJ", "Rio de Janeiro", "Sudeste"), 35: ("SP", "São Paulo", "Sudeste"),
    41: ("PR", "Paraná", "Sul"), 42: ("SC", "Santa Catarina", "Sul"),
    43: ("RS", "Rio Grande do Sul", "Sul"),
    50: ("MS", "Mato Grosso do Sul", "Centro-Oeste"), 51: ("MT", "Mato Grosso", "Centro-Oeste"),
    52: ("GO", "Goiás", "Centro-Oeste"), 53: ("DF", "Distrito Federal", "Centro-Oeste"),
}


def periodo(ano: int) -> str:
    if ano <= 2019:
        return "Pré-pandemia"
    if ano <= 2021:
        return "Pandemia"
    return "Pós-pandemia"

