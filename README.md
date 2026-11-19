# UniAlert · riskMapUSB

Sistema de alerta temprana y mapa de riesgo académico. Es el proyecto integrador de
**Bases de Datos** y **Estructura de Datos** de la Universidad Simón Bolívar
(enunciado en `docs/`).

La aplicación importa los reportes de **calificaciones** e **inasistencia** que los
docentes descargan del portal académico y los guarda en MySQL (base `uni_alert`).
Luego los procesa con reglas de puntaje transparentes y muestra un mapa de riesgo:
Programa → Semestre → Asignatura → Estudiante, con una cola de priorización.

## Roles

| Función | Administrador | Docente | Director de Programa |
|---|---|---|---|
| Catálogo, cuentas y reglas de alerta | Sí | — | — |
| Subir los PDF de notas e inasistencia (se convierten a Excel y se guardan) | — | Sus grupos | — |
| Cargar notas desde Excel | — | Sus grupos | — |
| Mapa de riesgo, ficha del estudiante, priorización y búsqueda por código | — | De sus grupos | De todo su programa |

- El **administrador** prepara la plataforma (catálogo, cuentas y reglas); no importa reportes
  ni ve el mapa de riesgo.
- El **docente** es quien sube los reportes. Su mapa de riesgo se arma solo con los estudiantes
  de sus propios grupos.
- El **Director** solo consulta: no importa ni modifica datos. Su cuenta debe tener programa.
- Al crear una cuenta con rol **Docente** se crea sola su fila en la tabla `docente` (la que se
  asigna a los grupos), con el mismo nombre y correo. No se crea ni se liga a mano.
- Cada ruta comprueba el rol (`requiere_rol` en `riskmap/auth.py`), y las del docente
  comprueban además que el grupo sea suyo.

## Estructura

```text
app.py                  Punto de entrada (python app.py)
requirements.txt        Dependencias de todo el proyecto
riskmap/                Paquete de la aplicación Flask
├── __init__.py         create_app: configuración y registro de módulos
├── config.py           Conexión a MySQL (variables DB_*)
├── constants.py        Tablas administrables, roles y escala de notas
├── database.py         Conexión (una por petición), transacciones y errores de MySQL
├── texto.py            Limpieza y comparación de textos de los reportes
├── auth.py             Decoradores de sesión y rol
├── csrf.py             Token CSRF de los formularios POST
├── cli.py              Comandos crear-admin y sincronizar-docentes
├── extraccion/         PDF del portal → datos (sin consola; reutilizable desde la web)
│   ├── pdf_calificaciones.py
│   ├── pdf_inasistencia.py
│   └── reportes.py         Detecta si un PDF es de notas o de inasistencia
├── services/           Lógica de datos
│   ├── alertas.py         Motor de alertas: puntaje, nivel, orden y búsqueda
│   ├── docentes.py        El registro de docente nace de la cuenta (usuario con rol docente)
│   ├── grupos.py          Grupos del docente y bloqueo de un grupo durante una carga
│   ├── importacion_reportes.py  Importación web: integra ambos PDF por código y guarda
│   ├── matriculas.py      Validación de estudiantes y matrícula en el grupo
│   ├── calificaciones.py  Notas por corte (una fila por corte en `calificacion`)
│   ├── inasistencias.py   Faltas por semana y % de inasistencia (PDF o Excel)
│   └── schema.py          Metadatos de los formularios CRUD
├── routes/             auth · main · admin · docente · importacion · riesgo
├── templates/          Plantillas Jinja
└── static/             CSS y logo
database/
├── uni_alert.sql       Creación de la base: 12 tablas y 4 vistas (modelo abajo)
└── migraciones/        000–006, solo para bases creadas con una versión anterior
scripts/                Herramientas de consola
├── pdf_calificaciones.py    PDF de notas → Excel
├── pdf_inasistencia.py      PDF de inasistencia → Excel por semanas
└── cargar_inasistencias.py  Excel por semanas → tabla inasistencia
tests/                  Pruebas automáticas (sin tocar MySQL)
docs/                   Enunciado del proyecto
datos/                  Reportes reales (ignorado por git, no se sube)
```

## Modelo de datos

Sigue el modelo mínimo del enunciado (Figura 4):

```text
programa 1─N asignatura (semestre) 1─N grupo N─1 periodo
                                       │ N─1 docente 0..1─1 usuario (cuenta, rol docente)
estudiante 1─N matricula N─1 grupo
matricula 1─N calificacion  (corte, nota)
matricula 1─N inasistencia  (semana, cantidad)   + matricula.porcentaje_inasistencia
regla_alerta · nivel_riesgo   configuración del motor de alertas (sin llaves foráneas)
```

`regla_alerta` guarda los puntos de cada indicador por rango (`valor_minimo <= valor <
valor_maximo`): calificación sobre la nota, inasistencia sobre el % y tendencia para las
notas descendentes. `nivel_riesgo` guarda los rangos de puntaje de verde, amarillo y rojo.
Traen los valores del enunciado y se ajustan desde el módulo de administración. El puntaje
calculado no se guarda: se deriva de las notas, la inasistencia y estas reglas.

Así se guarda cada columna de los reportes. El reporte es una tabla plana; la base la
reparte en tablas normalizadas:

| Reporte | Columna | Dónde se guarda |
|---|---|---|
| Notas | Código · Estudiante · Correo | `estudiante.cod_estudiante` · `nombre` · `correo` |
| Notas | P1 · P2 · Exa | `calificacion` con `corte` = 1 · 2 · 3 y su `nota` (un corte sin calificar no tiene fila) |
| Notas | # | No se guarda: es solo el orden de la lista |
| Inasistencia | CODIGO · NOMBRE | Se busca el estudiante por código; si no existe se crea sin correo, y el correo se completa con el reporte de notas |
| Inasistencia | SEMANA N (clases Lu, Mi…) | `inasistencia` con `semana` = N y `cantidad` = faltas de esa semana |
| Inasistencia | TOTAL | No se guarda: es la suma de las semanas (`v_inasistencia_matricula.total_faltas`) |
| Inasistencia | % | `matricula.porcentaje_inasistencia` (lo calcula el portal y no se puede recalcular) |
| Inasistencia | DIA · HORA · SALON | No se guarda: es el horario del grupo |

Vistas: `v_notas_matricula` pone las notas en columnas, con el promedio de los cortes
calificados y la `nota_acumulada` (P1 30 %, P2 30 %, examen 40 %). `v_inasistencia_matricula`
da el total de faltas por matrícula. `v_resumen_matricula` lo une todo por programa,
semestre, asignatura y estudiante, y es la base del mapa de riesgo. `v_indicadores_asignatura`
agrupa ese resumen por asignatura: matriculados, promedio, estudiantes con promedio menor
que 3,0 e inasistencia promedio.

## Motor de alertas

Está en `riskmap/services/alertas.py`. No guarda nada: en cada consulta lee las matrículas
de `v_resumen_matricula` y aplica las reglas vigentes de `regla_alerta`.

**Puntaje por asignatura** (suma, con tope de 100):

| Indicador | Sobre qué se evalúa | Puntos iniciales |
|---|---|---|
| Calificación | Promedio de los cortes ya calificados | ≥ 4,0 → 0 · 3,5–3,99 → 10 · 3,0–3,49 → 20 · < 3,0 → 40 |
| Inasistencia | % de inasistencia del reporte | < 10 % → 0 · 10–19,99 % → 15 · ≥ 20 % → 30 |
| Tendencia | Dos o más cortes, cada uno menor que el anterior | 20 |

Niveles (`nivel_riesgo`): 0–29 verde, 30–59 amarillo, 60–100 rojo. Una matrícula sin notas
ni inasistencia queda como «sin datos» y no cuenta en las distribuciones: un corte sin
calificar no se toma como nota perdida.

**Riesgo global del estudiante en el periodo:** promedio de los puntajes de sus asignaturas
+ 15 por cada asignatura en rojo + 5 por cada una en amarillo, con tope de 100.

Cada resultado guarda su detalle (qué regla sumó cuántos puntos), y la ficha del estudiante
lo muestra, así que todo puntaje se puede explicar.

**Estructuras de datos y algoritmos:** las matrículas son una lista de diccionarios; un
diccionario por código de estudiante reúne sus asignaturas; los indicadores por semestre y
asignatura salen de recorridos con acumuladores; la cola de priorización se ordena con un
ordenamiento por mezcla (merge sort) propio, y la búsqueda por código es binaria sobre la
lista ordenada.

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
   Si las tablas ya existen, no vuelvas a importarlo. Ese script **solo crea las tablas,
   vacías**.
   - **¿Ya tienes la base creada con una versión anterior** (tiene la tabla
     `grupo_estudiante`)? Importa en phpMyAdmin
     `database/migraciones/005_matricula_y_semanas.sql`. Pasa la base al modelo nuevo y
     conserva las cuentas, el catálogo y las notas. Las faltas viejas, que estaban por
     corte, no se pueden pasar a semanas: vuelve a importar esos reportes. Las bases
     todavía más antiguas aplican primero las migraciones 000 a 004.
   - **¿Tu base ya tiene `matricula` pero no `regla_alerta`?** Importa
     `database/migraciones/006_reglas_y_ajustes.sql`. Agrega las reglas del motor de
     alertas, cambia el rol `profesor` por `docente` y no borra ningún dato.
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
- Para apagar el modo depuración: `$env:FLASK_DEBUG = "0"`. Viene encendido porque la
  aplicación está pensada para correr en el propio equipo (solo escucha en 127.0.0.1);
  apágalo si alguna vez se publica en un servidor.
- Si hay cuentas con rol Docente creadas antes de la migración 003 y sin registro en
  `docente`: `python -m flask --app app sincronizar-docentes`.
- Para fijar la clave de sesión: `$env:FLASK_SECRET_KEY = "..."`. Si no se define,
  se genera una y se guarda en `instance/secret_key`.

## Uso

### Administrador
1. Crea las cuentas en `usuario`. Una cuenta con rol **Docente** crea sola su registro en la
   tabla `docente`; una de **Director de programa** debe tener programa.
2. Registra en este orden: `programa`, `periodo`, `asignatura` y `grupo`. En `grupo`, el
   campo `id_docente` lista a los docentes con su nombre y correo, los mismos de sus cuentas.
3. La tabla `docente` es solo de consulta (y de eliminar registros sueltos): se mantiene sola
   desde `usuario`. Una cuenta que deja de ser docente, o se elimina, pierde su registro; si
   todavía tiene grupos, la app avisa que hay que reasignarlos antes.
4. Ajusta el motor en las tablas **regla_alerta** (puntos por rango) y **nivel_riesgo**
   (rangos de verde, amarillo y rojo). Los cambios se aplican en la siguiente consulta.

El administrador no puede eliminar su propia cuenta ni quitarse el rol de
administrador, para no quedarse sin acceso.

### Director de Programa
- **Mapa de riesgo** (`/riesgo`): estudiantes analizados, distribución por nivel y mapa por
  semestre. Desde ahí se baja a las asignaturas de un semestre y a los estudiantes de una
  asignatura, ordenados por prioridad.
- **Ficha del estudiante**: su situación en todas las asignaturas del periodo, el nivel
  global y la explicación de cada puntaje. Se llega desde cualquier listado o con la
  búsqueda por código.
- **Priorización**: la cola global de estudiantes, de mayor a menor puntaje.

### Docente
- **Mis grupos**: sus grupos asignados con el reparto por nivel de riesgo. Al abrir uno ve a
  los estudiantes con notas, inasistencia, puntaje y el motivo, ordenados por prioridad.
- **Mapa de riesgo** y **Priorización**: lo mismo que ve el Director, pero con los estudiantes
  de sus grupos (si dicta en varios programas, elige el programa).
- **Importar reportes** (solo en sus grupos):
  1. Elige el grupo y el programa de los estudiantes nuevos.
  2. **Arrastra** los PDF del portal: el de notas («Detalle Calificaciones»), el de
     inasistencia o ambos. La app reconoce cuál es cuál y los lee.
  3. Revisa la **vista previa**. Muestra cada estudiante con su estado (nuevo, se vincula,
     ya en el grupo), las notas y faltas que se guardarán y los avisos:
     - nombres que no coinciden entre los dos reportes;
     - estudiantes que están en uno solo de ellos;
     - cortes en 0 que se toman como "sin calificar".
  4. Pulsa **Descargar Excel** para llevarte los PDF convertidos: una hoja «Calificaciones»
     (con las mismas columnas del PDF, así que sirve para «Cargar notas desde Excel») y una
     de «Inasistencia» con las faltas de cada clase.
  5. Pulsa **Guardar**. Todo se guarda en una sola transacción: si algo falla, no se guarda nada.
  - El PDF de inasistencia no trae correos. Un estudiante que solo aparece ahí se crea sin
    correo, y el correo se completa cuando se importa el PDF de notas del grupo.
  - De la inasistencia se guarda una fila por **semana** y el % del reporte. El reporte
    del portal trae todas las clases desde el inicio del semestre, así que basta con
    importar el más reciente: reemplaza las semanas anteriores y no hay que indicar el corte.
  - Mientras revisas la vista previa, lo leído queda en `instance/importaciones/`, que está
    fuera de git. El archivo se borra al guardar o cancelar, y a la hora si no se usa.
- **Cargar notas desde Excel** (alternativa al PDF):

1. Convierte el PDF del portal a Excel:

   ```powershell
   python scripts\pdf_calificaciones.py "datos\Detalle Calificaciones.pdf"
   ```

2. En **Cargar notas desde Excel**, elige el grupo y sube ese archivo. Así se interpreta:
   - **P1**, **P2** y **Exa** se guardan como los cortes 1, 2 y 3: una fila por corte en
     `calificacion`.
   - Una celda vacía conserva la nota anterior.
   - Una columna que viene en 0 para todos los estudiantes se toma como corte aún no
     calificado y no se guarda. El portal muestra 0.0 en esos casos.
   - Solo se aceptan estudiantes ya vinculados al grupo.

### Scripts de consola (alternativa a la importación web)
```powershell
python scripts\pdf_inasistencia.py datos\reporteInasistencia123.pdf   # → ..._semanas.xlsx
python scripts\cargar_inasistencias.py datos\reporteInasistencia123_semanas.xlsx
```
El segundo script pide el grupo y guarda las faltas de cada semana y el % de cada
estudiante. Las semanas que ya estaban cargadas se reemplazan.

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
| El docente no ve grupos | Ningún grupo tiene su nombre en `id_docente` (el administrador lo asigna en la tabla `grupo`) |
