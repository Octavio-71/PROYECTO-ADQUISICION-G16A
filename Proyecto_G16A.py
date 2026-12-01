import pandas as pd
import numpy as np
import regex as re
from IPython.display import display
from sklearn.linear_model import LinearRegression


#Importación csv's
eurocopa_stats_df = pd.read_csv("datasetsWC26/2001eurocopa_fem_stats.csv", sep=",")
match_lineups_df = pd.read_csv("datasetsWC26/2026match_lineups.csv", sep=";")
match_register_df = pd.read_csv("datasetsWC26/2026match_register.csv", sep=";")
nationalteams_df = pd.read_csv("datasetsWC26/2026nationalteams.csv", sep=",")
player_stats_df = pd.read_csv("datasetsWC26/2026player_stats.csv", sep=";")
squads_and_players_df = pd.read_csv("datasetsWC26/2026squads_and_players.csv", sep=";")
index_referees_df = pd.read_csv("datasetsWC26/index_referees.csv", sep=";")
matches_mundial_202_df = pd.read_csv("datasetsWC26/matches_mundial202.csv", sep=",")
matches_mundial_2026_df = pd.read_csv("datasetsWC26/matches_mundial2026.csv",sep=";")
tournament_stages_df = pd.read_csv("datasetsWC26/tournament_stages.csv", sep=",")
worldcup_venues_df = pd.read_csv("datasetsWC26/worldcup_venues.csv", sep=";")

#Eurocopa stats
display(eurocopa_stats_df)
eurocopa_stats_df.info()
eurocopa_stats_df.shape

#Match lineups
display(match_lineups_df)
match_lineups_df.info()
match_lineups_df.shape

#Match register
display(match_register_df)
match_register_df.info()
match_register_df.shape

#National teams
display(nationalteams_df)
nationalteams_df.info()
nationalteams_df.shape

#Player stats
display(player_stats_df)
player_stats_df.info()
player_stats_df.shape

#Squads and players
display(squads_and_players_df)
squads_and_players_df.info()
squads_and_players_df.shape

#Index referees
display(index_referees_df)
index_referees_df.info()
index_referees_df.shape

#Matches mundial 202
display(matches_mundial_202_df)
matches_mundial_202_df.info()
matches_mundial_202_df.shape

#Matches mundial 2026
display(matches_mundial_2026_df)
matches_mundial_2026_df.info()
matches_mundial_2026_df.shape

#Tournament stages
display(tournament_stages_df)
tournament_stages_df.info()
tournament_stages_df.shape

#Worldcup venues
display(worldcup_venues_df)
worldcup_venues_df.info()
worldcup_venues_df.shape

partidos = pd.DataFrame({})
eventos = pd.DataFrame({})
jugadores = pd.DataFrame({})


#Datafrme de partidos
partidos = pd.merge(matches_mundial_2026_df[["match_id","date","stage_id",
                                             "home_team_id","away_team_id",
                                             "home_score","away_score","result_type",
                                             "home_penalty_score","away_penalty_score",
                                             "referee_id","venue_id"]],
                    worldcup_venues_df[["venue_id","stadium_name","city","country"]],
                    on="venue_id",
                    how="left"
                    ) #Especificamos que columna comparten y cual tiene preferencia.
partidos = partidos.rename(columns={"stadium_name" : "estadio",
                                    "city" : "ciudad_partido",
                                    "country" : "pais_partido",
                                    "date" : "fecha_partido"}
                    )

partidos = pd.merge(partidos,
                    tournament_stages_df[["stage_id","stage_name"]],
                    on="stage_id",
                    how="left"
                    ) #Nombres de estadios
partidos = partidos.rename(columns={"stage_name" : "ronda"})
partidos = pd.merge(partidos,
                    nationalteams_df[["team_id","team_name"]],
                    left_on="home_team_id",
                    right_on="team_id",
                    how="left"
                    ) #Seleccion local
partidos = partidos.rename(columns={"team_name" : "seleccion_local"})

partidos = pd.merge(partidos,
                    nationalteams_df[["team_id","team_name"]],
                    left_on="away_team_id",
                    right_on="team_id",
                    how="left"
                    ) #Seleccion visitante
partidos = partidos.rename(columns={"team_name" : "seleccion_visitante"})
# Tanto para la local como la visitante usamos left_on y right_on ya que la columna común no se llama igual.

partidos["result_type"] = partidos["result_type"].replace("Regular","NO").replace("Penalties","SI").replace("AET","SI") #Si el partido ha llegado a penalties, ha habido prorroga, usamos replace().

partidos["home_penalty_score"] = partidos["home_penalty_score"].fillna(0).astype(int) #Usamos fillna para cambiar los NaN por 0, pero se convierten en float y como queremos 0 y no 0.0, usamos astype() para cambiarlo a int.
partidos["away_penalty_score"] = partidos["away_penalty_score"].fillna(0).astype(int)
partidos = partidos.rename(columns={"home_penalty_score" : "penalty_local",
                         "away_penalty_score" : "penalty_visitante"
                         })

partidos = pd.merge(partidos,
                    index_referees_df[["referee_id","name"]],
                    on="referee_id",
                    how="left"
                    )
partidos = partidos.rename(columns={"name" : "arbitro_partido",
                                    "match_id" : "index_partido",
                                    "home_score" : "marcador_local",
                                    "away_score" : "marcador_visitante",
                                    "result_type" : "prorroga"
                                    })


partidos = partidos[["index_partido","fecha_partido","ronda","estadio",
                     "ciudad_partido","pais_partido","seleccion_local",
                     "seleccion_visitante","marcador_local","marcador_visitante",
                     "prorroga","penalty_local","penalty_visitante","arbitro_partido"]
                     ]
partidos = partidos.set_index("index_partido") #Declaramos indice a index_partido

display(partidos)

#Dataframe de jugadores
jugadores = pd.merge(player_stats_df,
                    nationalteams_df[["team_id","team_name"]],
                    on="team_id",
                    how="left"
                    )
jugadores = pd.merge(jugadores,
                     squads_and_players_df[["player_id","club_team"]],
                     on="player_id",
                     how="left"
                     )
jugadores = pd.merge(jugadores,
                    squads_and_players_df[["player_id","market_value_eur"]],
                    on="player_id",
                    how="left"
                    )
# Para contar los partidos que ha jugado cada equipo, usamos groupby junto a nunique().
partidos_jugados = match_lineups_df.groupby("team_id")[["match_id"]].nunique()

jugadores = pd.merge(jugadores,
                     partidos_jugados,
                     on="team_id",
                     how="left"
                     ) #Ahora match_id pasa a ser la cantidad de partidos que ha jugado cada equipo.




jugadores = jugadores[["player_name","team_name","club_team",
                       "match_id","position","market_value_eur",
                       "matches_played","minutes_played","goals",
                       "assists","shots","yellow_cards","red_cards",
                       "saves","goals_conceded","average_rating"]
                       ]

jugadores = jugadores.rename(columns={
    "player_name" : "nombre_jugador",
    "team_name" : "seleccion_nacional",
    "club_team" : "club_jugador",
    "match_id" : "partidos_seleccion", #No hay necesidad de cambiarlo a float, match_id era float.
    "position" : "posicion",
    "market_value_eur" : "valor_mercado",
    "matches_played" : "partidos_jugados",
    "minutes_played" : "minutos_jugados",
    "goals" : "goles",
    "assists" : "asistencias",
    "shots" : "tiros",
    "yellow_cards" : "tarjetas_amarillas",
    "red_cards" : "tarjetas_rojas",
    "saves" : "paradas",
    "goals_conceded" : "goles_concedidos",
    "average_rating" : "calificacion_media"
})
columnas_de_enteros = ["goles","asistencias","tiros",
                       "tarjetas_amarillas","tarjetas_rojas",
                       "paradas","goles_concedidos"] #Creamos array para agilizar.
jugadores[columnas_de_enteros] = jugadores[columnas_de_enteros].fillna(0).astype(int)

jugadores = jugadores.set_index("nombre_jugador")

display(jugadores)

#Dataframe de eventos
eventos = pd.merge(match_register_df,
                   player_stats_df[["player_id","player_name"]],
                   on="player_id",
                   how="left"
                   )
eventos = pd.merge(eventos,
                   nationalteams_df[["team_id","team_name"]],
                   on="team_id",
                   how="left"
                   ) #Al ya estar team_id en el DF, no hay que pasar por el jugador asociado...
eventos = eventos.rename(columns={
    "event_id" : "index_evento",
    "minute" : "minuto_evento",
    "player_name" : "nombre_jugador",
    "event_type" : "tipo_evento",
    "match_id" : "index_partido",
    "team_name" : "seleccion_evento"
})

eventos = eventos[["index_evento","minuto_evento","index_partido",
                   "nombre_jugador","tipo_evento","seleccion_evento"]
                   ].set_index("index_evento")

display(eventos)

#Limpieza de ficheros, empezando por partidos, primero lo visualizamos
partidos.shape
partidos.info()
#Podemos ver como el único problema con nulos surge en la columna de arbitros, todas las demás tienen 204 valores no nulos, 
#y como hemos visto con el .shape, el dataframe tiene esa cantidad de filas. Llegamos a la conclusión de que faltan dos arbitros.

partidos["arbitro_partido"].isna().value_counts()
#Como habiamos supuesto, hay dos partidos sin registro de arbitro, lo rellenaremos con "Desconocido".
partidos["arbitro_partido"] = partidos["arbitro_partido"].fillna("Desconocido")
partidos["arbitro_partido"].isna().value_counts()
partidos.duplicated().sum()
#Podemos ver que hay 100 filas duplicadas, lo que tiene sentido porque en el mundial de 
# 2026 se jugaron 104 partidos oficiales, y nuestro dataframe tenia 204 filas.
partidos = partidos.drop_duplicates()
partidos.duplicated().sum()
#Para tratar las anomalías, primero hay que encontrar casos incoherentes, 
# en primer lugar, verificaremos si hay algún partido de fase de grupos que haya 
# llegado a prorroga, ya que esto es imposible porque en fase de grupos el empate 
# vale como resultado.
partidos[["ronda","prorroga"]].value_counts()
#Podemos ver como ningún partido de fase ha acabado en prorroga.

#Verifiquemos que ninguna selección juege contra si misma.
partidos[partidos["seleccion_local"] == partidos["seleccion_visitante"]].size

#Marcadores no pueden ser negativos
negativos_local = partidos[partidos["marcador_local"] < 0].size
negativos_visitante = partidos[partidos["marcador_visitante"] < 0].size
print(negativos_local, negativos_visitante)

#No puede haber dos index_partido iguales
array = partidos.index.duplicated()
if True in array:
    print("coincidencia")
else:
    print("No hay id iguales")
#La salida de este código es: No hay id iguales

#La columna de fecha no la tocamos aún porque la modificaremos con regex

#Jugadores
jugadores.shape
jugadores.info()
#Hay nulos en valor_mercado y en calificación media, pero no los vamos a modificar aún,
#  lo haremos posteriormente con técnicas de imputación más avanzadas

jugadores.duplicated().sum()
jugadores = jugadores.drop_duplicates()
jugadores.duplicated().sum()

#Los valores de las estadísticas no pueden ser negativos
estadisticas = ["partidos_jugados","partidos_seleccion","minutos_jugados",
                "goles","asistencias","tiros","tarjetas_amarillas","tarjetas_rojas",
                "paradas","goles_concedidos"
                ]

error = False
for estadistica in estadisticas:
    if jugadores[jugadores[estadistica] < 0].size != 0:
        print(f"Negativos presentes en {estadistica}")
        error = True
        
if not error:
    print("Todo correcto")
#La salida es: Todo correcto

#Eventos
eventos.shape
eventos.info()
eventos[eventos["index_partido"].isna()]
eventos["index_partido"].isna().sum()

# Se puede observar como hay muchas filas con solo el dato de seleccion evento 
# y con un indice de evento negativo, hemos decidido desechar esa información ya 
# que no aporta nada.

eventos = eventos.dropna(subset=["minuto_evento", "index_partido",
                                 "nombre_jugador","tipo_evento"], how="all")
#Hemos creado un subset de todo menos la seleccion, y usando el how="all", le decimos a dropna, que para borrar una fila, todos los integrantes del subset deben de ser Nan.
eventos.shape

eventos["tipo_evento"].value_counts()
eventos = eventos.replace("Review VAR","VAR Review")
eventos["tipo_evento"].value_counts()


eventos[eventos["minuto_evento"] > 125]
#Como era de esperar, hay muchos datos por encima del 120, hemos filtrado a partir del 125,
# que ya el siguiente dato es en el minuto 301, que es una anomalía, para tratar a estos
# datos anómalos, lo que haremos será cambiarles el valor a Nan, para luego imputarlos como 
# los que de primeras venian vacíos.

eventos[eventos["minuto_evento"] < 0]
#Haremos lo mismo con los negativos

eventos.loc[eventos["minuto_evento"] < 0, "minuto_evento"] = np.nan
eventos.loc[eventos["minuto_evento"] > 125, "minuto_evento"] = np.nan

neg = eventos[eventos["minuto_evento"] < 0].size
dms = eventos[eventos["minuto_evento"] > 125].size

print(neg, dms) #Esta salida da 0 0

#Los datos que faltan en minuto_evento, los modificaremos más tarde con técnicas de imputación 
# por interpolación.

#Implementación de Regex para fechas
#Hemos decidido poner todas las fechas en formato corto siguiendo día/mes/año.
#Creamos una función para cambiar las fechas

meses = {"jun" : "06", "jul" : "07"} #El mundial solo se jugó en estos meses, no hace falta más

def unificar_fechas(fecha_df : str) -> str:
    fecha_limpia = fecha_df.strip()
    regex1 = re.compile(r"(\d{2})[-/,. ]*(\d{2})[-,/. ]*(\d{4})") #Fecha corta con separadores varios.
    if regex1.fullmatch(fecha_limpia):
        coincidencia = regex1.fullmatch(fecha_limpia)
        dia, mes, año = coincidencia.group(1), coincidencia.group(2), coincidencia.group(3)
        if len(dia) == 1:
            dia = f"0{dia}"
        if len(mes) == 1:
            mes = f"0{mes}"
        if len(año) == 2:
            año = f"20{año}"
        fecha_nueva = f"{dia}/{mes}/{año}"
        return fecha_limpia

    regex2 = re.compile(r"(\d{1,2})[-, ]+(\w+)[-, ]+(\d{2,4})") #Día mes y año 
    if regex2.fullmatch(fecha_limpia):
        coincidencia = regex2.fullmatch(fecha_limpia)
        dia, mes, año = coincidencia.group(1), coincidencia.group(2), coincidencia.group(3)
        if len(dia) == 1:
            dia = f"0{dia}"
        mes = mes.lower()[:3]
        mes = meses[mes]
        if len(año) == 2:
            año = f"20{año}"
        fecha_nueva = f"{dia}/{mes}/{año}"
        return(fecha_nueva)

    regex3 = re.compile(r"(\w+)[-, ]+(\d{1,2})[-, ]+(\d{2,4})") #Mes día y año
    if regex3.fullmatch(fecha_limpia):
        coincidencia = regex3.fullmatch(fecha_limpia)
        mes, dia, año = coincidencia.group(1), coincidencia.group(2), coincidencia.group(3)
        if len(dia) == 1:
            dia = f"0{dia}"
        mes = mes.lower()[:3]
        mes = meses[mes]
        if len(año) == 2:
            año = f"20{año}"
        fecha_nueva = f"{dia}/{mes}/{año}"
        return(fecha_nueva)

    regex4 = re.compile(r"(\d{4})[-, ]+(\d{1,2})[-, ]+(\d{1,2})([0-9a-zA-Z:]*)") #Con hora
    if regex4.fullmatch(fecha_limpia):
        coincidencia = regex4.fullmatch(fecha_limpia)
        año, mes, dia = coincidencia.group(1), coincidencia.group(2), coincidencia.group(3)
        if len(dia) == 1:
            dia = f"0{dia}"
        if len(mes) == 1:
            mes = f"0{mes}"
        if len(año) == 2:
            año = f"20{año}"
        fecha_nueva = f"{dia}/{mes}/{año}"
        return(fecha_nueva)
    

    regex5 = re.compile(r"(\d{1,2}) de (\w+) de (\d{2,4})") #Fecha larga
    if regex5.fullmatch(fecha_limpia):
        coincidencia = regex5.fullmatch(fecha_limpia)
        dia, mes, año = coincidencia.group(1), coincidencia.group(2), coincidencia.group(3)
        if len(dia) == 1:
            dia = f"0{dia}"
        mes = mes.lower()[:3]
        mes = meses[mes]
        if len(año) == 2:
            año = f"20{año}"
        fecha_nueva = f"{dia}/{mes}/{año}"
        return(fecha_nueva)

partidos["fecha_partido"] = partidos["fecha_partido"].apply(unificar_fechas) #Le aplicamos la función
display(partidos)

#Imputación de datos
#Valor de mercado
#Antes de imputar, miramos como están distribuidos los valores de mercado.

jugadores["valor_mercado"].describe()

#El máximo de 200 M€ es posible (Lamine Yamal y Haaland), pero hay un mínimo de 0, 
# y ningún jugador de un mundial vale 0 €. Veamos cuántos hay.

jugadores[jugadores["valor_mercado"] == 0]
#Solo hay uno, lo pasamos a NaN para que se impute junto con los demás.

jugadores.loc[jugadores["valor_mercado"] == 0, "valor_mercado"] = np.nan
jugadores["valor_mercado"].isna().value_counts()
#Ahora rellenamos los NaN con la media de valor de mercado de la selección del jugador.

media_seleccion = jugadores.groupby("seleccion_nacional")["valor_mercado"].transform("mean") #Con transform cada jugador tiene al lado la media de su selección
jugadores["valor_mercado"] = jugadores["valor_mercado"].fillna(media_seleccion).round(4) #Redondeamos a 4 decimales como el resto de valores
jugadores["valor_mercado"].isna().value_counts()
jugadores["valor_mercado"].describe()
#Ya no quedan nulos. La media pasa de 15.77 a 15.63 y la mediana de 6.54 a 6.63, así que
# la imputación apenas cambia la distribución. Usamos la media de la selección y no la media
# global porque el valor de mercado depende mucho del país (no vale lo mismo un jugador de 
# Francia que uno de Curaçao).

#Calificación media
jugadores["calificacion_media"].describe()
#Hay calificaciones de 0, que no tiene sentido en una escala del 0 al 10 para un jugador que ha jugado.
# Miramos quiénes son.

jugadores[jugadores["calificacion_media"] == 0][["posicion","minutos_jugados","calificacion_media"]]
#Son 18 jugadores que han jugado 1 o 2 minutos, por lo que el 0 significa que no se les llegó a puntuar. 
# Los pasamos a NaN para imputarlos.

jugadores.loc[jugadores["calificacion_media"] == 0, "calificacion_media"] = np.nan
jugadores["calificacion_media"].isna().value_counts()
#Como aconseja el enunciado, separamos a los porteros del resto, ya que a un portero se le valora por 
# paradas y goles concedidos y a un jugador de campo por goles y asistencias. Miramos la correlación de
# cada estadística con la calificación.

porteros = jugadores["posicion"] == "GK"
campo = jugadores["posicion"] != "GK"

jugadores[porteros][["paradas","goles_concedidos","tarjetas_amarillas","tarjetas_rojas","calificacion_media"]].corr()["calificacion_media"]

jugadores[campo][["goles","asistencias","tarjetas_amarillas","tarjetas_rojas","calificacion_media"]].corr()["calificacion_media"]

#En los porteros la variable que más se relaciona con la calificación son las paradas (0.49), y los goles concedidos tienen una relación negativa (-0.12), 
#que tiene sentido. Las tarjetas rojas salen NaN porque ningún portero con calificación ha visto una roja, así que esa columna no aporta nada y la quitamos.
# En los jugadores de campo lo que más pesa son los goles (0.49) y las asistencias (0.34), y las tarjetas apenas influyen.

#Entrenamos una regresión lineal para cada grupo con los jugadores que sí tienen calificación, y con ella predecimos la de los que no la tienen.

variables_porteros = ["paradas","goles_concedidos","tarjetas_amarillas"]
variables_campo = ["goles","asistencias","tarjetas_amarillas","tarjetas_rojas"]

#Porteros
train_porteros = jugadores[porteros].dropna(subset=["calificacion_media"]) #Solo los que tienen calificación sirven para entrenar
modelo_porteros = LinearRegression().fit(train_porteros[variables_porteros], train_porteros["calificacion_media"])

mask_porteros = porteros & jugadores["calificacion_media"].isna() #Porteros a los que les falta la calificación
jugadores.loc[mask_porteros, "calificacion_media"] = modelo_porteros.predict(jugadores.loc[mask_porteros, variables_porteros])

#Jugadores de campo
train_campo = jugadores[campo].dropna(subset=["calificacion_media"])
modelo_campo = LinearRegression().fit(train_campo[variables_campo], train_campo["calificacion_media"])

mask_campo = campo & jugadores["calificacion_media"].isna()
jugadores.loc[mask_campo, "calificacion_media"] = modelo_campo.predict(jugadores.loc[mask_campo, variables_campo])

jugadores["calificacion_media"] = jugadores["calificacion_media"].round(2) #Dos decimales como el resto de calificaciones
jugadores["calificacion_media"].isna().value_counts()


jugadores["calificacion_media"].describe()

#Ya no quedan nulos y todas las calificaciones están entre 3.70 y 8.79. La desviación típica baja bastante (de 1.02 a 0.37),
#  en parte porque hemos quitado los ceros y en parte porque la correlación de la calificación con estas estadísticas no es muy alta,
#  así que la regresión da valores bastante cercanos a la media de cada grupo. Además, muchos de los jugadores imputados no han llegado
#  a jugar, por lo que todas sus estadísticas son 0 y la regresión les pone casi la misma nota a todos.

#Minuto del evento
#Antes de interpolar hay que fijarse en una cosa. Cuando pusimos a NaN los minutos anómalos (999, 500, 420...), esas filas eran copias de 
#eventos que ya existían, con el mismo index_evento pero con el minuto mal. Además, en eventos todavía no habíamos quitado duplicados. Miramos 
# cuántos index_evento se repiten.

eventos.index.duplicated().sum()
eventos.loc[[17, 138, 206, 698]]
#Por eso no nos sirve drop_duplicates() sin más como en partidos y jugadores, porque estas filas no son iguales (una tiene el minuto y la otra NaN).
#  Además drop_duplicates() solo mira las columnas, y nos borraría eventos distintos que coinciden en todo, como los dos goles de Mahrez en el 
# partido 68 que tienen distinto index_evento. Lo que hacemos es ordenar por minuto para que los NaN queden al final y quedarnos con la primera 
# aparición de cada index_evento.

eventos = eventos.reset_index() #Pasamos index_evento a columna para poder usarlo en drop_duplicates
eventos = eventos.sort_values("minuto_evento") #Los NaN se quedan al final, así nos quedamos con la fila que sí tiene minuto
eventos = eventos.drop_duplicates(subset="index_evento", keep="first")
eventos = eventos.set_index("index_evento").sort_index()

eventos.index.duplicated().sum()

eventos.shape
eventos["minuto_evento"].isna().value_counts()
#Para interpolar, los eventos de cada partido tienen que estar ordenados en el tiempo. Los hemos ordenado por index_evento, así que comprobamos
# que en cada partido los minutos que conocemos van en orden.

desordenados = 0
for partido in eventos["index_partido"].unique():
    minutos = eventos[eventos["index_partido"] == partido]["minuto_evento"].dropna()
    if not minutos.is_monotonic_increasing: #Comprueba que cada minuto es mayor o igual que el anterior
        desordenados += 1

print(f"Partidos desordenados: {desordenados}")

#Ningún partido está desordenado, así que el orden de index_evento es el orden en el que pasan los eventos. Ahora interpolamos partido a partido
#  para no mezclar minutos de partidos distintos. Usamos interpolate("linear"), que calcula el minuto que falta con una recta entre el evento anterior 
# y el siguiente, y bfill() para cuando el que falta es el primer evento del partido, ya que no tiene ninguno antes. Si el que falta es el último, 
# interpolate ya lo rellena con el último minuto conocido.

for partido in eventos["index_partido"].unique():
    filtro = eventos["index_partido"] == partido
    eventos.loc[filtro, "minuto_evento"] = eventos.loc[filtro, "minuto_evento"].interpolate("linear").bfill()

eventos["minuto_evento"] = eventos["minuto_evento"].round().astype(int) #Los minutos son enteros
eventos["minuto_evento"].isna().value_counts()

#Por último, index_partido venía como float (1.0, 2.0...), lo cambiamos a entero.

eventos["index_partido"] = eventos["index_partido"].astype(int)
eventos.info()

#Exportación a Excel
partidos.to_excel("partidosWC26.xlsx")
eventos.to_excel("eventosWC26.xlsx")
jugadores.to_excel("jugadoresWC2026.xlsx")

