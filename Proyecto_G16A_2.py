import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
from IPython.display import display

#De los archivos Excel creados en el Bloque 1, extraemos la información para crear los dataframes con los que vamos a trabajar.
partidos = pd.read_excel("C:\\Users\\usuario\\Documents\\SEGUNDO\\ADQUISICIÓN\\TRABAJO ADQUISICION\\partidosWC26.xlsx")
eventos = pd.read_excel("C:\\Users\\usuario\\Documents\\SEGUNDO\\ADQUISICIÓN\\TRABAJO ADQUISICION\\eventosWC26.xlsx")
jugadores = pd.read_excel("C:\\Users\\usuario\\Documents\\SEGUNDO\\ADQUISICIÓN\\TRABAJO ADQUISICION\\jugadoresWC2026.xlsx")

#Análisis 1
reducido = partidos[["index_partido", "seleccion_local", "seleccion_visitante"]].set_index("index_partido")

diccionario_indices = {}
for i in range(1,105): #Aquí se crea un diccionario donde la clave es el partido y el valor el índice para facilitar el uso de la interfaz.
    equipo_a = reducido.loc[i,"seleccion_local"]
    equipo_b = reducido.loc[i,"seleccion_visitante"]
    diccionario_indices[f"{equipo_a} - {equipo_b}"] = i

lista_partidos = diccionario_indices.keys()

partido_seleccionado = st.selectbox(label="Selecciona un partido", options=lista_partidos) #Esto es para poder elegir el partido

indice_partido = diccionario_indices[partido_seleccionado]

#Gráfico de barras
st.title(partido_seleccionado)
df_partido = eventos[eventos["index_partido"] == indice_partido] #Se crea un dataframe aún más reducido con solo los eventos de ese partido
df_partido["altura"] = 1 #Para que todas las barras sean igual de altas
eventos_partido = df_partido["tipo_evento"].unique()
fig = px.bar(
    df_partido,
    x="minuto_evento",
    y="altura",
    color="tipo_evento",
    barmode="overlay",
    hover_data={"nombre_jugador": True,
                "minuto_evento": True,
                "altura": False,
                "tipo_evento": False},
    orientation="v",
    labels={"minuto_evento": "Minuto del partido", "tipo_evento": "Evento"},
    )
fig.update_traces(width=1)
fig.update_xaxes(range=[0,125])
fig.update_yaxes(visible=False)

st.plotly_chart(fig)

#Mapa de calor
tipos_de_eventos = eventos["tipo_evento"].unique()
#Creamos un dataframe nuevo juntando eventos con la columna de ronda de partidos para poder acceder a la ronda
df_eventos_ronda = eventos.merge(partidos[["index_partido","ronda"]], how="left", on="index_partido")
rondas_disponibles = df_eventos_ronda["ronda"].unique()

evento_seleccionado = st.selectbox(label= "Tipo de evento", options=tipos_de_eventos)
ronda_seleccionada = st.selectbox(label= "Ronda", options=rondas_disponibles)

df_calor = df_eventos_ronda[(df_eventos_ronda["ronda"] ==ronda_seleccionada) & (df_eventos_ronda["tipo_evento"] == evento_seleccionado)]
st.title(f"{ronda_seleccionada} - {evento_seleccionado}")
fig2 = px.density_heatmap(
    df_calor,
    x="minuto_evento",
    y="tipo_evento",
    nbinsx=20,
    nbinsy=20,
    color_continuous_scale="redor"
)
fig2.update_xaxes(range=[0,120])
fig2.update_yaxes(visible=False)

st.plotly_chart(fig2)

#Gráfico circular
selecciones_disponibles = partidos["seleccion_local"].unique() #Todas las selecciones han jugado al menos un partido como locales
seleccion_elegida = st.selectbox(label="Selección", options=selecciones_disponibles)
#Para separar a favor o en contra, primero tenemos que saber que las tarjetas son negativas, entonces es en contra de la seleccion que ponga en el df,
#todas las demás estadisticas son a favor.
#Optamos por añadir sentido al df, nos indica hacia quien es favorable.
#Creamos una función para sacar el rival dada la seleccion y el indice del partido.
def obtener_rival(seleccion : str, ind_partido : int) -> str:
    partidos_index_partido_index = partidos.set_index("index_partido")
    local = partidos_index_partido_index.loc[ind_partido]["seleccion_local"]
    visitante = partidos_index_partido_index.loc[ind_partido]["seleccion_visitante"]
    if seleccion == local:
        return visitante
    else:
        return local

def rival_por_fila(fila) ->str:
    return obtener_rival(fila["seleccion_evento"],fila["index_partido"])

tipos_objetivo = ["Yellow Card", "Red Card"]

rival_calculado = eventos.apply(rival_por_fila, axis=1)
eventos["rival"] = rival_calculado

eventos["seleccion_favorecida"] = np.where(eventos["tipo_evento"].isin(tipos_objetivo),
                                           rival_calculado,
                                           eventos["seleccion_evento"])

df_partidos = eventos[(eventos["seleccion_evento"]==seleccion_elegida) | (eventos["rival"]==seleccion_elegida)]
df_partidos["sentido"] = np.where(seleccion_elegida==df_partidos["seleccion_favorecida"],
                                  "a favor",
                                  "en contra")

df_conteo = (df_partidos.groupby(["tipo_evento","sentido"]).size().reset_index(name="cantidad"))
df_conteo["etiqueta"] = df_conteo["tipo_evento"] + " (" + df_conteo["sentido"] + ")"

display(df_conteo)

fig3 = px.pie(df_conteo,
              values="cantidad",
              names="etiqueta",
              hole=0.5,
              title=f"Eventos - {seleccion_elegida}",
              hover_data=["cantidad"],
              height=650)

st.plotly_chart(fig3, use_container_width=True)

#Análisis 2
display(jugadores)
print(jugadores.columns)
# filtro
df_filtrado = jugadores[jugadores["minutos_jugados"] >= 180]

tipo_filtrado = st.radio(label="Filtrar datos por:", options=["Selección", "Partidos Jugados", "Posición"], horizontal=True)
if tipo_filtrado == "Selección":
    opciones = df_filtrado["seleccion_nacional"].unique()
    seleccion_elegida = st.selectbox(label="Selección: ", options=opciones)
    df_filtrado = df_filtrado[df_filtrado["seleccion_nacional"]==seleccion_elegida]
elif tipo_filtrado == "Partidos Jugados":
    opciones = sorted(jugadores["partidos_jugados"].unique())
    partidos_elegidos = st.selectbox(label="Número de partidos", options=opciones)
    df_filtrado = df_filtrado[df_filtrado["partidos_jugados"]==partidos_elegidos]
else: #Posición
    opciones = jugadores["posicion"].unique()
    posicion_elegida = st.selectbox(label="Elegir posición", options=opciones)
    df_filtrado = df_filtrado[df_filtrado["posicion"]==posicion_elegida ]


fig4 = px.scatter(
    df_filtrado,
    x="valor_mercado",
    y="calificacion_media",
    hover_name="nombre_jugador",
    hover_data=["seleccion_nacional", "posicion", "partidos_jugados"],
    title=f"Valor de Mercado vs. Calificación Media (Filtrado por {tipo_filtrado})",
    labels={
        "valor_mercado": "Valor de Mercado (€)",
        "calificacion_media": "Calificación Media",
    },
    height=650,
)
fig4.update_layout(margin=dict(t=50, b=20, l=20, r=20))
st.plotly_chart(fig4, use_container_width=True)

#Métricas

df_metricas = jugadores[jugadores["minutos_jugados"] >= 180].copy() #Para que no haya valores atípicos


factor_90 = df_metricas["minutos_jugados"] / 90.0

df_metricas["goles_90"] = df_metricas["goles"] / factor_90
df_metricas["asistencias_90"] = df_metricas["asistencias"] / factor_90
df_metricas["goles_asistencias_90"] = (
    df_metricas["goles_90"] + df_metricas["asistencias_90"]
)

# Rellenamos con 0 por si alguna columna no existiera en el dataset original
goles_conc = (
    df_metricas["goles_concedidos"]
    if "goles_concedidos" in df_metricas.columns
    else 0
)
amarillas = (
    df_metricas["tarjetas_amarillas"]
    if "tarjetas_amarillas" in df_metricas.columns
    else 0
)
rojas = (
    df_metricas["tarjetas_rojas"]
    if "tarjetas_rojas" in df_metricas.columns
    else 0
)

df_metricas["goles_concedidos_90"] = goles_conc / factor_90
df_metricas["amarillas_90"] = amarillas / factor_90
df_metricas["rojas_90"] = rojas / factor_90

# 3. Índice de Rendimiento Ponderado
df_metricas["indice_rendimiento"] = (
    (2.0 * df_metricas["goles_90"])
    + (1.5 * df_metricas["asistencias_90"])
    - (1.0 * df_metricas["goles_concedidos_90"])
    - (0.5 * df_metricas["amarillas_90"])
    - (1.5 * df_metricas["rojas_90"])
)
df_metricas["rank_valor"] = (
    df_metricas["valor_mercado"]
    .rank(ascending=False, method="min")
    .astype(int)
    .astype(str)
    + "º"
)
opciones_metricas = {
    "Goles por 90 min": "goles_90",
    "Asistencias por 90 min": "asistencias_90",
    "Goles + Asistencias por 90 min": "goles_asistencias_90",
    "Goles Concedidos por 90 min": "goles_concedidos_90",
    "Tarjetas Amarillas por 90 min": "amarillas_90",
    "Tarjetas Rojas por 90 min": "rojas_90",
    "Índice de Rendimiento Ponderado": "indice_rendimiento"}


metrica_label = st.radio(
    label="Escoge la métrica para el Top 15:",
    options=list(opciones_metricas.keys()),
    horizontal=True)

columna_metrica = opciones_metricas[metrica_label]


top15 = (
    df_metricas.sort_values(by=columna_metrica, ascending=False)
    .head(15)
    .copy()
)
top15 = top15.sort_values(by=columna_metrica, ascending=True)

top15["jugador_rank"] = (
    top15["nombre_jugador"] + " (" + top15["rank_valor"] + ")"
)

fig = px.bar(
    top15,
    x=columna_metrica,
    y="jugador_rank",
    orientation="h",
    text=columna_metrica,
    title=f"Top 15 Jugadores: {metrica_label} (Entre paréntesis: Ranking Valor de Mercado)",
    labels={
        columna_metrica: metrica_label,
        "jugador_rank": "Jugador (Ranking Valor)",
    },
    color=columna_metrica,
    color_continuous_scale="Viridis",
    height=600,
)

fig.update_traces(texttemplate="%{text:.2f}", textposition="outside")
fig.update_layout(margin=dict(t=50, b=20, l=150, r=20), showlegend=False)

st.plotly_chart(fig, use_container_width=True)

#Burbujas
df_burbujas = jugadores.copy()
df_burbujas["ha_marcado"] = np.where(
    df_burbujas["goles"] > 0, "Ha marcado", "No ha marcado"
)

col1, col2 = st.columns(2)

with col1:
    opciones_selecciones = sorted(df_burbujas["seleccion_nacional"].dropna().unique())
    selecciones_elegidas = st.multiselect(
        label="Filtrar por Selección:", 
        options=opciones_selecciones,
        default=opciones_selecciones,
    )

with col2:
    opciones_posiciones = sorted(df_burbujas["posicion"].dropna().unique())
    posiciones_elegidas = st.multiselect(
        label="Filtrar por Posición:",
        options=opciones_posiciones,
        default=opciones_posiciones,
    )

df_filtrado = df_burbujas[
    (df_burbujas["seleccion_nacional"].isin(selecciones_elegidas))
    & (df_burbujas["posicion"].isin(posiciones_elegidas))
].copy()

fig = px.scatter(
    df_filtrado,
    x="minutos_jugados",
    y="calificacion_media",
    size="valor_mercado",
    color="ha_marcado",
    color_discrete_map={
        "Ha marcado": "green",  # Verde para goleadores
        "No ha marcado": "red",  #  rojo si no ha marcado
    },
    hover_name="nombre_jugador",
    hover_data=["seleccion_nacional", "posicion", "valor_mercado", "goles"],
    size_max=40,  # Controla el tamaño máximo de la burbuja
    title="Minutos Jugados vs Calificación Media vs Valor de Mercado",
    labels={
        "minutos_jugados": "Minutos Jugados",
        "calificacion_media": "Calificación Media",
        "valor_mercado": "Valor de Mercado (€)",
        "ha_marcado": "Estado de Gol",
    },
    height=650,
)

fig.update_layout(margin=dict(t=50, b=20, l=20, r=20))
fig.update_yaxes(range=[0,10])
st.plotly_chart(fig, use_container_width=True)

#Análisis 3
df_solo_tarjetas = df_eventos_ronda[
    (eventos["tipo_evento"] == "Yellow Card")
    | (eventos["tipo_evento"] == "Red Card")].copy()


# 2. Agrupamos por partido y ronda para contar las tarjetas de cada encuentro
# 2. Agrupamos por index_partido (y conservamos la ronda)
df_tarjetas_partido = (
    df_solo_tarjetas.groupby(["index_partido", "ronda"], as_index=False)
    .agg(
        total_tarjetas=("index_evento", "count"),
        # Creamos una etiqueta limpia uniendo las dos selecciones involucradas en ese index_partido
        partido_nombre=(
            "seleccion_evento",
            lambda x: " vs ".join(sorted(x.dropna().unique())),
        ),
    )
)

# 3. Gráfico de Caja (Box Plot)
fig = px.box(
    df_tarjetas_partido,
    x="ronda",
    y="total_tarjetas",
    points="all",  # Muestra cada partido como un punto
    color="ronda",
    hover_name="partido_nombre",  # Muestra "Equipo A vs Equipo B" con hover
    hover_data={"index_partido": True, "total_tarjetas": True, "ronda": False},
    title="Distribución de Tarjetas por Partido por Ronda del Mundial",
    labels={
        "ronda": "Ronda de la Competición",
        "total_tarjetas": "Número de Tarjetas",
        "index_partido": "ID Partido",
    },
    height=600,
)

fig.update_layout(margin=dict(t=50, b=20, l=20, r=20), showlegend=False)

st.plotly_chart(fig, use_container_width=True)

#Indice de intervención arbitral
puntos_evento = {"Yellow Card": 1, "Red Card": 3, "VAR Review": 1, "Goal": 0.2}

df_arbitral = eventos[eventos["tipo_evento"].isin(puntos_evento.keys())].drop_duplicates(
    subset=["minuto_evento", "index_partido", "nombre_jugador", "tipo_evento"]).copy()
df_arbitral["puntos"] = df_arbitral["tipo_evento"].map(puntos_evento)

#Índice de cada partido = suma de puntos de sus eventos
indice_por_partido = df_arbitral.groupby("index_partido")["puntos"].sum().rename("indice")

#Lo unimos a partidos para tener árbitro, ronda y equipos. Los partidos sin eventos puntuables tienen índice 0
df_indice = partidos.merge(indice_por_partido, on="index_partido", how="left")
df_indice["indice"] = df_indice["indice"].fillna(0).round(2)
df_indice["ronda"] = df_indice["ronda"].str.strip()
df_indice["partido"] = (df_indice["seleccion_local"] + " " + df_indice["marcador_local"].astype(str) + "-"
                        + df_indice["marcador_visitante"].astype(str) + " " + df_indice["seleccion_visitante"])

#Filtros
col_a, col_b = st.columns(2)
with col_a:
    rondas_indice = ["Group Stage", "Round of 32", "Round of 16", "Quarter-finals",
                     "Semi-finals", "Third-place match", "Final"]
    rondas_elegidas = st.multiselect(label="Filtrar por Ronda:", options=rondas_indice, default=rondas_indice)
with col_b:
    seleccion_indice = st.selectbox(label="Filtrar por Selección:",
                                    options=["Todas"] + sorted(selecciones_disponibles))

df_indice_f = df_indice[df_indice["ronda"].isin(rondas_elegidas)]
if seleccion_indice != "Todas":
    df_indice_f = df_indice_f[(df_indice_f["seleccion_local"] == seleccion_indice)
                              | (df_indice_f["seleccion_visitante"] == seleccion_indice)]

if df_indice_f.empty:
    st.warning("No hay partidos con esos filtros")
else:
    #Media del índice por árbitro (ordenada para que el más severo quede arriba)t
    media_arbitros = (df_indice_f.groupby("arbitro_partido")["indice"]
                      .agg(indice_medio="mean", partidos="count")
                      .reset_index().sort_values("indice_medio"))

    #Un punto por cada partido arbitrado
    fig5 = px.scatter(
        df_indice_f,
        x="indice",
        y="arbitro_partido",
        color="ronda",
        category_orders={"arbitro_partido": media_arbitros["arbitro_partido"].tolist(),
                         "ronda": rondas_indice},
        hover_name="partido",
        hover_data={"arbitro_partido": False, "ronda": True, "fecha_partido": True, "indice": ":.1f"},
        labels={"indice": "Índice de Intervención Arbitral", "arbitro_partido": "Árbitro", "ronda": "Ronda"},
        title="Índice de Intervención Arbitral por partido (rombo negro = media del árbitro)",
        height=max(500, 25 * len(media_arbitros) + 150),
    )
    fig5.update_traces(marker=dict(size=10, opacity=0.75))

    #Segundo scatter con las medias, y lo añadimos al primero (así no hace falta importar graph_objects)
    fig_media = px.scatter(media_arbitros, x="indice_medio", y="arbitro_partido", hover_data=["partidos"])
    fig_media.update_traces(marker=dict(symbol="diamond", size=14, color="black"),
                            name="Media del árbitro", showlegend=True)
    fig5.add_traces(fig_media.data)

    fig5.update_layout(margin=dict(t=50, b=20, l=20, r=20))
    st.plotly_chart(fig5, use_container_width=True)
