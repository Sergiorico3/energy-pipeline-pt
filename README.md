# 🇵🇹 Portuguese Energy Pipeline

Pipeline de dados que extrai, transforma e visualiza a produção de energia elétrica em Portugal, usando dados públicos do REN (Redes Energéticas Nacionais).

## Arquitetura

```
REN API → Python (ingestão) → DuckDB (raw) → dbt (transformações) → Streamlit (dashboard)
                ↓
           Apache Airflow (orquestração)
```

## Stack

| Camada | Tecnologia |
|---|---|
| Ingestão | Python + Requests |
| Orquestração | Apache Airflow |
| Data Warehouse | DuckDB |
| Transformações | dbt |
| Dashboard | Streamlit |
| Infraestrutura | Docker |

## Estrutura do Projeto

```
energy-pipeline-pt/
├── dags/                   # DAGs do Airflow
├── ingestion/              # Scripts de extração REN
├── dbt/                    # Projeto dbt
│   └── models/
│       ├── staging/        # Limpeza e tipagem
│       └── marts/          # Agregações para consumo
├── dashboard/              # App Streamlit
├── data/                   # DuckDB local (não versionado)
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Setup

### Pré-requisitos
- Docker Desktop instalado e em execução
- Git

### Passos

1. **Clonar o repositório**
```bash
git clone https://github.com/teu-username/energy-pipeline-pt.git
cd energy-pipeline-pt
```

2. **Iniciar o Airflow**
```bash
docker-compose up airflow-init
docker-compose up -d
```

3. **Aceder ao Airflow UI**

Abre http://localhost:8080 no browser.
- Username: `admin`
- Password: `admin`

4. **Ativar o DAG**

Na UI do Airflow, ativa o DAG `energy_pipeline_pt` e corre manualmente para testar.

5. **Instalar dependências locais** (para dashboard e dbt)
```bash
pip install -r requirements.txt
```

## Fases de Desenvolvimento

- [x] Fase 1 — Setup e infraestrutura
- [x] Fase 2 — Ingestão REN API → DuckDB raw
- [x] Fase 3 — Orquestração com Airflow
- [ ] Fase 4 — Transformações com dbt
- [ ] Fase 5 — Dashboard Streamlit
- [ ] Fase 6 — CI/CD com GitHub Actions

## Fonte de Dados

[REN Datahub](https://datahub.ren.pt) — dados públicos de produção de energia elétrica em Portugal, disponíveis gratuitamente.

## Decisões Técnicas

**DuckDB em vez de PostgreSQL ou BigQuery**: para um projeto local sem custos de infraestrutura, o DuckDB oferece performance analítica excelente e zero configuração. A migração para BigQuery (free tier) é simples via dbt.

**LocalExecutor no Airflow**: suficiente para um pipeline diário com poucos tasks. Simplifica o setup sem Redis/Celery.

**dbt para transformações**: separa claramente a camada raw dos modelos analíticos, com testes e documentação integrados.
