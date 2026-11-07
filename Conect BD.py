import base64
import getpass
import os
import sys

import pandas as pd
import requests
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL

# ================= CONFIGURA SOLO ESTO =================
# Se pueden cambiar con variables de entorno (DB_HOST, DB_PORT, DB_USER, DB_NAME, DB_PASS)
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "root")
DB_NAME = os.environ.get("DB_NAME", "nombre_de_tu_base")
REPO = "jhancarlossolanocalderon14-alt/ProyectoBaseDeDatos"   # "usuario/repo" (también acepta la URL completa)
CARPETA = "data"                     # carpeta dentro del repo donde se guardan los datos
TABLAS = None                        # None = todas (tablas y vistas); o una lista: ["estudiantes", "v_asistencia"]
EXCLUIR = {"usuario"}                # nunca se suben (cuentas de acceso)
COLUMNAS_PRIVADAS = {"password_hash", "password", "clave", "contrasena", "contraseña"}  # se quitan de cualquier tabla
# La clave de MySQL y el token de GitHub se piden al ejecutar (no quedan escritos en el archivo).
# ========================================================

# La API de GitHub necesita "usuario/repo", no la URL completa.
REPO = REPO.strip().removeprefix("https://").removeprefix("http://").removeprefix("github.com/")
REPO = REPO.removesuffix("/").removesuffix(".git")


def paso(texto):
    print(f"\n[{texto}]")


def fallar(texto):
    print(f"  ✖ {texto}")
    sys.exit(1)


# ---------- 1. Credenciales ----------
paso("1/4 Credenciales")
DB_PASS = os.environ.get("DB_PASS") or getpass.getpass("  Clave de MySQL (no se verá al escribirla): ")
TOKEN = os.environ.get("GITHUB_TOKEN") or getpass.getpass("  Token de GitHub (no se verá al pegarlo): ").strip()
if not TOKEN:
    fallar("No hay token de GitHub.")
HEAD = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"}

# ---------- 2. Base de datos ----------
paso("2/4 Conectando a MySQL")
# URL.create maneja bien claves con @, #, / y otros símbolos
url_bd = URL.create("mysql+pymysql", username=DB_USER, password=DB_PASS,
                    host=DB_HOST, port=DB_PORT, database=DB_NAME,
                    query={"charset": "utf8mb4"})
try:
    engine = create_engine(url_bd)
    insp = inspect(engine)  # aquí es donde realmente se conecta
    disponibles = insp.get_table_names() + insp.get_view_names()
except ModuleNotFoundError as e:
    fallar(f"Falta instalar: {e.name}. Ejecuta: pip install {e.name}")
except Exception as e:
    msg = str(e)
    if "cryptography" in msg:
        fallar("MySQL 8 exige el paquete 'cryptography'. Ejecuta: pip install cryptography")
    if "Access denied" in msg:
        fallar("Usuario o clave incorrectos (Access denied).")
    if "Unknown database" in msg:
        fallar(f"La base '{DB_NAME}' no existe. Revisa DB_NAME.")
    if "Can't connect" in msg or "timed out" in msg:
        fallar(f"No se pudo llegar al servidor {DB_HOST}:{DB_PORT}. ¿MySQL está encendido? (XAMPP/Workbench/servicio)")
    fallar(f"No se pudo conectar: {msg}")

if not disponibles:
    fallar(f"Conectó, pero la base '{DB_NAME}' no tiene tablas.")
tablas = TABLAS or disponibles
faltan = [t for t in tablas if t not in disponibles]
if faltan:
    fallar(f"No existen: {faltan}. Disponibles: {disponibles}")
excluidas = [t for t in tablas if t.lower() in EXCLUIR]
tablas = [t for t in tablas if t.lower() not in EXCLUIR]
if excluidas:
    print(f"  ⚠ Se omiten por seguridad: {excluidas}")
if not tablas:
    fallar("No queda ninguna tabla para subir.")
print(f"  ✔ Conectado. A subir: {tablas}")

# ---------- 3. Repositorio ----------
paso("3/4 Verificando el repositorio")
r = requests.get(f"https://api.github.com/repos/{REPO}", headers=HEAD, timeout=30)
if r.status_code == 401:
    fallar("Token inválido o vencido (401). Genera uno nuevo.")
if r.status_code == 404:
    fallar("Repo no encontrado (404). Revisa 'usuario/repo', o el token no incluye ese repo.")
if r.status_code != 200:
    fallar(f"GitHub respondió {r.status_code}: {r.json().get('message')}")
info = r.json()
BRANCH = info["default_branch"]
if not info.get("permissions", {}).get("push"):
    fallar("El token no tiene escritura. Necesita 'Contents: Read and write' sobre este repo.")
print(f"  ✔ Repo OK, rama: {BRANCH}")

# ---------- 4. Subir ----------
paso("4/4 Subiendo datos")
for tabla in tablas:
    with engine.connect() as con:
        df = pd.read_sql(text(f"SELECT * FROM `{tabla}`"), con)
    df = df.drop(columns=[c for c in df.columns if c.lower() in COLUMNAS_PRIVADAS])
    contenido = df.to_json(orient="records", force_ascii=False, date_format="iso", indent=2)
    ruta = f"{CARPETA}/{tabla}.json".strip("/")
    url = f"https://api.github.com/repos/{REPO}/contents/{ruta}"

    existente = requests.get(url, headers=HEAD, params={"ref": BRANCH}, timeout=30)
    payload = {
        "message": f"Actualiza {tabla}",
        "content": base64.b64encode(contenido.encode("utf-8")).decode(),
        "branch": BRANCH,
    }
    if existente.status_code == 200:
        payload["sha"] = existente.json()["sha"]

    r = requests.put(url, headers=HEAD, json=payload, timeout=60)
    if r.status_code in (200, 201):
        print(f"  ✔ {tabla}: {len(df)} filas → {ruta}")
    else:
        print(f"  ✖ {tabla}: {r.status_code} {r.json().get('message')}")

print("\nListo.")