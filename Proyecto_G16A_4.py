import json
import os
import time
from datetime import datetime

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from IPython.display import display
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Bloque 4 - Completamos los datos del Mundial con APIs
# Ejercicios 3 y 4: football-data.org (https://docs.football-data.org/general/v4/index.html)
# Ejercicio 7: mapa de los estadios con las coordenadas que saca coordenadas_estadios.py (ejercicio 6)
# Se ejecuta con: streamlit run Proyecto_G16A_4.py
# La primera vez descarga los datos de la API y los guarda en datos_api, las siguientes veces los lee de ahi y no
# gasta llamadas. Para ver como va la descarga se puede ejecutar antes con: python Proyecto_G16A_4.py

st.set_page_config(page_title="Bloque 4 - G16A", layout="wide")

# Usamos los Excel corregidos del Bloque 1 que ha subido el profe:
partidos = pd.read_excel("resultados_bloque1_profe/partidosWC26.xlsx")
partidos["ronda"] = partidos["ronda"].str.strip()  # "Quarter-finals " viene con un espacio al final

# Al principio probamos con API-Football, pero su plan gratis solo deja consultar las temporadas 2022 a 2024 y nos
# hace falta la de 2026, asi que usamos football-data.org, la otra API que permite el enunciado. Su plan gratis
# incluye el Mundial y las 5 grandes ligas, y deja hacer 10 llamadas por minuto
# Conexion como en clase, sesion con nuestro User-Agent y reintentos si el servidor falla:
clave_api = os.environ.get("FOOTBALL_DATA_KEY")  # La clave no va en el codigo, se lee de una variable de entorno
url_football = "https://api.football-data.org/v4"
carpeta_api = "datos_api"

os.makedirs(carpeta_api, exist_ok=True)

sesion = requests.Session()
sesion.headers.update({"User-Agent": "proyecto-adquisicion-g16a/1.0 (docencia, Comillas ICAI)"})
reintentos = Retry(total=3, backoff_factor=5, status_forcelist=[429, 500, 502, 503, 504])
sesion.mount("https://", HTTPAdapter(max_retries=reintentos))


def pedir_api(endpoint : str, parametros : dict, nombre_json : str) -> dict:
    '''Devuelve la respuesta de la API guardada en un JSON, y si todavia no existe hace la llamada y la guarda'''
    ruta = f'{carpeta_api}/{nombre_json}'
    if os.path.exists(ruta):  # Si ya la pedimos antes no gastamos otra llamada
        with open(ruta, encoding="utf-8") as fichero:
            return json.load(fichero)

    if clave_api is None:
        raise RuntimeError("Falta la variable de entorno FOOTBALL_DATA_KEY con la clave de football-data.org")

    time.sleep(7)  # El plan gratis solo deja 10 llamadas por minuto
    r = sesion.get(f'{url_football}/{endpoint}', headers={"X-Auth-Token": clave_api},
                   params=parametros, timeout=30)
    
    # Si algo va mal la API devuelve un codigo de error y un JSON con un "message" que explica el motivo:
    if r.status_code != 200:
        raise RuntimeError(f'Error {r.status_code} de football-data.org en {endpoint} {parametros}: {r.text[:300]}')
    
    respuesta = r.json()
    respuesta["extraido_en"] = datetime.now().isoformat(timespec="seconds")  # Guardamos cuando la sacamos. Lo de isoformat no lo sabia, se lo consulté a chatgpt
    
    with open(ruta, "w", encoding="utf-8") as fichero:
        json.dump(respuesta, fichero, ensure_ascii=False)
    print(f'{endpoint} {parametros} -> guardado en {ruta}')
    return respuesta


def traducir_posicion(posicion) -> str:
    '''Pasa la posicion que da la API (Goalkeeper, Centre-Back, Left Winger...) a las 4 que usamos nosotros'''
    if not isinstance(posicion, str):
        return "Sin posicion"
    if "Goalkeeper" in posicion:
        return "Portero"
    if "Back" in posicion or "Defence" in posicion:
        return "Defensa"
    if "Midfield" in posicion:
        return "Centrocampista"
    return "Delantero"  # Centre-Forward, Left Winger, Offence y parecidas


# Descarga de datos
# Con una sola llamada a /competitions/WC/teams vienen las 48 selecciones del Mundial con su plantilla, y cada
# jugador trae su fecha de nacimiento. Si a alguna seleccion no le viniera la plantilla la pedimos aparte:
mundial = pedir_api("competitions/WC/teams", {"season": 2026}, "mundial_2026_selecciones.json")
selecciones = mundial["teams"]
for i in range(len(selecciones)):
    if len(selecciones[i].get("squad", [])) == 0:
        equipo = pedir_api(f'teams/{selecciones[i]["id"]}', {}, f'seleccion_{selecciones[i]["id"]}.json')
        selecciones[i]["squad"] = equipo.get("squad", [])

# Con record_path sacamos una fila por jugador y con meta le pegamos el nombre de su seleccion. El meta_prefix hace
# falta porque los jugadores tambien tienen un campo "name" y si no chocarian:
jugadores_mundial = pd.json_normalize(selecciones, record_path="squad", meta=["name"], meta_prefix="seleccion_")
if len(jugadores_mundial) == 0:
    raise RuntimeError("football-data.org no ha devuelto ninguna plantilla del Mundial")

jugadores_mundial = jugadores_mundial.rename(columns={"id": "id_jugador", "name": "nombre", "position": "posicion","dateOfBirth": "fecha_nacimiento","seleccion_name": "seleccion"})
jugadores_mundial = jugadores_mundial[["id_jugador", "nombre", "seleccion", "posicion", "fecha_nacimiento"]]
jugadores_mundial = jugadores_mundial.drop_duplicates(subset="id_jugador")  # Que cada jugador cuente solo una vez
jugadores_mundial = jugadores_mundial[jugadores_mundial["posicion"] != "Coach"]  # En Senegal viene tambien el entrenador
jugadores_mundial["posicion"] = jugadores_mundial["posicion"].apply(traducir_posicion)

# Ahora las plantillas de las 5 grandes ligas, una llamada por liga. Pedimos la temporada 2025 (la 2025-26, la que
# acababa de terminar cuando se jugo el Mundial) y si el plan gratis no la diera, la actual:
ligas = {"Premier League": "PL", "LaLiga": "PD", "Bundesliga": "BL1", "Serie A": "SA", "Ligue 1": "FL1"}
lista_ligas = []

for liga, codigo in ligas.items():
    try:
        respuesta = pedir_api(f'competitions/{codigo}/teams', {"season": 2025}, f'liga_{codigo}_2025.json')

    except RuntimeError as error:
        print(f'{error}\n-> Pedimos la temporada actual de {liga}')
        respuesta = pedir_api(f'competitions/{codigo}/teams', {}, f'liga_{codigo}_actual.json')

    plantillas = pd.json_normalize(respuesta["teams"], record_path="squad", meta=["name"], meta_prefix="club_")
    plantillas["liga"] = liga
    lista_ligas.append(plantillas)

jugadores_ligas = pd.concat(lista_ligas, ignore_index=True)
jugadores_ligas = jugadores_ligas.rename(columns={"id": "id_jugador", "club_name": "club"})[["id_jugador", "club", "liga"]]
jugadores_ligas = jugadores_ligas.drop_duplicates(subset="id_jugador")  # Por si alguno sale en dos clubes

# Cada jugador tiene el mismo id en todas las competiciones de la API, asi que cruzamos por id y sabemos al momento
# quien del Mundial juega en las 5 grandes ligas, sin tener que comparar nombres:
jugadores_mundial = pd.merge(jugadores_mundial,
                             jugadores_ligas,
                             on="id_jugador",
                             how="left"
                             )
jugadores_mundial["liga"] = jugadores_mundial["liga"].fillna("Otras ligas")  # Los que no salen en ninguna de las 5
jugadores_mundial["en_5_ligas"] = jugadores_mundial["liga"] != "Otras ligas"

st.title("Bloque 4 - Datos del Mundial 2026 obtenidos via API")

# Ejercicio 3
jugadores_mundial["fecha_nacimiento"] = pd.to_datetime(jugadores_mundial["fecha_nacimiento"], errors="coerce")
sin_fecha = jugadores_mundial["fecha_nacimiento"].isna().sum()
nacimientos = jugadores_mundial.dropna(subset=["fecha_nacimiento"]).copy()  # Sin fecha no nos sirven, son muy pocos
nacimientos["mes"] = nacimientos["fecha_nacimiento"].dt.month
nacimientos["trimestre"] = "T" + nacimientos["fecha_nacimiento"].dt.quarter.astype(str)

st.header("Ejercicio 3 - Mes de nacimiento de los jugadores")
posicion_elegida = st.selectbox(label="Posicion",
                                options=["Todas", "Portero", "Defensa", "Centrocampista", "Delantero"])
df_nacimientos = nacimientos.copy()

if posicion_elegida != "Todas": # Claro para
    df_nacimientos = df_nacimientos[df_nacimientos["posicion"] == posicion_elegida]

meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
cuenta_meses = df_nacimientos.groupby("mes").size().reindex(range(1, 13), fill_value=0)  # Con reindex salen los 12 meses
df_meses = pd.DataFrame({"mes": meses, "jugadores": cuenta_meses.values})
df_meses["porcentaje"] = (100 * df_meses["jugadores"] / df_meses["jugadores"].sum()).round(1)

col1, col2 = st.columns(2)

with col1:
    fig1 = px.bar(df_meses, x="mes", y="porcentaje", text="porcentaje", hover_data=["jugadores"],
                  title=f'Jugadores por mes de nacimiento ({len(df_nacimientos)} jugadores)',
                  labels={"mes": "Mes de nacimiento", "porcentaje": "% de jugadores"}, height=500)
    fig1.add_hline(y=100 / 12, line_dash="dash", annotation_text="Si fuera uniforme (8.3%)")
    st.plotly_chart(fig1, width="stretch")

# Comparamos todos los jugadores con los que juegan en las 5 grandes ligas, para ver si entre los mejores hay
# todavia mas nacidos en los primeros meses:
nombres_trimestres = {"T1": "Ene-Mar", "T2": "Abr-Jun", "T3": "Jul-Sep", "T4": "Oct-Dic"}
grupos = {"Todos": df_nacimientos, "En las 5 grandes ligas": df_nacimientos[df_nacimientos["en_5_ligas"]]}

lista_trimestres = []


for grupo, df in grupos.items():
    cuenta = df.groupby("trimestre").size().reindex(["T1", "T2", "T3", "T4"], fill_value=0)
    df_grupo = pd.DataFrame({"trimestre": cuenta.index, "jugadores": cuenta.values})
    df_grupo["trimestre"] = df_grupo["trimestre"].replace(nombres_trimestres)
    df_grupo["porcentaje"] = 0.0
    if len(df) > 0:
        df_grupo["porcentaje"] = (100 * df_grupo["jugadores"] / len(df)).round(1)
    df_grupo["grupo"] = f'{grupo} ({len(df)})'
    lista_trimestres.append(df_grupo)

df_trimestres = pd.concat(lista_trimestres)


with col2:
    fig2 = px.bar(df_trimestres, x="trimestre", y="porcentaje", color="grupo", barmode="group",
                  text="porcentaje", hover_data=["jugadores"], title="Jugadores por trimestre de nacimiento",
                  labels={"trimestre": "Trimestre de nacimiento", "porcentaje": "% de jugadores",
                          "grupo": "Jugadores"}, height=500)
    fig2.add_hline(y=25, line_dash="dash", annotation_text="Si fuera uniforme (25%)")
    st.plotly_chart(fig2, width="stretch")


st.subheader("CONCLUSIONES")
st.markdown(
    "- Hay mas jugadores nacidos en los primeros meses que en los ultimos: el 28.8% nacio entre enero y marzo, en cambio el "
    "20.4% entre octubre y diciembre (359 vs 254, un 41% mas). Si las fechas estuvieran repartidas al azar "
    "cada trimestre tendria un 25%. Los meses con menos jugadores son noviembre (6.3%), diciembre (7.0%) y octubre "
    "(7.1%).\n"
    "- Es el efecto de la edad relativa: en las categorias inferiores los chavales se agrupan por generaciones, y "
    "el nacido en enero le lleva casi doce meses de desarrollo fisico al nacido en diciembre de su misma "
    "generacion. Por eso destaca antes, le eligen mas en las selecciones de cantera y entrena mas, y esa ventaja "
    "se arrastra hasta la elite.\n"
    "- Donde mas se nota es en los porteros (33% en el primer trimestre y 13.1% en el ultimo), seguramente "
    "porque los porteros son los mas altos de toda la vida. En delanteros y mediocentros la "
    "diferencia es menor.\n"
    "- Entre los que juegan en las 5 grandes ligas el efecto es parecido: el ultimo trimestre tiene el mismo "
    "20.4%, aunque el primer semestre sube un poco (57.3% y antes 55.2%). La ventaja ayuda a entrar en el "
    "futbol profesional, pero una vez dentro pesa menos.\n"
    "- Ojo, los nacimientos tampoco se reparten igual todos los meses en todos los paises, asi que el 8.3% por mes "
    "es una referencia aproximada. Aun asi una diferencia de 8 puntos entre el primer y el ultimo trimestre es "
    "demasiado grande para ser casualidad.")


# EJ 4

total_2026 = len(jugadores_mundial)
en_5_ligas_2026 = jugadores_mundial["en_5_ligas"].sum()

st.header("Ejercicio 4 - Jugadores del Mundial en las 5 grandes ligas")
st.markdown(f'**{en_5_ligas_2026} de {total_2026} jugadores** ({100 * en_5_ligas_2026 / total_2026:.1f}%) '
            f'jugaban en la Premier League, LaLiga, Bundesliga, Serie A o Ligue 1')

orden_ligas = ["Premier League", "LaLiga", "Bundesliga", "Serie A", "Ligue 1", "Otras ligas"]
colores_ligas = {"Premier League": "#307CD2", "LaLiga": "#2CC34F", "Bundesliga": "#95161A",
                 "Serie A": "#B6AE22", "Ligue 1": "#A823AA", "Otras ligas": "#5B73747A"}

df_ligas = (jugadores_mundial[jugadores_mundial["en_5_ligas"]].groupby("liga").size()
            .reset_index(name="jugadores").sort_values("jugadores", ascending=False))

# Los datos de 2018 y 2022 son los del enunciado:
historico = pd.DataFrame({"mundial": ["2018", "2022", "2026"], "selecciones": [32, 32, 48],
                          "jugadores_totales": [736, 831, total_2026], "jugadores_5_ligas": [385, 417, en_5_ligas_2026]})
historico["porcentaje"] = (100 * historico["jugadores_5_ligas"] / historico["jugadores_totales"]).round(1)
historico["etiqueta"] = (historico["porcentaje"].astype(str) + "% (" + historico["jugadores_5_ligas"].astype(str) + " de " + historico["jugadores_totales"].astype(str) + ")")

col3, col4 = st.columns(2)


with col3:
    fig3 = px.bar(df_ligas, x="liga", y="jugadores", text="jugadores", color="liga",
                  color_discrete_map=colores_ligas, title="Jugadores del Mundial 2026 por liga",
                  labels={"liga": "Liga", "jugadores": "Jugadores"}, height=450)
    fig3.update_layout(showlegend=False)
    st.plotly_chart(fig3, width="stretch")

with col4:
    fig4 = px.bar(historico, x="mundial", y="porcentaje", text="etiqueta",
                  title="% de jugadores en las 5 grandes ligas en cada Mundial",
                  labels={"mundial": "Mundial", "porcentaje": "% de jugadores"}, height=450)
    fig4.update_yaxes(range=[0, 100])
    st.plotly_chart(fig4, width="stretch")

# Reparto de cada seleccion entre las 5 ligas y el resto, ordenadas de mas a menos jugadores en las 5 grandes:
reparto = jugadores_mundial.groupby(["seleccion", "liga"]).size().reset_index(name="jugadores")
reparto["porcentaje"] = (100 * reparto["jugadores"]
                         / reparto.groupby("seleccion")["jugadores"].transform("sum")).round(1)

pct_seleccion = jugadores_mundial.groupby("seleccion")["en_5_ligas"].mean().sort_values(ascending=False)


fig5 = px.bar(reparto, x="porcentaje", y="seleccion", color="liga", orientation="h",
              hover_data=["jugadores"], color_discrete_map=colores_ligas,
              category_orders={"seleccion": list(pct_seleccion.index), "liga": orden_ligas},
              title="Reparto de los jugadores de cada seleccion por liga",
              labels={"porcentaje": "% de jugadores de la seleccion", "seleccion": "Seleccion",
                      "liga": "Liga"}, height=1300)
st.plotly_chart(fig5, width="stretch")


st.subheader("CONCLUSIONES")
st.markdown(
    f'- En el Mundial 2026, {en_5_ligas_2026} de los {total_2026} jugadores juegan en las 5 grandes ligas. En numero '
    f'absoluto son mas que nunca (385 en 2018 y 417 en 2022), pero en porcentaje bajan del 52.3% y el 50.2% al '
    f'{100 * en_5_ligas_2026 / total_2026:.1f}%.\n'
    "- La bajada se debe a que el Mundial pasa de 32 a 48 selecciones y con las 16 plazas nuevas entran mas "
    "selecciones de Asia, Concacaf, Oceania y Africa, que tienen pocos jugadores en estas ligas: Curazao, Panama, "
    "Irak, Iran y Catar no tienen ninguno, y Uzbekistan, Jordania, Cabo Verde, Nueva Zelanda, Sudafrica o Arabia "
    "Saudi solo uno. Ampliar el Mundial lo hace mas global, pero baja la proporcion de jugadores de las grandes "
    "ligas.\n"
    "- La Premier League es la liga con mas jugadores en el Mundial (159, un tercio de los 485), muy por delante de "
    "la Bundesliga (102), LaLiga (80), la Ligue 1 (78) y la Serie A (66). Es la liga que mas dinero mueve y ficha "
    "jugadores de todo el mundo.\n"
    "- Por selecciones hay dos extremos: Alemania, Espana e Inglaterra tienen 25 de 26 jugadores en las 5 grandes "
    "ligas y Francia, Suiza y Paises Bajos pasan del 84%. Algunas africanas como Senegal (74%) o Marruecos (62%) "
    "tienen mas que Brasil (50%), cuyos jugadores estan repartidos por muchas otras ligas.\n"
    "- De los anfitriones, Estados Unidos llega al 50%, pero Canada (23%) y Mexico (19%) se quedan muy por debajo, "
    "porque la mayoria de mexicanos juega en su propia liga.")



# EApartado 7
st.header("Ejercicio 7 - Estadios del Mundial")
if not os.path.exists("estadios_coordenadas.xlsx"):
    st.warning("Falta estadios_coordenadas.xlsx, hay que ejecutar antes: python coordenadas_estadios.py")
else:
    coordenadas = pd.read_excel("estadios_coordenadas.xlsx")

    # En el selector las rondas salen en castellano pero en los datos estan en ingles:
    rondas = {"Todas": "Todas", "Fase de grupos": "Group Stage", "Dieciseisavos": "Round of 32",
              "Octavos": "Round of 16", "Cuartos": "Quarter-finals", "Semifinales": "Semi-finals",
              "Tercer puesto": "Third-place match", "Final": "Final"}
    ronda_elegida = st.selectbox(label="Ronda", options=list(rondas.keys()))

    df_mapa = partidos.copy()
    if ronda_elegida != "Todas":
        df_mapa = df_mapa[df_mapa["ronda"] == rondas[ronda_elegida]].copy()
    df_mapa["goles"] = df_mapa["marcador_local"] + df_mapa["marcador_visitante"]  # Sin contar las tandas de penaltis

    por_estadio = (df_mapa.groupby(["estadio", "ciudad_partido"])
                   .agg(partidos=("index_partido", "count"), goles=("goles", "sum")).reset_index())
    por_estadio["goles_por_partido"] = (por_estadio["goles"] / por_estadio["partidos"]).round(2)
    por_estadio = pd.merge(por_estadio,
                           coordenadas[["estadio", "lat", "lon"]],
                           on="estadio",
                           how="left"
                           )

    # Usamos scatter_geo con scope "north america" en vez de scatter_map porque funciona en cualquier version de
    # plotly y no necesita cargar el mapa de calles:
    fig6 = px.scatter_geo(por_estadio, lat="lat", lon="lon", size="partidos", color="goles",
                          hover_name="estadio",
                          hover_data={"ciudad_partido": True, "partidos": True, "goles": True,
                                      "goles_por_partido": True, "lat": False, "lon": False},
                          color_continuous_scale="YlOrRd", size_max=40, scope="north america", height=650,
                          title=f'Partidos y goles por estadio - {ronda_elegida} (burbuja = partidos, color = goles)',
                          labels={"ciudad_partido": "Ciudad", "goles_por_partido": "Goles por partido"})
    fig6.update_geos(showcountries=True, countrycolor="gray", showsubunits=True, subunitcolor="lightgray",
                     showland=True, landcolor="#F4F1EA", showlakes=False)  # Fronteras de paises y de estados
    fig6.update_layout(margin=dict(t=50, b=10, l=10, r=10))
    st.plotly_chart(fig6, width="stretch")

    st.subheader("CONCLUSIONES")
    st.markdown(
        "- Estados Unidos sostiene el mundial: 82 de los 104 partidos y casi todas las eliminatorias, se nota quien manda. Mexico (13) y "
        "Canada (9) se quedan sobre todo con partidos de la fase de grupos, y Guadalajara solo acoge 2.\n"
        "- Al avanzar rondas el mapa se vacia hacia unos pocos estadios grandes de EEUU: las semifinales se juegan "
        "en Dallas y Atlanta, el tercer puesto en Miami y la final en el MetLife (Nueva York/Nueva Jersey).\n"
        "- Miami es el estadio con mas goles (30 en 9 partidos), en buena parte por el Francia 4-6 Inglaterra del "
        "tercer puesto. El MetLife empata en partidos (9) y suma 27 goles, con la final Espana 1-0 Argentina en la "
        "prorroga.\n"
        "- Por goles por partido destacan Vancouver (3.75) y Kansas City (3.57), y los mas cerrados fueron Houston "
        "(1.67) y Monterrey (1.80). Una burbuja grande (muchos partidos) no tiene por que ser la mas goleadora, "
        "por eso hay que mirar la burbuja y el color a la vez.")



# Resumen en la terminal para comprobar los resultados y sacar las conclusiones:
print("\n========== EJERCICIO 3 ==========")
print(f'Selecciones: {len(selecciones)} | jugadores: {total_2026} | sin fecha de nacimiento: {sin_fecha}')

resumen_meses = nacimientos.groupby("mes").size().reindex(range(1, 13), fill_value=0)

display(pd.DataFrame({"mes": meses, "jugadores": resumen_meses.values,
                      "porcentaje": (100 * resumen_meses.values / resumen_meses.sum()).round(1)}))
display(df_trimestres)

por_posicion = nacimientos.groupby(["posicion", "trimestre"]).size().reset_index(name="jugadores")
por_posicion["porcentaje"] = (100 * por_posicion["jugadores"]
                              / por_posicion.groupby("posicion")["jugadores"].transform("sum")).round(1)
display(por_posicion.pivot(index="posicion", columns="trimestre", values="porcentaje"))

print("\n========== EJERCICIO 4 ==========")
print(f'Jugadores de las 5 ligas descargados: {len(jugadores_ligas)}')
print(f'Jugadores del Mundial en las 5 grandes ligas: {en_5_ligas_2026} de {total_2026}')


display(df_ligas)
display(historico[["mundial", "jugadores_totales", "jugadores_5_ligas", "porcentaje"]])

print("Selecciones con mas y menos porcenatge en las 5 grandes ligas:")

display(pct_seleccion.mul(100).round(1).head(8))
display(pct_seleccion.mul(100).round(1).tail(8))

print("Jugadores por seleccion (deberian ser unos 26):")
print(jugadores_mundial.groupby("seleccion").size().describe())




