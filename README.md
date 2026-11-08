# UniAlert · riskMapUSB

Sistema de alerta temprana y mapa de riesgo académico. Es el proyecto integrador de
**Bases de Datos** y **Estructura de Datos** de la Universidad Simón Bolívar
(enunciado en `docs/`).

La aplicación importa los reportes de **calificaciones** e **inasistencia** que los
docentes descargan del portal académico y los guarda en MySQL (base `uni_alert`).
Más adelante los procesará con reglas de puntaje para mostrar al Director de Programa
un mapa de riesgo: Programa → Semestre → Asignatura → Estudiante.

**Estado actual:**
- ✅ Cuentas con roles, CRUD del administrador y carga de estudiantes a grupos.
- ✅ Carga de calificaciones por el docente y carga de inasistencias por corte.
- ✅ Extracción de los PDF del portal a Excel.
- 🚧 Motor de alertas, vistas del Director y vistas SQL (siguiente fase).

## Estructura

```text
app.py                  Punto de entrada (python app.py)
requirements.txt        Dependencias de todo el proyecto
riskmap/                Paquete de la aplicación Flask
├── __init__.py         create_app: configuración y registro de módulos
├── config.py           Conexión a MySQL (variables DB_*)
├── constants.py        Tablas administrables, roles y escala de notas
├── database.py         Conexión y tabla de cuentas
├── auth.py             Decoradores de sesión y rol
├── csrf.py             Token CSRF de los formularios POST
├── cli.py              Comando crear-admin
├── extraccion/         PDF del portal → datos (sin consola; reutilizable desde la web)
│   ├── pdf_calificaciones.py
│   └── pdf_inasistencia.py
├── services/           Lógica de datos
│   ├── importacion.py     Estudiantes desde Excel → grupo
│   ├── calificaciones.py  Notas por corte del docente
│   ├── inasistencias.py   Faltas por corte desde el Excel por semanas
│   └── schema.py          Metadatos de los formularios CRUD
├── routes/             auth · main · admin · docente
├── templates/          Plantillas Jinja
└── static/             CSS y logo
database/
├── uni_alert.sql       Script de creación de la base (10 tablas)
└── migraciones/        000–004, solo para bases creadas con un volcado anterior
scripts/                Herramientas de consola
├── pdf_calificaciones.py    PDF de notas → Excel
├── pdf_inasistencia.py      PDF de inasistencia → Excel por semanas
└── cargar_inasistencias.py  Excel por semanas → tabla inasistencia
tests/                  Pruebas automáticas (sin tocar MySQL)
docs/                   Enunciado del proyecto
datos/                  Reportes reales (ignorado por git, no se sube)
```

## Puesta en marcha (Windows / PowerShell)

Todos los comandos se ejecutan desde la carpeta del proyecto.

### 1. Entorno e instalación

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Si PowerShell bloquea `Activate.ps1`, ejecuta una vez
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, o llama directamente a
`.venv\Scripts\python.exe` en lugar de `python`.

### 2. Base de datos

1. Inicia MySQL o MariaDB (en XAMPP, el módulo MySQL).
2. **Solo en una base nueva**, importa `database/uni_alert.sql` con phpMyAdmin
   (pestaña Importar) o con el cliente:
   `mysql -u root -p < database\uni_alert.sql`.
   Si las tablas ya existen, no vuelvas a importarlo. Si tu base viene de un volcado
   anterior, aplica en orden los archivos de `database/migraciones/`.
3. Si tu MySQL no usa los valores por defecto, configúralos en la misma ventana de
   PowerShell. Valores por defecto: `127.0.0.1:3306`, usuario `root`, sin contraseña,
   base `uni_alert`.

   ```powershell
   $env:DB_PORT = "3307"      # XAMPP suele usar 3307; el volcado SQL se generó ahí
   $env:DB_PASS = "tu_clave"
   ```

   También existen `DB_HOST`, `DB_USER` y `DB_NAME`. Las variables duran mientras esa
   ventana siga abierta.

### 3. Primera cuenta y arranque

```powershell
python -m flask --app app crear-admin   # solo la primera vez: nombre, correo y contraseña
python app.py
```

El navegador se abre en <http://127.0.0.1:5001/login>.
- Para usar otro puerto: `$env:PORT = "5002"`.
- Para apagar el modo depuración: `$env:FLASK_DEBUG = "0"`.
- Para fijar la clave de sesión: `$env:FLASK_SECRET_KEY = "..."`. Si no se define,
  se genera una y se guarda en `instance/secret_key`.

## Uso

### Administrador
1. Registra en este orden: `programa`, `periodo`, `asignatura`, `docente`, `grupo` y las
   cuentas en `usuario` (rol profesor o director de programa).
2. Para que un profesor vea sus grupos, edita su registro en la tabla **docente** y
   elige su cuenta en `id_usuario`. Cada cuenta se liga a un solo docente.
3. Usa **Cargar estudiantes a un grupo**:
   - Sube un `.xlsx` con los encabezados **Código**, **Estudiante** y **Correo**.
   - Los estudiantes nuevos se crean con el programa elegido y se vinculan al grupo.
   - Los que ya pertenecen al grupo se omiten.
   - Si hay un error, se revierte toda la carga.

El administrador no puede eliminar su propia cuenta ni quitarse el rol de
administrador, para no quedarse sin acceso.

### Profesor: calificaciones
1. Convierte el PDF del portal a Excel:

   ```powershell
   python scripts\pdf_calificaciones.py "datos\Detalle Calificaciones.pdf"
   ```

2. En **Calificaciones**, elige el grupo y sube ese Excel. Así se interpreta:
   - **P1**, **P2** y **Exa** se guardan en `corte_1`, `corte_2` y `corte_3`.
   - Una celda vacía conserva la nota anterior.
   - Una columna que viene en 0 para todos los estudiantes se toma como corte aún no
     calificado y no se guarda. El portal muestra 0.0 en esos casos.
   - Solo se aceptan estudiantes ya vinculados al grupo.

### Inasistencias (por consola)
```powershell
python scripts\pdf_inasistencia.py datos\reporteInasistencia123.pdf   # → ..._semanas.xlsx
python scripts\cargar_inasistencias.py datos\reporteInasistencia123_semanas.xlsx
```
El segundo script pide el grupo y el corte (1, 2 o 3). Como el reporte trae el
acumulado del semestre, guarda el TOTAL menos lo ya registrado en los cortes
anteriores.

## Pruebas

```powershell
python -m unittest discover -s tests -v
```

Usan una base simulada (SQLite o mocks), así que no modifican MySQL. Si existe un
reporte real en `datos/`, también se prueba la extracción con él.

## Privacidad

Los reportes del portal contienen nombres, correos y códigos reales. Guárdalos solo
en `datos/`, que está excluido de git junto con los `.xlsx`. Para presentaciones
públicas usa datos anonimizados (sección 16 del enunciado).

## Problemas comunes

| Síntoma | Causa probable |
|---|---|
| Error de conexión en el login | MySQL apagado, o `DB_PORT` no coincide (3306 frente a 3307) |
| `Unknown database 'uni_alert'` | Falta importar `database/uni_alert.sql` |
| `ModuleNotFoundError` | Falta activar `.venv` o instalar `requirements.txt` |
| El profesor no ve grupos | Su cuenta no está ligada en `docente.id_usuario` |
