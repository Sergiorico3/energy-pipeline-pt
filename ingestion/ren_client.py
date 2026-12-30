"""
Cliente para a API pública do REN Datahub.
Extrai dados de produção de energia elétrica em Portugal.
API: https://servicebus.ren.pt/datahubapi/electricity/ElectricityProductionBreakdownDaily
"""

import requests
import duckdb
import pandas as pd
from datetime import datetime, timedelta
import os
import logging

logger = logging.getLogger(__name__)

REN_API_URL = "https://servicebus.ren.pt/datahubapi/electricity/ElectricityProductionBreakdownDaily"
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "energy.duckdb")


def fetch_production_data(date: str):
    """Extrai o JSON do REN para uma data (YYYY-MM-DD)."""
    params = {"culture": "pt-PT", "date": date}
    logger.info(f"A extrair dados REN para {date}")
    response = requests.get(REN_API_URL, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    logger.info(f"Resposta recebida com {len(data.get('series', []))} séries")
    return data


def parse_response(data, date: str):
    """
    A API devolve:
      - xAxis.categories: horas ['00:00', '00:15', ...] (96 pontos)
      - series: lista de fontes, cada uma com um array 'data' de 96 valores
    Resultado: uma linha por (data, hora, fonte) com o valor em MW.
    """
    hours = data.get("xAxis", {}).get("categories", [])
    records = []
    for serie in data.get("series", []):
        name = serie.get("name")
        for i, value in enumerate(serie.get("data", [])):
            records.append({
                "date": date,
                "hour": hours[i] if i < len(hours) else None,
                "source": name,
                "value_mw": value,
            })
    logger.info(f"Parsed {len(records)} registos para {date}")
    return records



def load_to_raw(records, date: str, db_path: str = DB_PATH):
    """Carrega os registos para raw_production (idempotente por dia)."""
    if not records:
        logger.warning("Nenhum registo para carregar")
        return 0

    df = pd.DataFrame(records)
    df["ingested_at"] = datetime.utcnow()

    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = duckdb.connect(db_path)

    try:
        con.execute("""
            CREATE TABLE IF NOT EXISTS raw_production (
                date        DATE,
                hour        VARCHAR,
                source      VARCHAR,
                value_mw    DOUBLE,
                ingested_at TIMESTAMP
            )
        """)

        con.register("production_df", df)

        con.execute("BEGIN TRANSACTION")

        try:
            con.execute(
                "DELETE FROM raw_production WHERE date = ?",
                [date]
            )

            con.execute("""
                INSERT INTO raw_production
                    (date, hour, source, value_mw, ingested_at)
                SELECT
                    date, hour, source, value_mw, ingested_at
                FROM production_df
            """)

            con.execute("COMMIT")

        except Exception:
            con.execute("ROLLBACK")
            raise

        logger.info(f"Inseridos {len(df)} registos para {date}")
        return len(df)

    finally:
        con.close()



def run_ingestion(days_back: int = 1):
    """Extrai e carrega os últimos N dias (começando em ontem)."""
    total = 0
    for i in range(days_back):
        date = (datetime.utcnow().date() - timedelta(days=i + 1)).isoformat()
        data = fetch_production_data(date=date)
        total += load_to_raw(parse_response(data, date=date), date=date)
    return total


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Ingestão concluída: {run_ingestion(days_back=7)} registos inseridos")