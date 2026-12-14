-- ============================================================
-- Análise de entregas logísticas no BigQuery (projeto de estudo)
-- Dados FICTÍCIOS: 120 entregas inventadas, jan–jun/2026.
-- Troque `seu-projeto.logistica.entregas` pelo seu projeto/dataset/tabela.
-- BigQuery Standard SQL.
-- ============================================================

-- 1) Resumo geral: total de entregas, custo, custo/km e % no prazo
SELECT
  COUNT(*) AS total_entregas,
  ROUND(SUM(custo_total), 2) AS custo_total,
  ROUND(SUM(distancia_km), 0) AS distancia_total_km,
  ROUND(SUM(custo_total) / SUM(distancia_km), 2) AS custo_por_km,
  COUNTIF(status = 'No prazo') AS no_prazo,
  ROUND(100 * COUNTIF(status = 'No prazo') / COUNT(*), 1) AS pct_no_prazo
FROM `seu-projeto.logistica.entregas`;

-- 2) Ranking de rotas por custo/km (da mais barata para a mais cara)
SELECT
  cidade_destino,
  COUNT(*) AS entregas,
  ROUND(SUM(custo_total), 2) AS custo_total,
  ROUND(SUM(custo_total) / SUM(distancia_km), 2) AS custo_por_km
FROM `seu-projeto.logistica.entregas`
GROUP BY cidade_destino
ORDER BY custo_por_km ASC;

-- 3) Ranking de rotas por atraso (da mais atrasada para a menos)
SELECT
  cidade_destino,
  COUNT(*) AS entregas,
  COUNTIF(status != 'No prazo') AS atrasadas,
  ROUND(100 * COUNTIF(status != 'No prazo') / COUNT(*), 1) AS pct_atraso
FROM `seu-projeto.logistica.entregas`
GROUP BY cidade_destino
ORDER BY pct_atraso DESC;

-- 4) Custo por mês (FORMAT_DATE extrai ano-mês da coluna DATE)
SELECT
  FORMAT_DATE('%Y-%m', data) AS mes,
  COUNT(*) AS entregas,
  ROUND(SUM(custo_total), 2) AS custo_total
FROM `seu-projeto.logistica.entregas`
GROUP BY mes
ORDER BY mes;

-- 5) Window function: participação de cada rota no custo total
--    e posição no ranking, sem precisar de subconsulta
SELECT
  cidade_destino,
  ROUND(SUM(custo_total), 2) AS custo_rota,
  ROUND(100 * SUM(custo_total) / SUM(SUM(custo_total)) OVER (), 1) AS pct_do_total,
  RANK() OVER (ORDER BY SUM(custo_total) DESC) AS posicao
FROM `seu-projeto.logistica.entregas`
GROUP BY cidade_destino
ORDER BY posicao;

-- 6) Média móvel de custo por entrega ao longo do tempo (window function)
SELECT
  data,
  id_entrega,
  cidade_destino,
  custo_total,
  ROUND(AVG(custo_total) OVER (
    ORDER BY data
    ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
  ), 2) AS media_movel_7_entregas
FROM `seu-projeto.logistica.entregas`
ORDER BY data, id_entrega;
