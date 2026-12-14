#!/usr/bin/env python3
"""
Análise de entregas logísticas no BigQuery — projeto básico de estudo (Google Cloud).

Dois modos:
  --demo (padrão): simula o BigQuery localmente com sqlite3 em memória,
                    carregando o CSV de dados FICTÍCIOS. Sem conta Google,
                    sem rede, sem custo.
  Modo real:        usa a biblioteca google-cloud-bigquery com a conta
                    Google Cloud do próprio usuário.

Comandos do modo real:
  python3 app.py criar-tabela   # cria dataset + tabela com schema
  python3 app.py carregar       # carrega o CSV para a tabela
  python3 app.py consultar      # roda as consultas analíticas

Configuração do modo real (variáveis de ambiente, nunca no código):
  GCP_PROJECT_ID               id do projeto Google Cloud
  GOOGLE_APPLICATION_CREDENTIALS  caminho do JSON da service account
                                  (ou use `gcloud auth application-default login`)
  BQ_DATASET (opcional)        nome do dataset (padrão: logistica)
  BQ_TABLE   (opcional)        nome da tabela (padrão: entregas)

Os dados são FICTÍCIOS (120 entregas inventadas para estudo).
"""

import argparse
import csv
import os
import sqlite3
import sys

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "entregas.csv")

# Schema da tabela (nome, tipo BigQuery, tipo sqlite)
SCHEMA = [
    ("id_entrega", "STRING", "TEXT"),
    ("data", "DATE", "TEXT"),
    ("rota_id", "STRING", "TEXT"),
    ("cidade_destino", "STRING", "TEXT"),
    ("veiculo", "STRING", "TEXT"),
    ("peso_kg", "FLOAT64", "REAL"),
    ("distancia_km", "FLOAT64", "REAL"),
    ("custo_combustivel", "FLOAT64", "REAL"),
    ("custo_pedagio", "FLOAT64", "REAL"),
    ("custo_total", "FLOAT64", "REAL"),
    ("prazo_dias", "INT64", "INTEGER"),
    ("dias_reais", "INT64", "INTEGER"),
    ("status", "STRING", "TEXT"),
]

# Consultas analíticas. O SQL é praticamente o mesmo no BigQuery e no
# sqlite; só muda o nome da tabela. Veja consultas.sql para a versão
# comentada em BigQuery Standard SQL.
QUERIES = {
    "resumo_geral": """
        SELECT
            COUNT(*) AS total_entregas,
            ROUND(SUM(custo_total), 2) AS custo_total,
            ROUND(SUM(distancia_km), 0) AS distancia_total_km,
            ROUND(SUM(custo_total) / SUM(distancia_km), 2) AS custo_por_km,
            SUM(CASE WHEN status = 'No prazo' THEN 1 ELSE 0 END) AS no_prazo,
            ROUND(100.0 * SUM(CASE WHEN status = 'No prazo' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_no_prazo
        FROM {tabela}
    """,
    "ranking_custo_por_km": """
        SELECT
            cidade_destino,
            COUNT(*) AS entregas,
            ROUND(SUM(custo_total), 2) AS custo_total,
            ROUND(SUM(custo_total) / SUM(distancia_km), 2) AS custo_por_km
        FROM {tabela}
        GROUP BY cidade_destino
        ORDER BY custo_por_km ASC
    """,
    "ranking_atraso": """
        SELECT
            cidade_destino,
            COUNT(*) AS entregas,
            SUM(CASE WHEN status != 'No prazo' THEN 1 ELSE 0 END) AS atrasadas,
            ROUND(100.0 * SUM(CASE WHEN status != 'No prazo' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_atraso
        FROM {tabela}
        GROUP BY cidade_destino
        ORDER BY pct_atraso DESC
    """,
    "custo_por_mes": """
        SELECT
            substr(data, 1, 7) AS mes,
            COUNT(*) AS entregas,
            ROUND(SUM(custo_total), 2) AS custo_total
        FROM {tabela}
        GROUP BY mes
        ORDER BY mes
    """,
}


# ---------------------------------------------------------------- demo ----
def carregar_demo(csv_path=CSV_PATH):
    """Cria um banco sqlite em memória e carrega o CSV fictício."""
    conn = sqlite3.connect(":memory:")
    cols = ", ".join(f"{nome} {tipo_sqlite}" for nome, _, tipo_sqlite in SCHEMA)
    conn.execute(f"CREATE TABLE entregas ({cols})")
    with open(csv_path, newline="", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    placeholders = ", ".join("?" for _ in SCHEMA)
    valores = []
    for linha in linhas:
        registro = []
        for nome, _, tipo_sqlite in SCHEMA:
            valor = linha[nome]
            if tipo_sqlite == "REAL":
                valor = float(valor)
            elif tipo_sqlite == "INTEGER":
                valor = int(valor)
            registro.append(valor)
        valores.append(registro)
    conn.executemany(f"INSERT INTO entregas VALUES ({placeholders})", valores)
    conn.commit()
    return conn


def consultar_demo(conn):
    """Roda as consultas analíticas no sqlite e devolve dict de resultados."""
    resultados = {}
    for nome, sql in QUERIES.items():
        cur = conn.execute(sql.format(tabela="entregas"))
        colunas = [d[0] for d in cur.description]
        resultados[nome] = [dict(zip(colunas, linha)) for linha in cur.fetchall()]
    return resultados


def imprimir_resultados(resultados):
    resumo = resultados["resumo_geral"][0]
    print("=== Resumo geral (dados FICTÍCIOS) ===")
    print(f"Total de entregas : {resumo['total_entregas']}")
    print(f"Custo total       : R$ {resumo['custo_total']:,.2f}")
    print(f"Distância total   : {resumo['distancia_total_km']:,.0f} km")
    print(f"Custo por km      : R$ {resumo['custo_por_km']:.2f}")
    print(f"No prazo          : {resumo['no_prazo']} ({resumo['pct_no_prazo']}%)")

    print("\n=== Ranking de rotas por custo/km (mais barata primeiro) ===")
    for r in resultados["ranking_custo_por_km"]:
        print(f"{r['cidade_destino']:<16} {r['entregas']:>3} entregas  "
              f"R$ {r['custo_total']:>10,.2f}  R$ {r['custo_por_km']:.2f}/km")

    print("\n=== Ranking de rotas por atraso (mais atrasada primeiro) ===")
    for r in resultados["ranking_atraso"]:
        print(f"{r['cidade_destino']:<16} {r['atrasadas']:>2}/{r['entregas']} atrasadas  "
              f"({r['pct_atraso']}%)")

    print("\n=== Custo por mês ===")
    for r in resultados["custo_por_mes"]:
        print(f"{r['mes']}  {r['entregas']:>3} entregas  R$ {r['custo_total']:>10,.2f}")


def rodar_demo():
    print("Modo DEMO: simulando o BigQuery localmente (sqlite em memória).")
    print("Sem conta Google, sem rede, sem custo. Dados FICTÍCIOS.\n")
    conn = carregar_demo()
    imprimir_resultados(consultar_demo(conn))
    conn.close()


# ------------------------------------------------------------ modo real ----
def _config_real():
    projeto = os.environ.get("GCP_PROJECT_ID")
    if not projeto:
        sys.exit("Erro: defina a variável GCP_PROJECT_ID com o id do seu projeto Google Cloud.")
    dataset = os.environ.get("BQ_DATASET", "logistica")
    tabela = os.environ.get("BQ_TABLE", "entregas")
    return projeto, dataset, tabela


def _cliente_bigquery(projeto):
    try:
        from google.cloud import bigquery  # import preguiçoso: demo não precisa
    except ImportError:
        sys.exit("Erro: instale a biblioteca do modo real com: pip install -r requirements.txt")
    # Credenciais vêm de GOOGLE_APPLICATION_CREDENTIALS ou do ADC do gcloud.
    return bigquery, bigquery.Client(project=projeto)


def criar_tabela():
    projeto, dataset, tabela = _config_real()
    bigquery, client = _cliente_bigquery(projeto)
    dataset_ref = bigquery.Dataset(f"{projeto}.{dataset}")
    dataset_ref.location = "southamerica-east1"  # São Paulo
    client.create_dataset(dataset_ref, exists_ok=True)
    schema = [bigquery.SchemaField(nome, tipo) for nome, tipo, _ in SCHEMA]
    table_ref = bigquery.Table(f"{projeto}.{dataset}.{tabela}", schema=schema)
    client.create_table(table_ref, exists_ok=True)
    print(f"Dataset '{dataset}' e tabela '{tabela}' prontos no projeto {projeto}.")


def carregar():
    projeto, dataset, tabela = _config_real()
    bigquery, client = _cliente_bigquery(projeto)
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        schema=[bigquery.SchemaField(nome, tipo) for nome, tipo, _ in SCHEMA],
    )
    with open(CSV_PATH, "rb") as f:
        job = client.load_table_from_file(f, f"{projeto}.{dataset}.{tabela}", job_config=job_config)
    job.result()
    print(f"CSV fictício carregado em {projeto}.{dataset}.{tabela}.")


def consultar():
    projeto, dataset, tabela = _config_real()
    _, client = _cliente_bigquery(projeto)
    tabela_completa = f"`{projeto}.{dataset}.{tabela}`"
    resultados = {}
    for nome, sql in QUERIES.items():
        # No BigQuery, substr(data,1,7) vira FORMAT_DATE; tratamos à parte.
        consulta = sql.format(tabela=tabela_completa)
        consulta = consulta.replace("substr(data, 1, 7)", "FORMAT_DATE('%Y-%m', data)")
        linhas = client.query(consulta).result()
        resultados[nome] = [dict(linha) for linha in linhas]
    imprimir_resultados(resultados)


def main():
    parser = argparse.ArgumentParser(description="Análise de entregas logísticas no BigQuery (estudo).")
    parser.add_argument("--demo", action="store_true",
                        help="simula o BigQuery localmente (padrão, sem conta Google)")
    parser.add_argument("comando", nargs="?", choices=["criar-tabela", "carregar", "consultar"],
                        help="comando do modo real (requer conta Google Cloud própria)")
    args = parser.parse_args()

    if args.comando and not args.demo:
        {"criar-tabela": criar_tabela, "carregar": carregar, "consultar": consultar}[args.comando]()
    else:
        rodar_demo()


if __name__ == "__main__":
    main()
