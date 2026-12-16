
import streamlit as st
import pandas as pd
from pathlib import Path
import plotly.express as px

st.set_page_config(
    page_title="Análise de Logs E-commerce",
    layout="wide"
)

st.title("Monitoramento de Logs - E-commerce")
st.caption("Análise de tráfego, desempenho, transações, receita e segurança")

pasta_projeto = Path(__file__).parent
arquivo = pasta_projeto / "ecommerce_ds_24f7dacd46fd.jsonl"

@st.cache_data
def carregar_dados(caminho):
    return pd.read_json(caminho, lines=True)

df = carregar_dados(arquivo)

st.sidebar.header("Filtros")

servicos = sorted(df["service"].unique())

servicos_selecionados = st.sidebar.multiselect(
    "Serviços",
    options=servicos,
    default=servicos
)

niveis = sorted(df["level"].unique())

niveis_selecionados = st.sidebar.multiselect(
    "Níveis de log",
    options=niveis,
    default=niveis
)

# Aplicar filtros
df_filtrado = df[
    (df["service"].isin(servicos_selecionados)) &
    (df["level"].isin(niveis_selecionados))
].copy()

st.sidebar.write(
    f"Registros encontrados: {len(df_filtrado):,}"
)

# Verificar se existem registros após os filtros
if df_filtrado.empty:
    st.warning("Nenhum registro encontrado com os filtros selecionados.")
    st.stop()

df_seguranca = df[
    df["service"].isin(servicos_selecionados)
].copy()

total_eventos = len(df_filtrado)

total_erros = (df_filtrado["status"] >= 400).sum()

taxa_erros = (total_erros / total_eventos) * 100

latencia_p95 = df_filtrado["duration_ms"].quantile(0.95)

traces = df_filtrado["trace_id"].nunique()

compras = df_filtrado[
    (df_filtrado["event"] == "purchase_completed") &
    (df_filtrado["order_id"].notna())
].drop_duplicates(subset="order_id")

total_pedidos = compras["order_id"].nunique()

receita = compras["order_value"].sum()

st.subheader("Visão geral")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total de eventos", f"{total_eventos:,}".replace(",", "."))
col2.metric("Total de erros", f"{total_erros:,}".replace(",", "."))
col3.metric("Taxa de erros", f"{taxa_erros:.2f}%")
col4.metric("Latência P95", f"{latencia_p95:.0f} ms")

col5, col6, col7 = st.columns(3)

col5.metric("Traces únicos", f"{traces:,}".replace(",", "."))
col6.metric("Pedidos concluídos", f"{total_pedidos:,}".replace(",", "."))
col7.metric("Receita total", f"R$ {receita:,.2f}")

st.divider()
st.subheader("Tráfego ao longo do tempo")
df_filtrado["timestamp"] = pd.to_datetime(df_filtrado["timestamp"])

trafego = (
    df_filtrado.set_index("timestamp")
    .resample("1min")
    .size()
)

st.line_chart(
    trafego,
    x_label="Horário",
    y_label="Quantidade de eventos"
)


# Evolução de erros ao longo do tempo
erros_tempo = df_seguranca[
    df_seguranca["status"] >= 400
].copy()

erros_tempo["timestamp"] = pd.to_datetime(
    erros_tempo["timestamp"]
)

erros_por_minuto = (
    erros_tempo
    .set_index("timestamp")
    .resample("1min")
    .size()
    .reset_index(name="Quantidade de erros")
)

fig = px.line(
    erros_por_minuto,
    x="timestamp",
    y="Quantidade de erros",
    title="Evolução de erros por minuto",
    labels={
        "timestamp": "Horário",
        "Quantidade de erros": "Quantidade de erros"
    },
    markers=True
)

fig.update_layout(
    xaxis_title="Horário",
    yaxis_title="Quantidade de erros"
)

st.plotly_chart(fig, use_container_width=True)


st.subheader("Distribuição dos status HTTP")

status_http = (
    df_filtrado["status"]
    .value_counts()
    .sort_index()
    .reset_index()
)

status_http.columns = ["Código HTTP", "Quantidade"]

fig = px.bar(
    status_http,
    x="Código HTTP",
    y="Quantidade",
    title="Quantidade de eventos por status HTTP",
    text="Quantidade",
    labels={
        "Código HTTP": "Código HTTP",
        "Quantidade": "Quantidade de eventos"
    }
)

fig.update_layout(
    xaxis=dict(
        type="category",
        tickmode="linear"
    )
)

st.plotly_chart(fig, use_container_width=True)


st.subheader("Distribuição das respostas HTTP")

df_status = df_filtrado.copy()

df_status["categoria_status"] = (
    df_status["status"] // 100
).map({
    2: "2xx - Sucesso",
    3: "3xx - Redirecionamento",
    4: "4xx - Erro do cliente",
    5: "5xx - Erro do servidor"
})

distribuicao_status = (
    df_status["categoria_status"]
    .value_counts()
    .reindex([
        "2xx - Sucesso",
        "3xx - Redirecionamento",
        "4xx - Erro do cliente",
        "5xx - Erro do servidor"
    ], fill_value=0)
    .rename_axis("Categoria")
    .reset_index(name="Quantidade")
)

distribuicao_status.columns = ["Categoria", "Quantidade"]

fig = px.pie(
    distribuicao_status,
    names="Categoria",
    values="Quantidade",
    hole=0.55,
    title="Proporção das respostas HTTP",
)

fig.update_traces(
    textposition="inside",
    textinfo="percent+label"
)

st.plotly_chart(fig, use_container_width=True)


st.subheader("Latência média por serviço")

latencia_servicos = (
    df_filtrado.groupby("service")["duration_ms"]
    .mean()
    .sort_values(ascending=False)
)
dados_latencia = latencia_servicos.rename_axis("servico").reset_index(name="latencia_media")

fig = px.bar(
    dados_latencia,
    x="latencia_media",
    y="servico",
    orientation="h",
    labels={
        "latencia_media": "Latência média (ms)",
        "servico": "Serviço"
    },
    title="Latência média por serviço"
)

fig.update_layout(yaxis={"categoryorder": "total ascending"})

st.plotly_chart(fig, use_container_width=True)


st.subheader("Mapa de calor de latência por serviço")

df_calor = df_filtrado.copy()

df_calor["timestamp"] = pd.to_datetime(
    df_calor["timestamp"]
)

df_calor["minuto"] = (
    df_calor["timestamp"].dt.floor("5min")
)

latencia_calor = (
    df_calor.groupby(["service", "minuto"])["duration_ms"]
    .mean()
    .reset_index()
)

matriz_calor = latencia_calor.pivot(
    index="service",
    columns="minuto",
    values="duration_ms"
)

fig = px.imshow(
    matriz_calor,
    aspect="auto",
    color_continuous_scale="YlOrRd",
    labels={
        "x": "Horário",
        "y": "Serviço",
        "color": "Latência média (ms)"
    },
    title="Latência média por serviço a cada 5 minutos"
)

st.plotly_chart(fig, use_container_width=True)


st.divider()
st.header("Análise de Segurança")

# Falhas de autenticação
falhas_auth = df_seguranca[
    df_seguranca["event"] == "authentication_failed"
]

# Requisições bloqueadas
requisicoes_bloqueadas = df_seguranca[
    df_seguranca["event"] == "request_blocked"
]

# User agents associados a ferramentas automatizadas
user_agents_suspeitos = df_seguranca[
    df_seguranca["user_agent"].str.contains(
        "sqlmap|python-requests",
        case=False,
        na=False
    )
]

col1, col2, col3 = st.columns(3)

col1.metric(
    "Falhas de autenticação",
    len(falhas_auth)
)

col2.metric(
    "Requisições bloqueadas",
    len(requisicoes_bloqueadas)
)

col3.metric(
    "User agents para investigar",
    user_agents_suspeitos["user_agent"].nunique()
)

st.subheader("IPs com mais eventos")

ips_eventos = (
    df_filtrado["client_ip"]
    .value_counts()
    .head(10)
)

dados_ips = ips_eventos.rename_axis("ip").reset_index(name="quantidade")

fig = px.bar(
    dados_ips,
    x="quantidade",
    y="ip",
    orientation="h",
    labels={
        "quantidade": "Quantidade de eventos",
        "ip": "Endereço IP"
    },
    title="Top 10 IPs com mais eventos"
)

fig.update_layout(yaxis={"categoryorder": "total ascending"})

st.plotly_chart(fig, use_container_width=True)


st.subheader("Falhas de autenticação por IP")

falhas_por_ip = (
    falhas_auth["client_ip"]
    .value_counts()
    .head(10)
)

dados_falhas = falhas_por_ip.rename_axis("ip").reset_index(name="quantidade")

fig = px.bar(
    dados_falhas,
    x="quantidade",
    y="ip",
    orientation="h",
    labels={
        "quantidade": "Quantidade de falhas",
        "ip": "Endereço IP"
    },
    title="Top 10 IPs com falhas de autenticação"
)

fig.update_layout(yaxis={"categoryorder": "total ascending"})

st.plotly_chart(fig, use_container_width=True)

st.subheader("Rotas suspeitas")

padrao_suspeito = (
    r"\.\./|%2e%2e|%27|%20OR%20|"
    r"UNION|SELECT|etc/passwd"
)

rotas_suspeitas = df_seguranca[
    df_seguranca["route"].str.contains(
        padrao_suspeito,
        case=False,
        regex=True,
        na=False
    )
]

rotas_contagem = (
    rotas_suspeitas["route"]
    .value_counts()
)

st.write(
    f"Total de eventos em rotas suspeitas: "
    f"{len(rotas_suspeitas)}"
)

st.dataframe(
    rotas_contagem.rename_axis("Rota").rename("Quantidade").reset_index(),
    use_container_width=True
)

st.subheader("User agents para investigação")

agentes_contagem = (
    user_agents_suspeitos["user_agent"]
    .value_counts()
)

dados_agentes = (
    agentes_contagem
    .rename_axis("user_agent")
    .reset_index(name="quantidade")
)

fig = px.bar(
    dados_agentes,
    x="quantidade",
    y="user_agent",
    orientation="h",
    title="User agents para investigação"
)

fig.update_layout(
    yaxis={"categoryorder": "total ascending"}
)

st.plotly_chart(fig, use_container_width=True)

st.subheader("Requisições bloqueadas por IP")

bloqueios_por_ip = (
    requisicoes_bloqueadas["client_ip"]
    .value_counts()
    .head(10)
)

dados_bloqueios = bloqueios_por_ip.rename_axis("ip").reset_index(name="quantidade")

fig = px.bar(
    dados_bloqueios,
    x="quantidade",
    y="ip",
    orientation="h",
    title="Top 10 IPs com requisições bloqueadas"
)

fig.update_layout(yaxis={"categoryorder": "total ascending"})

st.plotly_chart(fig, use_container_width=True)


st.divider()
st.header("Pontos de atenção e recomendações")

# Serviço com maior latência média
latencia_por_servico = (
    df_filtrado.groupby("service")["duration_ms"]
    .mean()
    .sort_values(ascending=False)
)

servico_lento = latencia_por_servico.index[0]
maior_latencia = latencia_por_servico.iloc[0]

st.subheader("Diagnóstico de desempenho")

st.write(
    f"O serviço com maior latência média é "
    f"**{servico_lento}**, com "
    f"**{maior_latencia:.2f} ms**."
)

if maior_latencia > 300:
    st.warning(
        "Latência elevada. Recomenda-se investigar o desempenho desse serviço."
    )
elif maior_latencia > 150:
    st.info(
        "Latência moderada. Vale acompanhar esse serviço."
    )
else:
    st.success(
        "Latência dentro do limite definido."
    )

# Serviço com maior quantidade de erros
st.subheader("Alertas de erros por serviço")

# Limite de taxa de erros para gerar alerta
limite_erros = st.slider(
    "Limite para gerar alerta de erros 5xx (%)",
    min_value=1,
    max_value=30,
    value=5,
    step=1
)
# Calcular eventos e erros por serviço
resumo_servicos = (
    df_filtrado.groupby("service")
    .agg(
        total_eventos=("status", "size"),
        erros_4xx=("status", lambda s: ((s >= 400) & (s < 500)).sum()),
        erros_5xx=("status", lambda s: (s >= 500).sum())
    )
    .reset_index()
)

# Calcular taxa de erros 5xx
resumo_servicos["taxa_5xx"] = (
    resumo_servicos["erros_5xx"] /
    resumo_servicos["total_eventos"] * 100
)

# Definir limite crítico
limite_critico = limite_erros * 2

# Classificar serviços conforme o limite selecionado
resumo_servicos["gravidade"] = resumo_servicos["taxa_5xx"].apply(
    lambda taxa: (
        "Crítico" if taxa > limite_critico
        else "Atenção" if taxa > limite_erros
        else "Normal"
    )
)

# Ordenar pela taxa de erros
resumo_servicos = resumo_servicos.sort_values(
    "taxa_5xx",
    ascending=False
)

# Contar serviços por classificação
normal = (resumo_servicos["gravidade"] == "Normal").sum()
atencao = (resumo_servicos["gravidade"] == "Atenção").sum()
critico = (resumo_servicos["gravidade"] == "Crítico").sum()

col1, col2, col3 = st.columns(3)
col1.metric("Normal", normal)
col2.metric("Atenção", atencao)
col3.metric("Crítico", critico)

# Tabela com classificação
tabela_alertas = resumo_servicos.rename(
    columns={
        "service": "Serviço",
        "total_eventos": "Total de eventos",
        "erros_4xx": "Erros 4xx",
        "erros_5xx": "Erros 5xx",
        "taxa_5xx": "Taxa de erros 5xx (%)",
        "gravidade": "Classificação"
    }
)

def destacar_gravidade(linha):
    cores = {
        "Crítico": "color: #ff6b6b; font-weight: bold",
        "Atenção": "color: #e6a23c; font-weight: bold",
        "Normal": "color: #2eaa70; font-weight: bold"
    }

    estilo = [""] * len(linha)
    indice = linha.index.get_loc("Classificação")
    estilo[indice] = cores.get(linha["Classificação"], "")

    return estilo


st.dataframe(
    tabela_alertas.style
    .format({"Taxa de erros 5xx (%)": "{:.2f}%"})
    .apply(destacar_gravidade, axis=1),
    use_container_width=True,
    hide_index=True
)

# Alertas detalhados
servicos_em_alerta = resumo_servicos[
    resumo_servicos["gravidade"] != "Normal"
]

if not servicos_em_alerta.empty:
    for _, servico in servicos_em_alerta.iterrows():

        mensagem = (
            f"{servico['service']}: "
            f"{servico['taxa_5xx']:.2f}% de erros 5xx "
            f"({servico['erros_5xx']} erros em "
            f"{servico['total_eventos']} eventos)."
        )

        if servico["gravidade"] == "Crítico":
            st.error("CRÍTICO: " + mensagem)
        else:
            st.warning("ATENÇÃO: " + mensagem)
else:
    st.success("Todos os serviços estão classificados como normais.")



st.subheader("Diagnóstico de segurança")

falhas_por_ip_recomendacao = (
    falhas_auth["client_ip"]
    .value_counts()
)

if not falhas_por_ip_recomendacao.empty:
    ip_mais_falhas = falhas_por_ip_recomendacao.index[0]
    quantidade_falhas = falhas_por_ip_recomendacao.iloc[0]

    st.write(
        f"O IP com mais falhas de autenticação é "
        f"**{ip_mais_falhas}**, com "
        f"**{quantidade_falhas:,} ocorrências**."
    )
else:
    st.write("Nenhuma falha de autenticação encontrada nos filtros atuais.")

if len(rotas_suspeitas) > 0:
    st.warning(
        f"Foram encontrados {len(rotas_suspeitas):,} "
        "eventos associados a rotas suspeitas. "
        "Recomenda-se investigar os registros."
    )
else:
    st.success("Nenhum evento associado às rotas suspeitas foi encontrado.")


st.subheader("Prévia dos registros")

st.dataframe(
    df_filtrado.head(10),
    use_container_width=True
)
