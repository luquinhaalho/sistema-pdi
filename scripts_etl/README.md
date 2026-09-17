# Scripts ETL

Os scripts antigos (`padronizador.py` e `popular.py`) **não fazem parte deste repositório**. Eles gravavam em nomes de tabela/coluna que não existem neste schema (`metas`, `pessoas`, `indicadores.responsavel`).

Um ETL novo, alinhado a `database/sql_stagio_2.sql`, será escrito do zero nesta pasta em etapa posterior.

Enquanto isso, a carga inicial de dados pode ser feita direto no MySQL ou por endpoints administrativos da API (quando existirem).
