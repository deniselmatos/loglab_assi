
import pandas as pd
from pathlib import Path

pasta_projeto = Path(__file__).parent

arquivo = pasta_projeto / "ecommerce_ds_24f7dacd46fd.jsonl"

print("Arquivo:", arquivo)

df = pd.read_json(
    arquivo,
    lines=True
)

print("\nPrimeiros registros:")
print(df.head())

print("\nDimensões:")
print(df.shape)

print("\nColunas:")
print(df.columns.tolist())

print("\nTipos de dados:")
print(df.dtypes)

print("\n========== VALORES AUSENTES ==========")

print(df.isnull().sum())


print("\n========== REGISTROS DUPLICADOS ==========")

print("Total de duplicados:", df.duplicated().sum())


print("\n========== VALORES DISTINTOS ==========")

print("\nServiços:")
print(df["service"].value_counts())

print("\nNíveis de log:")
print(df["level"].value_counts())

print("\nStatus HTTP:")
print(df["status"].value_counts().sort_index())

print("\nEventos:")
print(df["event"].value_counts())


print("\n========== ESTATÍSTICAS NUMÉRICAS ==========")

print(df[["status", "duration_ms", "order_value"]].describe())


print("\n========== PERÍODO DOS LOGS ==========")

print("Início:", df["timestamp"].min())
print("Fim:", df["timestamp"].max())

df_tratado = df.copy()

# Garantir que timestamp está no formato de data
df_tratado["timestamp"] = pd.to_datetime(
    df_tratado["timestamp"],
    utc=True
)

# Criar uma coluna com a hora do evento
df_tratado["hora"] = df_tratado["timestamp"].dt.floor("h")

print("\n========== DADOS PREPARADOS ==========")
print(df_tratado[["timestamp", "hora", "status", "duration_ms"]].head())

total_eventos = len(df_tratado)

# Códigos HTTP de erro
erros_4xx = df_tratado["status"].between(400, 499).sum()
erros_5xx = df_tratado["status"].between(500, 599).sum()

total_erros = erros_4xx + erros_5xx

# Taxa de erro
taxa_erros = (total_erros / total_eventos) * 100

print("\n========== TRÁFEGO E ERROS ==========")
print("Total de eventos:", total_eventos)
print("Erros 4xx:", erros_4xx)
print("Erros 5xx:", erros_5xx)
print("Total de erros:", total_erros)
print(f"Taxa de erros: {taxa_erros:.2f}%")

print("\nDistribuição dos status HTTP:")
print(df_tratado["status"].value_counts().sort_index())

latencia = df_tratado["duration_ms"]

p50 = latencia.quantile(0.50)
p95 = latencia.quantile(0.95)
p99 = latencia.quantile(0.99)

print("\n========== LATÊNCIA ==========")
print(f"Latência média: {latencia.mean():.2f} ms")
print(f"Latência p50: {p50:.2f} ms")
print(f"Latência p95: {p95:.2f} ms")
print(f"Latência p99: {p99:.2f} ms")
print(f"Latência máxima: {latencia.max()} ms")

print("\nLatência média por serviço:")
print(
    df_tratado.groupby("service")["duration_ms"]
    .mean()
    .sort_values(ascending=False)
)

analise_servicos = df_tratado.groupby("service").agg(
    total_eventos=("service", "count"),
    erros=("status", lambda x: x.ge(400).sum()),
    latencia_media=("duration_ms", "mean"),
    latencia_p95=("duration_ms", lambda x: x.quantile(0.95))
)

analise_servicos["taxa_erros"] = (
    analise_servicos["erros"] /
    analise_servicos["total_eventos"] * 100
)

analise_servicos = analise_servicos.sort_values(
    "taxa_erros",
    ascending=False
)

print("\n========== ANÁLISE POR SERVIÇO ==========")
print(analise_servicos.round(2))

total_traces = df_tratado["trace_id"].nunique()

eventos_por_trace = df_tratado.groupby("trace_id").size()

print("\n========== ANÁLISE DE TRANSAÇÕES ==========")
print("Total de transações:", total_traces)

print("\nEventos por transação:")
print(eventos_por_trace.describe())

print("\n10 transações com mais eventos:")
print(
    eventos_por_trace
    .sort_values(ascending=False)
    .head(10)
)

compras = df_tratado[
    (df_tratado["event"] == "purchase_completed") &
    (df_tratado["order_id"].notna())
].copy()

# Uma linha por pedido
compras_unicas = compras.drop_duplicates(
    subset="order_id"
)

total_pedidos = compras_unicas["order_id"].nunique()
receita_total = compras_unicas["order_value"].sum()

ticket_medio = (
    receita_total / total_pedidos
    if total_pedidos > 0 else 0
)

print("\n========== RECEITA ==========")
print("Pedidos concluídos:", total_pedidos)
print(f"Receita total: R$ {receita_total:,.2f}")
print(f"Ticket médio: R$ {ticket_medio:,.2f}")

print("\n========== TOP 10 IPs COM MAIS EVENTOS ==========")

print(
    df_tratado["client_ip"]
    .value_counts()
    .head(10)
)

print("\n========== FALHAS DE AUTENTICAÇÃO POR IP ==========")

falhas_auth = df_tratado[
    df_tratado["event"] == "authentication_failed"
]

print(
    falhas_auth["client_ip"]
    .value_counts()
    .head(10)
)

print("\n========== ROTAS MAIS ACESSADAS ==========")

print(
    df_tratado["route"]
    .value_counts()
    .head(10)
)

print("\n========== ROTAS COM MAIS ERROS ==========")

rotas_erros = df_tratado[
    df_tratado["status"] >= 400
]

print(
    rotas_erros["route"]
    .value_counts()
    .head(10)
)

print("\n========== USER AGENTS ==========")

print(
    df_tratado["user_agent"]
    .value_counts()
)

eventos_suspeitos = [
    "authentication_failed",
    "request_blocked",
    "rate_limit_exceeded",
    "payment_gateway_timeout",
    "database_connection_timeout",
    "circuit_breaker_open",
    "upstream_error",
    "checkout_payment_failed"
]

incidentes = df_tratado[
    df_tratado["event"].isin(eventos_suspeitos)
].copy()

print("\n========== RESUMO DE INCIDENTES ==========")

print(
    incidentes["event"]
    .value_counts()
)

print("\n========== INCIDENTES POR SERVIÇO ==========")

print(
    incidentes.groupby(["service", "event"])
    .size()
    .sort_values(ascending=False)
)

print("\n========== INCIDENTES POR IP ==========")

print(
    incidentes.groupby("client_ip")
    .size()
    .sort_values(ascending=False)
    .head(10)
)

colunas_relatorio = [
    "timestamp",
    "event",
    "service",
    "client_ip",
    "route",
    "status",
    "duration_ms",
    "trace_id",
    "user_agent"
]

relatorio = incidentes[colunas_relatorio]

relatorio.to_csv(
    pasta_projeto / "relatorio_incidentes.csv",
    index=False
)

print("\nRelatório de incidentes salvo com sucesso!")

resumo = {
    "total_eventos": len(df_tratado),

    "total_servicos": df_tratado["service"].nunique(),

    "total_ips": df_tratado["client_ip"].nunique(),

    "total_traces": df_tratado["trace_id"].nunique(),

    "total_erros": int(
        (df_tratado["status"] >= 400).sum()
    ),

    "taxa_erros": round(
        (df_tratado["status"] >= 400).mean() * 100, 2
    ),

    "latencia_media": round(
        df_tratado["duration_ms"].mean(), 2
    ),

    "latencia_p95": round(
        df_tratado["duration_ms"].quantile(0.95), 2
    ),

    "latencia_p99": round(
        df_tratado["duration_ms"].quantile(0.99), 2
    ),

    "pedidos_concluidos": total_pedidos,

    "receita_total": round(receita_total, 2),

    "total_incidentes": len(incidentes)
}

print("\n========== RESUMO CONSOLIDADO ==========")

for indicador, valor in resumo.items():
    print(f"{indicador}: {valor}")
