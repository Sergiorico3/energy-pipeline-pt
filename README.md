# 🇵🇹 Portuguese Energy Pipeline

Pipeline de dados que extrai, transforma, valida e visualiza a produção de energia elétrica em Portugal, usando dados públicos da REN (Redes Energéticas Nacionais). Corre localmente, com Docker Compose.

## Dashboard

![Gráfico 1 do dashboard](docs/images/dashboard-1.png)
![Gráfico 2 do dashboard](docs/images/dashboard-2.png)
![Gráfico 3 do dashboard](docs/images/dashboard-3.png)

## Arquitetura

```
REN API → Python → DuckDB (raw) → dbt (transformação e testes) → Streamlit + Plotly
             └──────── Apache Airflow ────────┘
```

| Camada | Tecnologia |
|---|---|
| Ingestão | Python (Requests, Pandas) |
| Orquestração | Apache Airflow (LocalExecutor) |
| Armazenamento | DuckDB |
| Transformação e qualidade | dbt |
| Visualização | Streamlit, Plotly |
| Infraestrutura | Docker Compose |

## Dados

Endpoint: `https://servicebus.ren.pt/datahubapi/electricity/ElectricityProductionBreakdownDaily`

Um dia normal tem 15 séries × 96 intervalos de 15 minutos = 1.440 registos. No dia em que os relógios recuam tem 100 intervalos, ou seja, 1.500 registos. A tabela de origem é `raw_production` (`date`, `interval_index`, `hour`, `source`, `value_mw`, `ingested_at`).

## Pipeline

O DAG `energy_pipeline_pt` corre diariamente às 06:00 UTC e processa o dia anterior:

```
ingest_ren_data >> dbt_run >> dbt_test
```

### Modelos dbt

| Camada | Modelo | Função |
|---|---|---|
| Staging | `stg_production` | Normaliza tipos e converte a hora para `TIME` |
| Intermediate | `int_production_classified` | Cria o timestamp, classifica as séries e marca a produção primária |
| Marts | `mart_energy_production` | Detalhe por intervalo, já classificado |
| Marts | `mart_daily_energy` | Energia diária (MWh) e percentagem renovável |

### Linhagem

![Linhagem dbt](docs/images/lineage.png)

### Classificação das séries

| Tipo | Séries |
|---|---|
| `renewable` | Hídrica, Solar, Eólica, Biomassa, Ondas |
| `fossil` | Gás Natural, Carvão |
| `other_generation` | Outra Térmica |
| `storage_discharge` | Injeção de Baterias |
| `storage_consumption` | Bombagem, Consumo Baterias |
| `consumption` | Consumo, Consumo + Armazenamento |
| `import` | Importação |
| `export` | Exportação |

### Qualidade dos dados

Testes genéricos (`not_null`, `accepted_values`) e três testes SQL próprios:

- Não há duplicados por data, `interval_index` e fonte.
- Não há fontes sem classificação.
- Não há valores de produção negativos.

## Decisões técnicas

- **DuckDB:** motor analítico embebido, sem servidor nem custos. Aceita um único processo de escrita de cada vez, por isso o DAG limita a execução a uma tarefa em simultâneo.
- **LocalExecutor:** suficiente para um DAG diário com três tarefas, sem Redis nem Celery.
- **Carga idempotente por dia:** os registos de uma data são apagados antes de serem reinseridos, por isso reprocessar não duplica dados.
- **Camadas no dbt:** separam a limpeza, as regras de negócio e as agregações.
- **Mudança da hora:** no dia em que os relógios recuam há uma hora repetida, detetada por um teste de unicidade. Cada medição é identificada por data, `interval_index` (posição do intervalo no dia) e fonte. A coluna `timestamp` é hora local e, por isso, repete-se nesse dia.
- **Energia:** `MWh = MW × 0,25`, assumindo que cada valor é a potência média do intervalo de 15 minutos.
- **Percentagem renovável:** renovável sobre a produção primária total (renovável, fóssil e outra). Exclui importação, exportação, consumo e armazenamento.

## Limitações

- A percentagem renovável é um indicador deste projeto e pode não coincidir com a metodologia oficial da REN.
- O DAG não recupera dias em falta automaticamente (`catchup=False`).
- Pensado para uso local: as credenciais são as de desenvolvimento.

## Como executar

Pré-requisitos: Docker Desktop e Git.

```bash
git clone https://github.com/sergiorico3/energy-pipeline-pt.git
cd energy-pipeline-pt
docker-compose up airflow-init
docker-compose up -d
```

Abre o Airflow em http://localhost:8080 (`admin` / `admin`), ativa o DAG `energy_pipeline_pt` e executa-o.

Para carregar os últimos 30 dias e transformar os dados:

```bash
docker-compose exec airflow-scheduler python -c "from ingestion.ren_client import run_ingestion; run_ingestion(days_back=30)"
docker-compose exec airflow-scheduler dbt run --project-dir /opt/airflow/dbt/energy --profiles-dir /opt/airflow/dbt/energy
docker-compose exec airflow-scheduler dbt test --project-dir /opt/airflow/dbt/energy --profiles-dir /opt/airflow/dbt/energy
```

Documentação dbt (http://localhost:8081):

```bash
docker-compose exec airflow-scheduler dbt docs generate --project-dir /opt/airflow/dbt/energy --profiles-dir /opt/airflow/dbt/energy
docker-compose exec airflow-scheduler dbt docs serve --project-dir /opt/airflow/dbt/energy --profiles-dir /opt/airflow/dbt/energy --port 8081
```

Dashboard: http://localhost:8501 (precisa de dados já carregados).

## Estrutura do projeto

```
energy-pipeline-pt/
├── app/app.py              # Dashboard Streamlit
├── dags/                   # DAG do Airflow
├── ingestion/              # Extração e carga dos dados da REN
├── dbt/energy/
│   ├── models/             # staging, intermediate, marts
│   └── tests/              # Testes SQL próprios
├── data/                   # DuckDB local (não versionado)
├── Dockerfile.streamlit
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Evolução possível para cloud (proposta, não implementada)

Esta secção descreve como o pipeline poderia passar para AWS.

| Componente atual | Alternativa AWS | Motivo |
|---|---|---|
| Ficheiro DuckDB (raw) | Amazon S3 em Parquet, particionado por data | Separa armazenamento e computação |
| Catálogo do DuckDB | AWS Glue Data Catalog | Metadados das tabelas sobre o S3 |
| dbt + DuckDB | dbt + Amazon Athena | Serverless, adequado a um volume pequeno |
| Ingestão local | AWS Lambda + Amazon EventBridge | Execução agendada sem servidor |
| Credenciais locais | AWS IAM | Permissões mínimas por componente |

**Alternativas consideradas**

- **Amazon Redshift** em vez de Athena: faria sentido com mais volume, mais utilizadores ou consultas frequentes. Para 1.440 registos por dia é sobredimensionado.
- **Amazon MWAA** em vez de Airflow em Docker: reduz a operação, mas tem um custo contínuo difícil de justificar para um único DAG.
- **Agendamento:** com EventBridge a disparar a Lambda, seria preciso decidir se o Airflow continua a orquestrar todo o fluxo (preferível, para haver um só ponto de controlo) ou se a ingestão fica independente.

**Pontos a resolver numa migração**

- Manter a idempotência, substituindo a partição do dia.
- Evitar muitos ficheiros pequenos no S3, que prejudicam as consultas.
- Adaptar SQL e configuração do dbt ao Athena.
- Definir alertas de orçamento antes de criar recursos.

## Fonte de dados

[REN Data Hub](https://datahub.ren.pt), dados públicos de eletricidade em Portugal.