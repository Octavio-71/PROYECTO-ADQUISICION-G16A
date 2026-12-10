import re
import sys
import time
from datetime import datetime

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Ejercicio 6 - Coordenadas de los estadios con OpenStreetMap
# Lee un Excel con nombres de estadios y saca la latitud y longitud de cada uno
# La API v0.6 de OpenStreetMap sirve para leer y editar el mapa a partir de identificadores (nodos, vias...),
# pero no busca por nombre. Para eso OpenStreetMap tiene su propio buscador, Nominatim
# (https://nominatim.org/release-docs/latest/api/Search/), que no pide clave pero si un User-Agent y como mucho
# una peticion por segundo
#
# Uso: python coordenadas_estadios.py [excel_entrada] [excel_salida]
# Si no se le pasa nada lee estadios_WC26.xlsx (columnas estadio, ciudad y pais) y guarda estadios_coordenadas.xlsx

cabeceras = {"User-Agent": "proyecto-adquisicion-g16a/1.0 (docencia, Comillas ICAI)"}
sesion = requests.Session()
sesion.headers.update(cabeceras)
reintentos = Retry(total=3, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])  # Si tarda o falla lo vuelve a intentar
sesion.mount("https://", HTTPAdapter(max_retries=reintentos))

url_nominatim = "https://nominatim.openstreetmap.org/search"
paises_iso = {"MEX": "mx", "USA": "us", "CAN": "ca"}  # Nominatim filtra por pais con el codigo de 2 letras


def buscar_lugar(consulta : str, pais : str) -> dict:
    '''Devuelve el primer resultado de Nominatim para la consulta, o None si no encuentra nada'''
    parametros = {"q": consulta, "format": "json", "limit": 1}
    if pais in paises_iso:
        parametros["countrycodes"] = paises_iso[pais]
    time.sleep(1)  # Nominatim no deja hacer mas de una peticion por segundo
    # Si aun con los reintentos falla la conexion no paramos todo el script, damos ese intento por perdido:
    try:
        r = sesion.get(url_nominatim, params=parametros, timeout=30)
        r.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f'Fallo buscando "{consulta}": {type(e).__name__}')
        return None
    resultados = r.json()
    if len(resultados) == 0:
        return None
    return resultados[0]


def en_norteamerica(lat : float, lon : float) -> bool:
    '''Comprueba que unas coordenadas caen en Norteamerica'''
    return 14 <= lat <= 60 and -170 <= lon <= -50


excel_entrada = "estadios_WC26.xlsx"
excel_salida = "estadios_coordenadas.xlsx"

# Si le pasamos otros ficheros por la terminal usamos esos:
if len(sys.argv) > 1:
    excel_entrada = sys.argv[1]
if len(sys.argv) > 2:
    excel_salida = sys.argv[2]

estadios = pd.read_excel(excel_entrada)

# Ciudad y pais son opcionales, si el Excel no los trae se busca solo con el nombre:
if "ciudad" not in estadios.columns:
    estadios["ciudad"] = ""
if "pais" not in estadios.columns:
    estadios["pais"] = ""
estadios["ciudad"] = estadios["ciudad"].fillna("")
estadios["pais"] = estadios["pais"].fillna("").astype(str).str.strip().str.upper()  # En los datos viene "usa" y "USA"

estadios["lat"] = None
estadios["lon"] = None
estadios["nombre_osm"] = ""
estadios["consulta"] = ""

for i in range(len(estadios)):
    estadio = estadios.loc[i, "estadio"]

    # El nombre de verdad va entre parentesis ("Toronto Stadium (BMO Field)"), lo sacamos con una regex:
    nombre_real = estadio
    coincidencia = re.search(r"\((.+)\)", estadio)
    if coincidencia:
        nombre_real = coincidencia.group(1)

    # Probamos de la consulta mas concreta a la mas general hasta que una funcione, y si sale algo fuera de
    # Norteamerica lo descartamos (hay estadios con el mismo nombre en otros paises):
    intentos = [f'{nombre_real}, {estadios.loc[i, "ciudad"]}', nombre_real, estadio]
    resultado = None
    n = 0
    while resultado is None and n < len(intentos):
        resultado = buscar_lugar(intentos[n], estadios.loc[i, "pais"])
        if resultado is not None and not en_norteamerica(float(resultado["lat"]), float(resultado["lon"])):
            resultado = None
        n += 1

    if resultado is None:
        print(f'NO ENCONTRADO: {estadio}')
    else:
        estadios.loc[i, "lat"] = float(resultado["lat"])
        estadios.loc[i, "lon"] = float(resultado["lon"])
        estadios.loc[i, "nombre_osm"] = resultado["display_name"]
        estadios.loc[i, "consulta"] = intentos[n - 1]
        print(f'{estadio} -> ({float(resultado["lat"]):.4f}, {float(resultado["lon"]):.4f}) | {resultado["display_name"][:70]}')

estadios["extraido_en"] = datetime.now().isoformat(timespec="seconds")  # Como en clase, guardamos cuando se sacaron
estadios.to_excel(excel_salida, index=False)
print(f'\nGuardado en {excel_salida}: {estadios["lat"].notna().sum()} de {len(estadios)} estadios con coordenadas')
