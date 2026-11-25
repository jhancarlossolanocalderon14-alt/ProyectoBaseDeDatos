# Mapas de Riesgo USB (UniAlert)

Sistema de alerta temprana y mapa de riesgo académico. Es el proyecto integrador de
**Bases de Datos** y **Estructura de Datos** de la Universidad Simón Bolívar
(enunciado en `docs/`).

La aplicación importa los reportes de **calificaciones** e **inasistencia** que los
docentes descargan del portal académico y los guarda en MySQL (base `uni_alert`).
Luego los procesa con reglas de puntaje transparentes y muestra un mapa de riesgo:
Programa → Semestre → Asignatura → Estudiante, con una cola de priorización.

Los niveles de riesgo son indicadores internos para ordenar el seguimiento. No son
diagnósticos, sanciones ni predicciones de deserción.

**Contenido:** [Tecnologías](#tecnologías) · [Roles](#roles) · [Estructura](#estructura) ·
[Cómo funciona](#cómo-funciona) · [Modelo de datos](#modelo-de-datos) ·
[Motor de alertas](#motor-de-alertas) · [Puesta en marcha](#puesta-en-marcha-windows--powershell) ·
[Datos de demostración](#datos-de-demostración) · [Uso](#uso) · [Seguridad](#seguridad) ·
[Privacidad](#privacidad) · [Problemas comunes](#problemas-comunes)

## Tecnologías

| Parte | Con qué está hecha |
|---|---|
| Servidor | Python (probado con 3.15) y Flask 3.1, con plantillas Jinja |
| Base de datos | MariaDB 10.4 (la de XAMPP) o MySQL 8.0.16 en adelante, con `mysql-connector-python` y SQL escrito a mano |
| Reportes | `pdfplumber` para leer los PDF; `openpyxl` y `pandas` para los Excel |
| Interfaz | HTML, CSS y JavaScript propios, sin frameworks; las fuentes van incluidas, así que funciona sin internet |

## Roles

| Función | Administrador | Docente | Director de Programa |
|---|---|---|---|
| Inicio con las cifras del periodo y accesos rápidos | De toda la plataforma | De sus grupos | De su programa |
| Catálogo, cuentas, reglas de alerta y bitácora | Sí | — | — |
| Subir los PDF de notas e inasistencia (se convierten a Excel y se guardan) | — | Sus grupos | — |
| Cargar notas desde Excel | — | Sus grupos | — |
| Mapa de riesgo, ficha del estudiante, priorización y búsqueda por código | — | De sus grupos | De todo su programa |

- El **administrador** prepara la plataforma (catálogo, cuentas y reglas); no importa reportes
  ni abre el mapa de riesgo (en su inicio solo ve los totales).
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
DESIGN.md · PRODUCT.md  Sistema visual y contexto del producto (los leen las skills de diseño)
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
│   ├── panel.py           Cifras del inicio de cada rol (periodo más reciente)
│   └── schema.py          Metadatos de los formularios CRUD
├── routes/             Las páginas y sus direcciones
│   ├── auth.py             Inicio y cierre de sesión
│   ├── main.py             Inicio de cada rol
│   ├── admin.py            Tablas de la base: listar, crear, editar y eliminar
│   ├── docente.py          Mis grupos y carga de notas desde Excel
│   ├── importacion.py      Importación de los PDF: vista previa, Excel y guardado
│   └── riesgo.py           Mapa de riesgo, ficha, priorización y búsqueda
├── templates/          Plantillas Jinja, una carpeta por módulo (base.html: marco común;
│                       _ui.html: iconos, migas y avisos compartidos)
└── static/
    ├── css/            Sistema de diseño v2 en capas: tokens · base · componentes · pantallas
    ├── fonts/          Source Sans 3 y Cinzel (la app funciona sin internet)
    ├── images/         Logo institucional, fondo y tramas del inicio de sesión
    └── js/             acceso (login) · lateral (menú) · panel (formularios) · importar (arrastrar PDF)
database/
├── uni_alert.sql       Creación de la base, versión 7: 17 tablas, 5 vistas, 3 triggers,
│                       16 llaves foráneas y 14 CHECK (modelo abajo)
└── datos_demo.sql      Datos ficticios para la demostración (detalle abajo)
scripts/                Herramientas de consola
├── migrar_esquema.py        Pasa una base de la versión anterior a la 7 sin perder datos
├── pdf_calificaciones.py    PDF de notas → Excel
├── pdf_inasistencia.py      PDF de inasistencia → Excel por semanas
└── cargar_inasistencias.py  Excel por semanas → tabla inasistencia
docs/
├── enunciado-proyecto-integrador.pdf   Enunciado del proyecto
└── sistema-de-diseno/
    ├── MASTER.md            Sistema de diseño: color, tipografía, componentes y reglas
    ├── pantallas/acceso.md  Reglas propias del inicio de sesión
    └── vista-previa.html    Guía viva de componentes (doble clic; usa las hojas de la app)
datos/                  Reportes reales (ignorado por git, no se sube)
instance/               Clave de sesión, importaciones en curso y respaldos (ignorado por git)
.agents/ · .claude/     Skills de IA instaladas (ignorado por git; se reinstalan con skills-lock.json)
.impeccable/            Configuración y fichas de pantalla de la skill de diseño impeccable
```

## Cómo funciona

1. El docente sube los PDF del portal. `extraccion/` reconoce cuál es cada uno y los convierte en datos.
2. `services/importacion_reportes.py` une los dos reportes por código de estudiante, valida y muestra
   la vista previa. Al confirmar, todo se guarda en una transacción y queda en la bitácora.
3. Al consultar, `services/alertas.py` lee la vista `v_resumen_matricula`, calcula puntaje y nivel
   con las reglas vigentes, ordena y busca.
4. `routes/` comprueba el rol y entrega el resultado a las plantillas.

Direcciones principales:

| Dirección | Quién | Qué muestra |
|---|---|---|
| `/login` | Todos | Inicio de sesión |
| `/` | Todos | Cifras del periodo más reciente, última importación y accesos rápidos del rol |
| `/admin` y `/admin/<tabla>` | Administrador | Las tablas por dominio y la gestión de cada una |
| `/docente/grupos` y `/docente/grupos/<id>` | Docente | Sus grupos y los estudiantes de cada uno |
| `/importar-reportes` | Docente | Subida de los PDF; sigue en la vista previa |
| `/riesgo` | Docente y Director | Mapa de riesgo del programa, por semestre |
| `/riesgo/semestre/<n>` y `/riesgo/asignatura/<id>` | Docente y Director | Detalle de un semestre o de una asignatura |
| `/riesgo/estudiante/<código>` | Docente y Director | Ficha del estudiante con la explicación del puntaje |
| `/riesgo/priorizacion` | Docente y Director | Cola de estudiantes, de mayor a menor riesgo |

## Modelo de datos

Versión 7 de la estructura (`database/uni_alert.sql`). Parte del modelo mínimo del enunciado
y lo amplía para que la base garantice por sí sola las reglas de una universidad.

```text
programa 1─N asignatura (semestre) 1─N grupo N─1 periodo (año, número)
                                       │ N─1 docente 1─1 usuario N─1 rol
estudiante 1─N matricula N─1 grupo
matricula 1─N calificacion N─1 corte   (nota de un corte; el corte trae su peso)
matricula 1─N inasistencia             (faltas de una semana)  + matricula.porcentaje_inasistencia
regla_alerta N─1 indicador · nivel_riesgo     configuración del motor de alertas
importacion N─1 grupo, N─1 usuario            bitácora: quién importó qué y cuándo
version_esquema                               versión de la estructura (la app la comprueba)
```

**Normalización (3FN).** Ningún dato se guarda dos veces ni se guarda si se puede calcular:

| Decisión | Por qué |
|---|---|
| `docente` no tiene nombre ni correo: los toma de su cuenta (`v_docente`) | Antes se copiaban de `usuario` y podían quedar distintos |
| `periodo.nombre` («2026-2») es una columna calculada de `anio` y `numero` | Año y número se validan por separado; el nombre no se escribe a mano |
| `regla_alerta` y `nivel_riesgo` guardan solo el mínimo de cada rango | Cada rango llega hasta el mínimo del siguiente: no puede haber huecos ni solapes |
| `rol`, `indicador`, `corte` y `nivel_riesgo` son tablas, no ENUM | Sus valores tienen nombre visible, las llaves foráneas los validan y se amplían sin `ALTER TABLE` |
| El peso de cada corte (30 %, 30 %, 40 %) está en `corte.peso` | Antes estaba escrito dentro de la vista de notas |
| El puntaje de riesgo no se guarda | Se calcula en cada consulta con las reglas vigentes |

**Llaves e integridad.**

- **Claves primarias:** `BIGINT UNSIGNED` en las tablas que crecen con cada importación
  (matrícula, calificación, inasistencia, bitácora) e `INT UNSIGNED` en personas y catálogos.
  Las tablas de búsqueda usan una clave natural corta (`codigo`).
- **Docente:** la llave foránea compuesta `docente(id_usuario, rol) → usuario(id_usuario, rol)`,
  con `rol` fijo en `'docente'`, hace que la base rechace un docente ligado a una cuenta de otro
  rol. Además, una cuenta no puede dejar de ser docente mientras conserve ese registro.
- **Borrados:** `ON DELETE RESTRICT` para catálogos y personas, para que un borrado no se lleve
  historial académico. `ON DELETE CASCADE` solo en las entidades débiles: las notas y las
  faltas pertenecen a su matrícula. `ON UPDATE RESTRICT` en todas, porque las claves
  sustitutas no cambian.
- **CHECK:** notas de 0 a 5, % de 0 a 100, semana de 1 a 30, periodo 1 a 3 (3 = intersemestral),
  peso del corte, que el Director tenga programa y que cada importación tenga al menos un archivo,
  entre otros.
- **UNIQUE:** códigos, correos (también el del estudiante), `(anio, numero)` del periodo,
  `(id_programa, nombre)` de la asignatura, una nota por corte y una fila por semana.
- **Triggers:** el semestre de una asignatura no puede superar los semestres de su programa, ni el
  programa bajar sus semestres por debajo de una asignatura que ya tiene.
- **Modo estricto** (`sql_mode` con `STRICT_ALL_TABLES`) en cada conexión de la app: un dato
  inválido o demasiado largo es un error, no se recorta en silencio.
- **Índices:** uno por llave foránea, más `ix_grupo_periodo_asignatura` para el filtro del
  mapa de riesgo (periodo y luego programa).
- **Cotejamiento:** `utf8mb4_spanish_ci`, que ordena la ñ como en español y existe en
  MariaDB 10.4 y en MySQL 8.

Así se guarda cada columna de los reportes. El reporte es una tabla plana; la base la
reparte en tablas normalizadas:

| Reporte | Columna | Dónde se guarda |
|---|---|---|
| Notas | Código · Estudiante · Correo | `estudiante.cod_estudiante` · `nombre` · `correo` |
| Notas | P1 · P2 · Exa | `calificacion` con `id_corte` = 1 · 2 · 3 y su `nota` (un corte sin calificar no tiene fila) |
| Notas | # | No se guarda: es solo el orden de la lista |
| Inasistencia | CODIGO · NOMBRE | Se busca el estudiante por código; si no existe se crea sin correo, y el correo se completa con el reporte de notas |
| Inasistencia | SEMANA N (clases Lu, Mi…) | `inasistencia` con `semana` = N y `cantidad` = faltas de esa semana |
| Inasistencia | TOTAL | No se guarda: es la suma de las semanas (`v_inasistencia_matricula.total_faltas`) |
| Inasistencia | % | `matricula.porcentaje_inasistencia` (lo calcula el portal y no se puede recalcular) |
| Inasistencia | DIA · HORA · SALON | No se guarda: es el horario del grupo |

Vistas:
- `v_notas_matricula` pone las notas en columnas, con el promedio de los cortes calificados y
  la `nota_acumulada` según el peso de cada corte.
- `v_inasistencia_matricula` da el total de faltas por matrícula.
- `v_resumen_matricula` lo une todo por programa, semestre, asignatura y estudiante, y es la
  base del mapa de riesgo.
- `v_indicadores_asignatura` agrupa ese resumen por asignatura: matriculados, promedio,
  estudiantes con promedio menor que 3,0 e inasistencia promedio.
- `v_docente` muestra a cada docente con el nombre y el correo de su cuenta.

## Motor de alertas

Está en `riskmap/services/alertas.py`. No guarda nada: en cada consulta lee las matrículas
de `v_resumen_matricula` y aplica las reglas vigentes de `regla_alerta`.

**Puntaje por asignatura** (suma, con tope de 100):

| Indicador | Sobre qué se evalúa | Puntos iniciales |
|---|---|---|
| Calificación | Promedio de los cortes ya calificados | ≥ 4,0 → 0 · 3,5–3,99 → 10 · 3,0–3,49 → 20 · < 3,0 → 40 |
| Inasistencia | % de inasistencia del reporte | < 10 % → 0 · 10–19,99 % → 15 · ≥ 20 % → 30 |
| Tendencia | Dos o más cortes, cada uno menor que el anterior | 20 |

Niveles (`nivel_riesgo`): 0–29 verde (Bajo / Normal), 30–59 amarillo (Requiere atención) y
60–100 rojo (Atención prioritaria). Una matrícula sin notas
ni inasistencia queda como «sin datos» y no cuenta en las distribuciones: un corte sin
calificar no se toma como nota perdida.

**Riesgo global del estudiante en el periodo:** promedio de los puntajes de sus asignaturas
+ 15 por cada asignatura en rojo + 5 por cada una en amarillo, con tope de 100. Las asignaturas
sin datos no entran en el promedio.

Cada resultado guarda su detalle (qué regla sumó cuántos puntos), y la ficha del estudiante
lo muestra, así que todo puntaje se puede explicar.

**Estructuras de datos y algoritmos:**

| Qué | Estructura o algoritmo | Función | Costo |
|---|---|---|---|
| Matrículas evaluadas | Lista de diccionarios | `evaluar` | O(n) |
| Asignaturas de cada estudiante | Diccionario con el código como clave | `agrupar_por_estudiante` | O(n) |
| Distribución por nivel | Recorrido con contadores | `contar_niveles` | O(n) |
| Cola de priorización | Ordenamiento por mezcla (merge sort) propio y estable | `ordenar_por_prioridad` | O(n log n) |
| Búsqueda por código | Búsqueda binaria propia sobre la lista ordenada | `buscar_por_codigo` | O(log n), más ordenar la lista |

## Puesta en marcha (Windows / PowerShell)

Necesitas Python, y MariaDB o MySQL (por ejemplo, con XAMPP). Todos los comandos se ejecutan desde
la carpeta del proyecto.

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
   vacías**, con la configuración inicial del motor de alertas. Para probar con datos
   ficticios, mira [Datos de demostración](#datos-de-demostración).
   - **¿Ya tienes una base de la versión anterior?** (La app lo detecta y lo avisa en el
     inicio de sesión.) No borres nada. Primero ensaya la migración, que no cambia tu base:

     ```powershell
     python scripts\migrar_esquema.py            # copia todo en uni_alert_prueba y lo compara
     ```

     Si termina bien, aplícala:

     ```powershell
     python scripts\migrar_esquema.py --aplicar  # migra uni_alert y deja un respaldo
     ```

     Antes de tocar nada, la migración comprueba que los datos caben en la estructura nueva
     y, si no, dice qué corregir. Se guarda un volcado en `instance/respaldos/` y las tablas
     anteriores quedan en la base `uni_alert_respaldo_<fecha>`. Si algo falla, todo vuelve a
     como estaba. Los registros de `docente` sin una cuenta con rol Docente que no tienen
     grupos no se copian; el script los lista. Las bases anteriores a la versión 6 deben
     aplicar antes las migraciones antiguas, que están en el historial de git.
3. Si tu MySQL no usa los valores por defecto, configúralos en la misma ventana de
   PowerShell. Valores por defecto: `127.0.0.1:3306`, usuario `root`, sin contraseña,
   base `uni_alert`.

   ```powershell
   $env:DB_PORT = "3307"      # solo si cambiaste el puerto; XAMPP usa 3306
   $env:DB_PASS = "tu_clave"
   ```

   También existen `DB_HOST`, `DB_USER` y `DB_NAME`. Las variables duran mientras esa
   ventana siga abierta.

### 3. Primera cuenta y arranque

```powershell
python -m flask --app app crear-admin   # solo si la base aún no tiene administrador
python app.py
```

El navegador se abre en <http://127.0.0.1:5001/login>.
- Para usar otro puerto: `$env:PORT = "5002"`.
- Para apagar el modo depuración: `$env:FLASK_DEBUG = "0"`. Viene encendido porque la
  aplicación está pensada para correr en el propio equipo (solo escucha en 127.0.0.1);
  apágalo si alguna vez se publica en un servidor.
- Si hay cuentas con rol Docente sin registro en `docente` (por ejemplo, creadas a mano en
  phpMyAdmin): `python -m flask --app app sincronizar-docentes`.
- Para fijar la clave de sesión: `$env:FLASK_SECRET_KEY = "..."`. Si no se define,
  se genera una y se guarda en `instance/secret_key`.

## Datos de demostración

`database/datos_demo.sql` llena la base con datos **ficticios**: 5 programas, 5 periodos (de 2025-1 a
2026-2, con un intersemestral), 61 asignaturas, 188 grupos, 12 docentes, 314 estudiantes, 2.051
matrículas, 5.390 notas, 30.548 semanas de inasistencia y 537 importaciones en la bitácora.

- **En `uni_alert`:** impórtalo **una sola vez**, después de `uni_alert.sql`.
- **En una base aparte**, sin tocar `uni_alert`:

  ```powershell
  python scripts\migrar_esquema.py --crear uni_alert_demo --demo
  $env:DB_NAME = "uni_alert_demo"
  python app.py
  ```

| Cuenta | Rol | Cuándo se crea |
|---|---|---|
| `admin@demo.test` | Administrador | Solo si la base no tiene ya un administrador |
| `director@demo.test` | Director de Ingeniería de Datos | Solo si no hay ya un director |
| `docente1@demo.test` a `docente12@demo.test` | Docente | Siempre |

La contraseña de todas es `Demo2026*`. El inicio del archivo trae casos preparados para mostrar cada
regla (rojo global, inasistencia alta con buenas notas, tendencia, repitentes, sin datos), con el
código del estudiante. Cambia o borra estas cuentas antes de usar datos reales.

## Uso

Al entrar, cada rol ve su **Inicio**: las cifras del periodo más reciente, la última importación y los
accesos a sus tareas frecuentes. La barra de la izquierda lleva a las secciones del rol; el botón de
abajo la expande con los nombres.

### Administrador

En **Tablas de la base** (`/admin`) están las 16 tablas administrables en cuatro dominios: catálogo
académico, cuentas, reglas de alerta y datos importados. Los formularios se abren en un panel lateral.

1. Registra primero los **Programas académicos** (`programa`) y los **Periodos** (`periodo`).
2. Crea las cuentas en **Usuarios** (`usuario`). Una cuenta con rol **Docente** crea sola su
   registro en la tabla `docente`; una de **Director de Programa** debe tener programa.
3. Registra las **Asignaturas** (`asignatura`) y los **Grupos** (`grupo`). En el grupo, el campo
   **Docente** lista a los docentes con su nombre y correo, los mismos de sus cuentas.
4. La tabla `docente` es solo de consulta (y de eliminar registros sueltos): se mantiene sola
   desde `usuario`. Una cuenta que deja de ser docente, o se elimina, pierde su registro; si
   todavía tiene grupos, la app avisa que hay que reasignarlos antes.
5. Ajusta el motor en las tablas **regla_alerta** (puntos desde un valor mínimo hasta el mínimo
   de la siguiente regla) y **nivel_riesgo** (puntaje mínimo de verde, amarillo y rojo). En
   **corte** se cambian el nombre y el peso de P1, P2 y Exa. Los cambios se aplican en la
   siguiente consulta.
6. **rol**, **indicador** e **importacion** son de solo lectura: los dos primeros los usa el
   código, y la bitácora la escribe la aplicación al confirmar cada importación.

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
     inasistencia o ambos (hasta 16 MB en total). La app reconoce cuál es cuál y los lee.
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

2. En **Mis grupos**, abre el grupo, pulsa **Cargar notas desde Excel** y sube ese archivo. Así se
   interpreta:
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

## Seguridad

- **Contraseñas:** se guarda solo su hash (Werkzeug), nunca el texto.
- **Permisos:** cada ruta comprueba el rol, y la cuenta se vuelve a leer en cada petición: un cambio de
  rol o una cuenta borrada se aplican de inmediato.
- **Formularios:** todo POST exige un token CSRF, también el cierre de sesión.
- **SQL:** los valores van como parámetros; los nombres de tabla salen de una lista fija.
- **Red:** el servidor escucha solo en `127.0.0.1` y después del login solo redirige a rutas internas.

## Privacidad

Los reportes del portal contienen nombres, correos y códigos reales. Guárdalos solo
en `datos/`, que está excluido de git junto con los `.xlsx`. Para presentaciones
públicas usa datos anonimizados (sección 16 del enunciado).

## Problemas comunes

| Síntoma | Causa probable |
|---|---|
| Error de conexión en el login | MySQL apagado, o `DB_PORT` no coincide con el puerto de tu servidor |
| MySQL de XAMPP no arranca y el registro nombra `multi-master.info` | Archivos de replicación dañados. Si no usas replicación, con MySQL detenido, mueve a otra carpeta (sin borrarlos) los `master-*.info`, `relay-log-*.info`, `multi-master.info` y `mysql-relay-bin*` de `xampp\mysql\data` y arranca de nuevo. No toques `ibdata1`, los `ib_logfile*` ni las carpetas de las bases |
| `Unknown database 'uni_alert'` | Falta importar `database/uni_alert.sql` |
| «La base de datos tiene la estructura anterior» | Ejecuta `python scripts\migrar_esquema.py` y luego `--aplicar` |
| «No se pudo guardar: …» al editar en el admin | La base rechazó el dato por una de sus reglas (nota fuera de 0–5, semestre mayor que los del programa…); el mensaje dice cuál |
| `ModuleNotFoundError` | Falta activar `.venv` o instalar `requirements.txt` |
| El docente no ve grupos | Ningún grupo tiene su nombre en `id_docente` (el administrador lo asigna en la tabla `grupo`) |
| El mapa sale en otro periodo del esperado | Se abre en el más reciente registrado; cámbialo en el selector de periodo |
| «El formulario expiró o no es válido» | La sesión cambió o la página llevaba tiempo abierta; recárgala |
