# dados/raw

Arquivos brutos, exatamente como baixados das fontes. Não são versionados (ver `.gitignore`).

Estrutura esperada:

```
dados/raw/enem/MICRODADOS_ENEM_<ano>.csv              # gerado por etl/baixar_microdados.py
dados/raw/censo/microdados_ed_basica_<ano>.csv        # gerado por etl/baixar_microdados.py
dados/raw/<base>/dicionarios/<ano>/                   # dicionários de dados do INEP
dados/raw/manifesto_downloads.csv                     # URL, tamanho e SHA-256 de cada download
dados/raw/ibge/pib_<tabela>_<ano>.json                # gerado por etl/extrair_pib_municipal.py
dados/raw/ibge/ipca_<ano>.json                        # gerado por etl/extrair_pib_municipal.py
dados/raw/ibge/pop_<tabela>_<ano>.json                # gerado por etl/extrair_pib_municipal.py
```
