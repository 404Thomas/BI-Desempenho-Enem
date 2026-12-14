# referencias

- `modelo.png`: diagrama do modelo multidimensional do DW (esquema estrela com as fatos
  `fato_desempenho_enem`, `fato_infraestrutura` e `fato_municipio` e as dimensões conformadas).
  O site usa uma cópia em `site/img/modelo.png`; ao alterar o diagrama, atualize as duas.

Os dicionários de dados do INEP não ficam aqui: são baixados junto com os microdados por
`etl/baixar_microdados.py` e gravados em `dados/raw/<base>/dicionarios/<ano>/`.
