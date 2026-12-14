#!/usr/bin/env python3
"""Testes automatizados do modo demo (sem conta Google, sem rede).

Confere contagens, totais e rankings contra o CSV fictício.
Uso: python3 testes.py
"""

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app

falhas = []
total = 0


def check(nome, condicao):
    global total
    total += 1
    if condicao:
        print(f"  ok  {nome}")
    else:
        print(f"FALHA {nome}")
        falhas.append(nome)


# Valores esperados calculados direto do CSV (fonte da verdade)
with open(app.CSV_PATH, newline="", encoding="utf-8") as f:
    linhas = list(csv.DictReader(f))

esperado_entregas = len(linhas)
esperado_custo = round(sum(float(l["custo_total"]) for l in linhas), 2)
esperado_km = round(sum(float(l["distancia_km"]) for l in linhas), 0)
esperado_no_prazo = sum(1 for l in linhas if l["status"] == "No prazo")
cidades = sorted({l["cidade_destino"] for l in linhas})

conn = app.carregar_demo()
res = app.consultar_demo(conn)
resumo = res["resumo_geral"][0]

check("dataset tem 120 entregas fictícias", esperado_entregas == 120)
check("total de entregas confere", resumo["total_entregas"] == esperado_entregas)
check("custo total confere", abs(resumo["custo_total"] - esperado_custo) < 0.01)
check("distância total confere", abs(resumo["distancia_total_km"] - esperado_km) < 0.01)
check("custo/km = custo total / km",
      abs(resumo["custo_por_km"] - round(esperado_custo / esperado_km, 2)) < 0.01)
check("entregas no prazo confere", resumo["no_prazo"] == esperado_no_prazo)
check("% no prazo confere",
      abs(resumo["pct_no_prazo"] - round(100.0 * esperado_no_prazo / esperado_entregas, 1)) < 0.01)

ranking_km = res["ranking_custo_por_km"]
check("ranking custo/km tem todas as cidades",
      sorted(r["cidade_destino"] for r in ranking_km) == cidades)
check("ranking custo/km em ordem crescente",
      all(ranking_km[i]["custo_por_km"] <= ranking_km[i + 1]["custo_por_km"]
          for i in range(len(ranking_km) - 1)))
check("soma das entregas por rota = total",
      sum(r["entregas"] for r in ranking_km) == esperado_entregas)
check("soma do custo por rota = custo total",
      abs(sum(r["custo_total"] for r in ranking_km) - esperado_custo) < 0.05)

ranking_atraso = res["ranking_atraso"]
check("ranking atraso em ordem decrescente",
      all(ranking_atraso[i]["pct_atraso"] >= ranking_atraso[i + 1]["pct_atraso"]
          for i in range(len(ranking_atraso) - 1)))
check("soma das atrasadas = total - no prazo",
      sum(r["atrasadas"] for r in ranking_atraso) == esperado_entregas - esperado_no_prazo)

meses = res["custo_por_mes"]
check("custo por mês cobre jan–jun/2026",
      [m["mes"] for m in meses] == [f"2026-0{i}" for i in range(1, 7)])
check("soma do custo mensal = custo total",
      abs(sum(m["custo_total"] for m in meses) - esperado_custo) < 0.05)

conn.close()
print(f"\n{total - len(falhas)}/{total} verificações passaram.")
sys.exit(1 if falhas else 0)
