# Análise de entregas logísticas no BigQuery — projeto básico de estudo (Google Cloud)

Projeto de estudo em Python que analisa entregas logísticas com SQL analítico,
no estilo do **Google BigQuery**. Os dados são **fictícios**: 120 entregas
inventadas (jan–jun/2026, 5 rotas a partir do Rio de Janeiro), reaproveitadas
do meu projeto de análise logística. Nenhum dado real de empresa é usado.

> **Nota honesta:** este é um projeto de estudo, não experiência profissional
> com Google Cloud. O **modo demo foi testado** (simula o BigQuery
> localmente). O **modo real não foi executado** — ele exige uma conta
> Google Cloud própria e só valida quando eu rodar com a minha conta,
> seguindo o passo a passo abaixo.

## O que ele faz

- Resumo geral: total de entregas, custo total, custo por km, % no prazo
- Ranking de rotas por custo/km (mais barata → mais cara)
- Ranking de rotas por atraso (mais atrasada → menos)
- Custo por mês
- No `consultas.sql`: as mesmas análises em BigQuery Standard SQL, mais
  exemplos de window functions (`RANK()`, participação no total, média móvel)

## Como rodar o modo demo (sem conta Google)

```bash
python3 app.py          # ou: python3 app.py --demo
python3 testes.py       # testes automatizados do modo demo
```

O demo carrega o CSV em um banco SQLite em memória e roda as mesmas
consultas analíticas — sem rede, sem custo, sem instalar nada.

## Conceitos

- **BigQuery**: data warehouse serverless do Google; você escreve SQL e ele
  processa os dados sem gerenciar servidor.
- **Projeto**: o contêiner de tudo na Google Cloud (billing, APIs, permissões).
- **Dataset**: agrupamento de tabelas dentro do projeto (parecido com um
  "banco de dados" / schema).
- **Tabela**: os dados em si, com schema tipado (STRING, DATE, FLOAT64...).
- **SQL analítico**: agregações (`SUM`, `COUNT`, `AVG`), `GROUP BY`,
  `COUNTIF` e window functions para rankings e médias móveis.
- **Custo por consulta**: no BigQuery você paga principalmente pelos dados
  lidos em cada consulta (e pelo armazenamento). O nível gratuito inclui
  **1 TB de consultas por mês** e 10 GB de armazenamento — mais que
  suficiente para este projeto. Mesmo assim, crie um alerta de orçamento.

## Modo real: passo a passo (conta própria)

1. Crie uma conta em [cloud.google.com](https://cloud.google.com) (o nível
   gratuito pede cartão para verificação, mas não cobra sem você ativar a
   cobrança paga).
2. Crie um **projeto** novo, ex.: `meu-projeto-estudo`, e anote o ID dele.
3. Ative a API do BigQuery no projeto (Console → APIs e serviços → ativar
   "BigQuery API").
4. Crie um **alerta de orçamento** pequeno (Console → Faturamento →
   Orçamentos e alertas), ex.: US$ 1, para ser avisado de qualquer custo.
5. Crie uma **service account** com o menor privilégio possível
   (IAM → Contas de serviço → criar; papéis: *BigQuery Data Editor* e
   *BigQuery Job User*, só neste projeto) e baixe a chave JSON dela.
   **Guarde o JSON fora do repositório** — nunca commite credenciais.
   Alternativa sem arquivo de chave: `gcloud auth application-default login`.
6. Configure as variáveis de ambiente (fora do código):

   ```bash
   export GCP_PROJECT_ID=meu-projeto-estudo
   export GOOGLE_APPLICATION_CREDENTIALS=/caminho/para/service-account.json
   # opcionais: BQ_DATASET=logistica  BQ_TABLE=entregas
   ```

7. Instale a biblioteca e rode:

   ```bash
   pip install -r requirements.txt
   python3 app.py criar-tabela   # cria dataset + tabela com schema
   python3 app.py carregar       # carrega o CSV fictício
   python3 app.py consultar      # roda as análises no BigQuery
   ```

8. Ao terminar os estudos, **apague o dataset** no Console do BigQuery para
   não deixar nada gerando custo de armazenamento.

## Estrutura

```
app.py            CLI: --demo (padrão) e comandos do modo real
consultas.sql     consultas em BigQuery Standard SQL, comentadas
testes.py         testes automatizados do modo demo
data/entregas.csv 120 entregas FICTÍCIAS
requirements.txt  google-cloud-bigquery (só modo real)
.env.example      placeholders das variáveis de ambiente
```

## Limitações

- Modo real **não testado** (sem conta Google Cloud neste ambiente).
- Dataset pequeno e fictício; não representa operação real.
- Sem particionamento/clusterização — desnecessário neste tamanho, mas é o
  próximo passo natural de estudo em tabelas grandes.
