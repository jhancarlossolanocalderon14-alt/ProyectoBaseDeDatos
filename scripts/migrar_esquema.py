"""Pasa la base `uni_alert` de la estructura anterior (versión 6) a la versión 7, sin perder datos.

Uso:
    python scripts/migrar_esquema.py                  # PRUEBA: copia uni_alert en uni_alert_prueba
    python scripts/migrar_esquema.py --aplicar        # migra uni_alert (deja un respaldo)
    python scripts/migrar_esquema.py --crear uni_alert_demo --demo   # base nueva con datos demo

Modo prueba: crea la base de destino con database/uni_alert.sql y copia los datos con
INSERT ... SELECT. La base de origen solo se lee. Sirve para revisar el resultado (por ejemplo
con DB_NAME=uni_alert_prueba python app.py) antes de migrar la base real.

Modo --aplicar:
1. Valida el origen; si algo no cabe en la estructura nueva, se detiene sin tocar nada.
2. Ensaya la migración completa en uni_alert_prueba.
3. Guarda un volcado con mysqldump en instance/respaldos/ (si mysqldump está disponible).
4. Mueve las tablas actuales a la base uni_alert_respaldo_<fecha>, crea la estructura nueva
   en uni_alert y copia los datos desde el respaldo.
Si algo falla en el paso 4, devuelve las tablas originales a uni_alert.

La conexión usa las mismas variables que la aplicación: DB_HOST, DB_PORT, DB_USER, DB_PASS, DB_NAME.
"""

import argparse
import datetime
import os
import re
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import mysql.connector  # noqa: E402

from riskmap.config import BASE_DATOS  # noqa: E402

ESQUEMA = RAIZ / "database" / "uni_alert.sql"
DATOS_DEMO = RAIZ / "database" / "datos_demo.sql"
VERSION = 7
MODO_ESTRICTO = "STRICT_ALL_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION"
TABLAS_V6 = ("programa", "periodo", "asignatura", "usuario", "docente", "grupo", "estudiante",
             "matricula", "calificacion", "inasistencia", "regla_alerta", "nivel_riesgo")
NOMBRE_VALIDO = re.compile(r"[A-Za-z0-9_]{1,64}")


class MigracionError(Exception):
    """Algo impide migrar; el mensaje explica qué y cómo resolverlo."""


# ---------- Ejecución de scripts SQL ----------
def sentencias(texto):
    """Divide un script SQL en sentencias. Respeta comillas, comentarios y DELIMITER (triggers)."""
    resultado, actual = [], []
    delimitador, comilla = ";", None
    i, n, inicio_linea = 0, len(texto), True
    while i < n:
        if inicio_linea and comilla is None and not "".join(actual).strip():
            cambio = re.match(r"[ \t]*DELIMITER[ \t]+(\S+)[ \t]*(?:\r?\n|$)", texto[i:], re.I)
            if cambio:
                delimitador = cambio.group(1)
                i += cambio.end()
                continue
        caracter = texto[i]
        if comilla:
            actual.append(caracter)
            if caracter == "\\" and comilla != "`" and i + 1 < n:
                actual.append(texto[i + 1])
                i += 2
                continue
            if caracter == comilla:
                comilla = None
        elif caracter in "'\"`":
            comilla = caracter
            actual.append(caracter)
        elif texto.startswith("--", i) and (i + 2 >= n or texto[i + 2] in " \t\r\n"):
            fin = texto.find("\n", i)
            i = n if fin < 0 else fin
            continue
        elif texto.startswith("/*", i):
            fin = texto.find("*/", i + 2)
            i = n if fin < 0 else fin + 2
            continue
        elif texto.startswith(delimitador, i):
            sentencia = "".join(actual).strip()
            if sentencia:
                resultado.append(sentencia)
            actual = []
            i += len(delimitador)
            inicio_linea = False
            continue
        else:
            actual.append(caracter)
        inicio_linea = caracter == "\n"
        i += 1
    if "".join(actual).strip():
        resultado.append("".join(actual).strip())
    return resultado


def ejecutar_script(cursor, ruta, base):
    """Ejecuta el script en `base`, ignorando sus CREATE DATABASE y USE (la base la elige el llamador)."""
    cursor.execute(f"USE `{base}`")
    for sentencia in sentencias(ruta.read_text(encoding="utf-8")):
        if re.match(r"(CREATE\s+DATABASE|USE)\b", sentencia, re.I):
            continue
        cursor.execute(sentencia)
        if cursor.with_rows:
            cursor.fetchall()  # p. ej. el SELECT de comprobación de datos_demo.sql


def conectar_servidor():
    datos = {clave: valor for clave, valor in BASE_DATOS.items() if clave != "database"}
    conexion = mysql.connector.connect(**{**datos, "sql_mode": MODO_ESTRICTO, "charset": "utf8mb4"})
    conexion.autocommit = True
    return conexion


def nombre_base(nombre):
    if not NOMBRE_VALIDO.fullmatch(nombre):
        raise MigracionError(f"Nombre de base no válido: {nombre!r}")
    return nombre


def existe_base(cursor, base):
    cursor.execute("SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name = %s", (base,))
    return cursor.fetchone()[0] > 0


def tablas_de(cursor, base, tipo="BASE TABLE"):
    cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = %s AND table_type = %s",
                   (base, tipo))
    return {fila[0] for fila in cursor.fetchall()}


def uno(cursor, sql, parametros=()):
    cursor.execute(sql, parametros)
    return cursor.fetchone()[0]


def crear_base(cursor, base, datos_demo=False):
    """Base nueva con la estructura v7 (y los datos demo si se piden)."""
    if existe_base(cursor, base):
        raise MigracionError(f"La base `{base}` ya existe. Bórrala o elige otro nombre.")
    cursor.execute(f"CREATE DATABASE `{base}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_spanish_ci")
    ejecutar_script(cursor, ESQUEMA, base)
    if datos_demo:
        ejecutar_script(cursor, DATOS_DEMO, base)


# ---------- Validación del origen ----------
def validar_origen(cursor, origen):
    """Comprueba que los datos de la versión 6 caben en la 7. Devuelve los docentes que se omitirán.

    Lanza MigracionError con todos los problemas encontrados si alguno impide migrar."""
    if not existe_base(cursor, origen):
        raise MigracionError(f"No existe la base `{origen}`.")
    tablas = tablas_de(cursor, origen)
    if "version_esquema" in tablas:
        raise MigracionError(f"`{origen}` ya tiene la estructura nueva (tabla version_esquema).")
    faltan = [t for t in TABLAS_V6 if t not in tablas]
    if faltan:
        raise MigracionError(f"A `{origen}` le faltan tablas de la versión 6: {', '.join(faltan)}. "
                             "Aplica antes las migraciones antiguas (están en el historial de git).")
    o = f"`{origen}`"
    problemas = []

    def revisar(sql, mensaje):
        cursor.execute(sql)
        filas = cursor.fetchall()
        if filas:
            problemas.append(f"{mensaje}: {', '.join(str(f[0]) for f in filas[:10])}")

    revisar(f"SELECT nombre FROM {o}.periodo WHERE nombre NOT REGEXP '^[0-9]{{4}}-[1-3]$'",
            "Periodos sin el formato AAAA-N (N de 1 a 3)")
    revisar(f"SELECT DISTINCT rol FROM {o}.usuario WHERE rol NOT IN ('docente','director_programa','administrador')",
            "Roles desconocidos")
    revisar(f"SELECT correo FROM {o}.usuario WHERE rol = 'director_programa' AND id_programa IS NULL",
            "Directores sin programa")
    for tabla, columna in (("programa", "cod_programa"), ("asignatura", "cod_asignatura"), ("grupo", "cod_grupo"),
                           ("docente", "cod_docente"), ("estudiante", "cod_estudiante")):
        revisar(f"SELECT {columna} FROM {o}.{tabla} WHERE CHAR_LENGTH({columna}) > 20",
                f"Códigos de {tabla} de más de 20 caracteres")
    revisar(f"SELECT correo FROM {o}.estudiante WHERE correo IS NOT NULL GROUP BY correo HAVING COUNT(*) > 1",
            "Correos de estudiante repetidos")
    revisar(f"SELECT nombre FROM {o}.programa GROUP BY nombre HAVING COUNT(*) > 1", "Programas con el mismo nombre")
    revisar(f"SELECT nombre FROM {o}.asignatura GROUP BY id_programa, nombre HAVING COUNT(*) > 1",
            "Asignaturas repetidas en un programa")
    revisar(f"SELECT a.cod_asignatura FROM {o}.asignatura a JOIN {o}.programa p USING (id_programa) "
            "WHERE a.semestre > p.cantidad_semestres", "Asignaturas en un semestre mayor que los del programa")
    revisar(f"SELECT id_inasistencia FROM {o}.inasistencia WHERE semana NOT BETWEEN 1 AND 30 OR cantidad < 0",
            "Inasistencias con semana fuera de 1 a 30 o cantidad negativa")

    # Las reglas y los niveles se guardarán solo con su mínimo: deben ser rangos contiguos.
    cursor.execute(f"SELECT indicador, valor_minimo, valor_maximo FROM {o}.regla_alerta ORDER BY indicador, valor_minimo")
    reglas = {}
    for indicador, minimo, maximo in cursor.fetchall():
        reglas.setdefault(indicador, []).append((minimo, maximo))
    for indicador, rangos in reglas.items():
        esperado = [siguiente[0] for siguiente in rangos[1:]] + [None]
        if [maximo for _, maximo in rangos] != esperado:
            problemas.append(f"Las reglas de «{indicador}» no son contiguas (cada máximo debe ser el mínimo de la "
                             "siguiente y la última sin tope); corrígelas en el admin antes de migrar")
    cursor.execute(f"SELECT puntaje_minimo, puntaje_maximo FROM {o}.nivel_riesgo ORDER BY puntaje_minimo")
    niveles = cursor.fetchall()
    if [maximo for _, maximo in niveles] != [siguiente[0] - 1 for siguiente in niveles[1:]] + [100]:
        problemas.append("Los niveles de riesgo no son contiguos (cada máximo debe ser el mínimo del siguiente "
                         "menos 1 y el último 100)")

    # Docentes que no son una cuenta con rol docente: se omiten si no tienen grupos.
    cursor.execute(f"""SELECT d.id_docente, d.cod_docente, d.nombre, u.rol,
                              (SELECT COUNT(*) FROM {o}.grupo g WHERE g.id_docente = d.id_docente)
                       FROM {o}.docente d LEFT JOIN {o}.usuario u ON u.id_usuario = d.id_usuario
                       WHERE u.rol IS NULL OR u.rol <> 'docente'""")
    omitidos = cursor.fetchall()
    con_grupos = [f"{cod} ({nombre})" for _, cod, nombre, _, grupos in omitidos if grupos]
    if con_grupos:
        problemas.append("Docentes sin una cuenta con rol Docente que tienen grupos asignados (asígnales una "
                         f"cuenta docente o reasigna sus grupos): {', '.join(con_grupos)}")
    if problemas:
        raise MigracionError("No se puede migrar todavía:\n  - " + "\n  - ".join(problemas))
    return omitidos


# ---------- Copia de datos ----------
COPIAS = (
    ("programa", "id_programa, cod_programa, nombre, cantidad_semestres",
     "SELECT id_programa, cod_programa, nombre, cantidad_semestres FROM {o}.programa"),
    ("periodo", "id_periodo, anio, numero",
     "SELECT id_periodo, CAST(SUBSTRING_INDEX(nombre, '-', 1) AS UNSIGNED), "
     "CAST(SUBSTRING_INDEX(nombre, '-', -1) AS UNSIGNED) FROM {o}.periodo"),
    ("asignatura", "id_asignatura, cod_asignatura, nombre, id_programa, semestre",
     "SELECT id_asignatura, cod_asignatura, nombre, id_programa, semestre FROM {o}.asignatura"),
    ("usuario", "id_usuario, nombre, correo, password_hash, rol, id_programa",
     "SELECT id_usuario, nombre, correo, password_hash, rol, id_programa FROM {o}.usuario"),
    ("docente", "id_docente, cod_docente, id_usuario",
     "SELECT d.id_docente, d.cod_docente, d.id_usuario FROM {o}.docente d "
     "JOIN {o}.usuario u ON u.id_usuario = d.id_usuario WHERE u.rol = 'docente'"),
    ("grupo", "id_grupo, cod_grupo, nombre, id_periodo, id_asignatura, id_docente",
     "SELECT id_grupo, cod_grupo, nombre, id_periodo, id_asignatura, id_docente FROM {o}.grupo"),
    ("estudiante", "id_estudiante, cod_estudiante, id_programa, nombre, correo",
     "SELECT id_estudiante, cod_estudiante, id_programa, nombre, correo FROM {o}.estudiante"),
    ("matricula", "id_matricula, id_grupo, id_estudiante, porcentaje_inasistencia",
     "SELECT id_matricula, id_grupo, id_estudiante, porcentaje_inasistencia FROM {o}.matricula"),
    ("calificacion", "id_calificacion, id_matricula, id_corte, nota",
     "SELECT id_calificacion, id_matricula, corte, nota FROM {o}.calificacion"),
    ("inasistencia", "id_inasistencia, id_matricula, semana, cantidad",
     "SELECT id_inasistencia, id_matricula, semana, cantidad FROM {o}.inasistencia"),
    # La configuración del motor reemplaza a la inicial del script: se conservan los ajustes.
    ("regla_alerta", "id_regla, indicador, descripcion, valor_minimo, puntos",
     "SELECT id_regla, indicador, descripcion, valor_minimo, puntos FROM {o}.regla_alerta"),
    ("nivel_riesgo", "codigo, nombre, puntaje_minimo",
     "SELECT color, nombre, puntaje_minimo FROM {o}.nivel_riesgo"),
)


def copiar_datos(cursor, origen, destino):
    """Copia todo en una transacción: o se copia completo o no queda nada a medias."""
    o, d = f"`{origen}`", f"`{destino}`"
    cursor.execute("START TRANSACTION")
    try:
        cursor.execute(f"DELETE FROM {d}.regla_alerta")
        cursor.execute(f"DELETE FROM {d}.nivel_riesgo")
        for tabla, columnas, consulta in COPIAS:
            cursor.execute(f"INSERT INTO {d}.{tabla} ({columnas}) " + consulta.format(o=o))
        cursor.execute(f"UPDATE {d}.version_esquema SET descripcion = %s WHERE version = %s",
                       (f"Migrada desde `{origen}` (versión 6) el {datetime.date.today():%Y-%m-%d}", VERSION))
        cursor.execute("COMMIT")
    except Exception:
        cursor.execute("ROLLBACK")
        raise


def comparar(cursor, origen, destino, omitidos):
    """Comprueba que el destino tiene los mismos datos que el origen. Devuelve las líneas del informe."""
    o, d = f"`{origen}`", f"`{destino}`"
    informe, diferencias = [], []
    for tabla, _, _ in COPIAS:
        antes = uno(cursor, f"SELECT COUNT(*) FROM {o}.{tabla}")
        despues = uno(cursor, f"SELECT COUNT(*) FROM {d}.{tabla}")
        esperado = antes - (len(omitidos) if tabla == "docente" else 0)
        informe.append(f"  {tabla:<14} {antes:>6} → {despues:>6}" + ("" if despues == esperado else "   ✖"))
        if despues != esperado:
            diferencias.append(f"{tabla}: se esperaban {esperado} filas y hay {despues}")
    for sql_o, sql_d, que in (
            ("SELECT COALESCE(SUM(nota), 0) FROM {o}.calificacion", "SELECT COALESCE(SUM(nota), 0) FROM {d}.calificacion",
             "suma de notas"),
            ("SELECT COALESCE(SUM(cantidad), 0) FROM {o}.inasistencia",
             "SELECT COALESCE(SUM(cantidad), 0) FROM {d}.inasistencia", "suma de faltas"),
            ("SELECT COALESCE(SUM(porcentaje_inasistencia), 0) FROM {o}.matricula",
             "SELECT COALESCE(SUM(porcentaje_inasistencia), 0) FROM {d}.matricula", "suma de % de inasistencia")):
        if uno(cursor, sql_o.format(o=o)) != uno(cursor, sql_d.format(d=d)):
            diferencias.append(f"No coincide la {que}")
    columnas = ("id_matricula, programa, periodo, semestre, asignatura, cod_estudiante, estudiante, corte_1, corte_2, "
                "corte_3, promedio_disponible, nota_acumulada, total_faltas, porcentaje_inasistencia")
    cursor.execute(f"SELECT {columnas} FROM {o}.v_resumen_matricula ORDER BY id_matricula")
    antes = cursor.fetchall()
    cursor.execute(f"SELECT {columnas} FROM {d}.v_resumen_matricula ORDER BY id_matricula")
    despues = cursor.fetchall()
    informe.append(f"  v_resumen_matricula: {len(antes)} → {len(despues)} filas"
                   + ("" if antes == despues else "   ✖"))
    if antes != despues:
        diferencias.append("v_resumen_matricula no da los mismos resultados")
    if diferencias:
        raise MigracionError("La copia no coincide con el origen:\n  - " + "\n  - ".join(diferencias))
    return informe


def migrar_en(cursor, origen, destino, omitidos):
    """Crea la estructura v7 en `destino` (que debe existir vacía), copia y compara."""
    ejecutar_script(cursor, ESQUEMA, destino)
    copiar_datos(cursor, origen, destino)
    return comparar(cursor, origen, destino, omitidos)


def describir_omitidos(omitidos):
    for _, cod, nombre, rol, _ in omitidos:
        motivo = "sin cuenta" if rol is None else f"ligado a una cuenta con rol {rol}"
        print(f"  · docente {cod} ({nombre}): {motivo}; sin grupos, no se copia")


# ---------- Modos ----------
def preparar_prueba(cursor, destino):
    """Borra una base de prueba anterior, solo si la creó este script (tiene version_esquema)."""
    if existe_base(cursor, destino):
        if "version_esquema" not in tablas_de(cursor, destino) and tablas_de(cursor, destino):
            raise MigracionError(f"`{destino}` ya existe y no la creó este script; elige otro --destino.")
        cursor.execute(f"DROP DATABASE `{destino}`")
    cursor.execute(f"CREATE DATABASE `{destino}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_spanish_ci")


def modo_prueba(cursor, origen, destino):
    if destino == origen:
        raise MigracionError("El destino de la prueba no puede ser la base de origen.")
    omitidos = validar_origen(cursor, origen)
    describir_omitidos(omitidos)
    preparar_prueba(cursor, destino)
    informe = migrar_en(cursor, origen, destino, omitidos)
    print(f"\nPrueba correcta: `{destino}` tiene la estructura v{VERSION} con los datos de `{origen}`.")
    print("\n".join(informe))
    return omitidos


def crear_vistas(cursor, base, definiciones):
    """Crea las vistas en `base` respetando sus dependencias (una vista puede usar otra)."""
    cursor.execute(f"USE `{base}`")
    pendientes = list(definiciones)
    while pendientes:
        fallidas = []
        for definicion in pendientes:
            try:
                cursor.execute(definicion)
            except mysql.connector.Error:
                fallidas.append(definicion)
        if len(fallidas) == len(pendientes):
            raise MigracionError("No se pudieron recrear las vistas del respaldo.")
        pendientes = fallidas


def volcar(origen):
    """Volcado SQL de la base con mysqldump (si está instalado). Devuelve la ruta o None."""
    ejecutable = shutil.which("mysqldump") or next(
        (str(ruta) for ruta in (Path("C:/xampp/mysql/bin/mysqldump.exe"),) if ruta.exists()), None)
    if not ejecutable:
        return None
    carpeta = RAIZ / "instance" / "respaldos"
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{origen}_{datetime.datetime.now():%Y%m%d_%H%M%S}.sql"
    entorno = dict(os.environ, MYSQL_PWD=BASE_DATOS["password"])
    with open(ruta, "wb") as salida:
        resultado = subprocess.run([ejecutable, "-h", BASE_DATOS["host"], "-P", str(BASE_DATOS["port"]),
                                    "-u", BASE_DATOS["user"], "--routines", "--triggers", "--single-transaction",
                                    origen], stdout=salida, stderr=subprocess.PIPE, env=entorno, check=False)
    if resultado.returncode != 0:
        ruta.unlink(missing_ok=True)
        print(f"  (mysqldump falló: {resultado.stderr.decode(errors='replace').strip()[:200]})")
        return None
    return ruta


def modo_aplicar(cursor, origen):
    print(f"1) Ensayo completo en `{origen}_prueba`…")
    omitidos = modo_prueba(cursor, origen, f"{origen}_prueba")
    print("\n2) Volcado de seguridad…")
    ruta = volcar(origen)
    print(f"  {ruta}" if ruta else "  mysqldump no está disponible; el respaldo será solo la base de respaldo.")

    respaldo = f"{origen}_respaldo_{datetime.datetime.now():%Y%m%d_%H%M%S}"
    tablas = sorted(tablas_de(cursor, origen))
    vistas = sorted(tablas_de(cursor, origen, "VIEW"))
    definiciones = []
    for vista in vistas:
        cursor.execute(f"SHOW CREATE VIEW `{origen}`.`{vista}`")
        definiciones.append(cursor.fetchone()[1])
    print(f"\n3) Moviendo las tablas actuales a `{respaldo}`…")
    cursor.execute(f"CREATE DATABASE `{respaldo}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci")
    for vista in vistas:
        cursor.execute(f"DROP VIEW `{origen}`.`{vista}`")
    cursor.execute("RENAME TABLE " + ", ".join(f"`{origen}`.`{t}` TO `{respaldo}`.`{t}`" for t in tablas))
    try:
        print(f"4) Creando la estructura v{VERSION} en `{origen}` y copiando los datos…")
        cursor.execute(f"ALTER DATABASE `{origen}` CHARACTER SET utf8mb4 COLLATE utf8mb4_spanish_ci")
        # Para comparar, el respaldo necesita sus vistas (apuntando a sus propias tablas).
        crear_vistas(cursor, respaldo, [d.replace(f"`{origen}`.", f"`{respaldo}`.") for d in definiciones])
        informe = migrar_en(cursor, respaldo, origen, omitidos)
    except Exception:
        print("\n✖ Falló la migración; se devuelven las tablas originales…")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        for vista in tablas_de(cursor, origen, "VIEW"):
            cursor.execute(f"DROP VIEW `{origen}`.`{vista}`")
        for tabla in tablas_de(cursor, origen):
            cursor.execute(f"DROP TABLE `{origen}`.`{tabla}`")
        cursor.execute("RENAME TABLE " + ", ".join(f"`{respaldo}`.`{t}` TO `{origen}`.`{t}`" for t in tablas))
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
        crear_vistas(cursor, origen, definiciones)
        cursor.execute(f"DROP DATABASE `{respaldo}`")
        print(f"  `{origen}` quedó como estaba.")
        raise
    print(f"\n✔ `{origen}` está en la versión {VERSION}.")
    print("\n".join(informe))
    print(f"\nEl respaldo de la estructura anterior queda en la base `{respaldo}`"
          + (f" y en {ruta}" if ruta else "") + ". Bórralo cuando compruebes que todo funciona.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Migra uni_alert a la estructura de la versión 7.")
    parser.add_argument("--origen", default=BASE_DATOS["database"], help="base de la versión 6 (por defecto DB_NAME)")
    parser.add_argument("--destino", help="base para la prueba (por defecto <origen>_prueba)")
    parser.add_argument("--aplicar", action="store_true", help="migra la base de origen en su lugar")
    parser.add_argument("--crear", metavar="BASE", help="crea una base nueva vacía con la estructura v7")
    parser.add_argument("--demo", action="store_true", help="con --crear: carga además datos_demo.sql")
    args = parser.parse_args()

    try:
        conexion = conectar_servidor()
    except mysql.connector.Error as error:
        sys.exit(f"✖ No se pudo conectar con MySQL: {error}")
    cursor = conexion.cursor()
    try:
        if args.crear:
            crear_base(cursor, nombre_base(args.crear), args.demo)
            print(f"✔ Base `{args.crear}` creada con la estructura v{VERSION}" + (" y datos demo." if args.demo else "."))
        elif args.aplicar:
            modo_aplicar(cursor, nombre_base(args.origen))
        else:
            modo_prueba(cursor, nombre_base(args.origen), nombre_base(args.destino or f"{args.origen}_prueba"))
    except MigracionError as error:
        sys.exit(f"✖ {error}")
    except mysql.connector.Error as error:
        sys.exit(f"✖ Error de MySQL: {error}")
    finally:
        cursor.close()
        conexion.close()


if __name__ == "__main__":
    main()
