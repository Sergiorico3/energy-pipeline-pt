"""
DAG principal do pipeline de energia.

Fluxo:
1. Extrai dados da API do REN (produção por fonte)
2. Carrega para camada raw no DuckDB
3. Trigger das transformações dbt (próxima fase)
"""

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta
import sys
import os

# Garante que o módulo de ingestão é encontrado
sys.path.insert(0, "/opt/airflow")

default_args = {
    "owner": "sergio",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="energy_pipeline_pt",
    description="Pipeline diário de produção de energia em Portugal (REN)",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule_interval="0 6 * * *",
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,
    tags=["energy", "ren", "portugal"],
) as dag:

    def ingest_ren_data(**context):
        """Extrai dados do REN e carrega para raw."""
        from ingestion.ren_client import run_ingestion
        inserted = run_ingestion(days_back=1)
        print(f"Ingestão concluída: {inserted} registos inseridos")
        return inserted

    task_ingest = PythonOperator(
        task_id="ingest_ren_data",
        python_callable=ingest_ren_data,
    )

    # Placeholder para dbt - será expandido na Fase 4
    task_dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            "dbt run "
            "--project-dir /opt/airflow/dbt/energy "
            "--profiles-dir /opt/airflow/dbt/energy"
        ),
    )
    
    task_dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            "dbt test "
            "--project-dir /opt/airflow/dbt/energy "
            "--profiles-dir /opt/airflow/dbt/energy"
        ),
    )
    
    task_ingest >> task_dbt_run >> task_dbt_test
