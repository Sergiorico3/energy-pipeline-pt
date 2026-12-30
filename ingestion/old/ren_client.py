import logging
import os
from datetime import datetime, timedelta, timezone

import duckdb
import pandas as pd
import requests


logger = logging.getLogger(__name__)

REN_API_URL = (
    "https://servicebus.ren.pt/datahubapi/electricity/"
    "ElectricityProductionBreakdownDaily"
)

DB_PATH = os.path.join(
    os.path.dirname(__file__),
    "..",
    "data",
    "energy.duckdb",
)


def fetch_production_data(date: str) -> dict:
    """Fetch daily electricity production data from REN."""

    params = {
        "culture": "pt-PT",
        "date": date,
    }

    logger.info("A extrair dados REN para %s", date)

    response = requests.get(
        REN_API_URL,
        params=params,
        timeout=30,
    )
    response.raise_for_status()

    data = response.json()

    logger.info(
        "Dados REN extraídos para %s: %d séries",
        date,
        len(data.get("series", [])),
    )

    return data


def transform_production_data(data: dict, date: str) -> pd.DataFrame:
    """Transform REN response into a tidy dataframe."""

    times = data["xAxis"]["categories"]
    series = data["series"]

    rows = []

    for serie in series:
        category = serie["name"]
        values = serie["data"]

        if len(values) != len(times):
            raise ValueError(
                f"Série '{category}' tem {len(values)} valores, "
                f"mas existem {len(times)} timestamps."
            )

        for time, value in zip(times, values):
            rows.append(
                {
                    "date": date,
                    "time": time,
                    "category": category,
                    "value_mw": value,
                }
            )

    df = pd.DataFrame(rows)

    df["ingested_at"] = datetime.now(timezone.utc)

    return df


def load_to_raw(
    df: pd.DataFrame,
    date: str,
    db_path: str = DB_PATH,
) -> int:
    """Load transformed data into DuckDB."""

    if df.empty:
        logger.warning("Nenhum registo para carregar para %s", date)
        return 0

    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    con = duckdb.connect(db_path)

    try:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS raw_production (
                date        DATE,
                time        VARCHAR,
                category    VARCHAR,
                value_mw    DOUBLE,
                ingested_at TIMESTAMP
            )
            """
        )

        # Torna a operação idempotente:
        # se corrermos novamente para o mesmo dia,
        # substituímos os dados anteriores.
        con.execute(
            "DELETE FROM raw_production WHERE date = ?",
            [date],
        )

        con.execute(
            """
            INSERT INTO raw_production (
                date,
                time,
                category,
                value_mw,
                ingested_at
            )
            SELECT
                date,
                time,
                category,
                value_mw,
                ingested_at
            FROM df
            """
        )

    finally:
        con.close()

    count = len(df)

    logger.info(
        "Inseridos %d registos para %s",
        count,
        date,
    )

    return count


def ingest_date(date: str) -> int:
    """Extract, transform and load one day."""

    data = fetch_production_data(date)

    df = transform_production_data(
        data=data,
        date=date,
    )

    return load_to_raw(
        df=df,
        date=date,
    )


def run_ingestion(days_back: int = 1) -> int:
    """Ingest the previous N days."""

    total = 0

    today = datetime.now(timezone.utc).date()

    for i in range(days_back):
        date = (
            today - timedelta(days=i + 1)
        ).isoformat()

        total += ingest_date(date)

    return total


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    inserted = run_ingestion(days_back=7)

    print(
        f"Ingestão concluída: "
        f"{inserted} registos inseridos"
    )