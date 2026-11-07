# riskMapUSB

Aplicación Flask con inicio de sesión para Profesor, Director de Programa y
Administrador. El logo y la paleta verde y blanca se basan en el archivo
`images/Logo.png` proporcionado para el proyecto.

## Ejecutar localmente

Desde la carpeta del proyecto:

```sh
python3 -m pip install -r requirements.txt
python3 app.py
```

Al ejecutar `python3 app.py`, se abre automáticamente el navegador en
<http://127.0.0.1:5001/login>. El puerto predeterminado es 5001 para
evitar el conflicto con el servicio de macOS que ocupa el 5000. Se puede cambiar
con `PORT=5002 python3 app.py`.

## Base de datos y primera cuenta

1. Iniciar MySQL o MariaDB. Por defecto la aplicación usa servidor `127.0.0.1`,
   puerto `3306`, usuario `root`, contraseña vacía y base `uni_alert`. Si tu
   instalación usa otros valores, defínelos con las variables de entorno `DB_HOST`,
   `DB_PORT`, `DB_USER`, `DB_PASS` y `DB_NAME` (por ejemplo, en PowerShell:
   `$env:DB_PORT = "3307"`). Opcionalmente, `FLASK_SECRET_KEY` fija la clave de
   sesión; si no se define, se genera una y se guarda en `instance/secret_key`.
2. Solo en una base nueva, importar `uni_alert.sql` mediante phpMyAdmin o el
   cliente de MySQL. Si las tablas ya existen, conservarlas: no volver a importar
   el archivo sobre ellas. La aplicación crea la tabla `usuario` si falta.
3. Si todavía no existe una cuenta administradora, crearla desde la terminal:

   ```sh
   python3 -m flask --app app crear-admin
   ```

4. Iniciar sesión con ese correo y contraseña y pulsar **Abrir módulo
   Administrador**, o abrir <http://127.0.0.1:5001/admin>.

El administrador puede crear, consultar, editar y eliminar registros de las diez
tablas, incluidas las cuentas de usuario y sus roles. Los demás roles no tienen
acceso al CRUD. El rol se obtiene de la cuenta al iniciar sesión.

### Carga masiva de estudiantes a un grupo

En **Administrador → Cargar estudiantes a un grupo**, selecciona el grupo de
destino, el programa para los estudiantes nuevos y un archivo `.xlsx` con los
encabezados exactos **Código**, **Estudiante** y **Correo**. Completa las tres
columnas por fila; guarda los códigos como texto para conservar ceros iniciales.

La carga busca cada estudiante por `cod_estudiante`. Si no existe, lo crea en
`estudiante` con el programa seleccionado; luego lo vincula mediante
`grupo_estudiante`. Los datos de estudiantes existentes se conservan y los
vínculos repetidos se omiten, incluso si se vuelve a subir el mismo archivo.
Al terminar se muestra el número de estudiantes creados, vinculados y filas
omitidas. Si ocurre un error, se revierte toda la carga. La opción también está
disponible desde las tablas `grupo`, `estudiante` y `grupo_estudiante`.

### Calificaciones del docente

El profesor puede abrir **Calificaciones** desde el menú o desde su página de
inicio. Solo aparecen los grupos cuyo `id_docente` corresponde a un registro de
`docente` ligado a su cuenta mediante `docente.id_usuario`. Al crear la cuenta de
un profesor, el administrador debe abrir la tabla **docente**, editar el registro
y elegir la cuenta en el campo `id_usuario` (cada cuenta solo puede ligarse a un
docente). La asignación y el rol se verifican contra la base de datos al
consultar y al guardar. En bases anteriores a este cambio, aplicar
`migraciones/003_docente_usuario.sql`, que liga automáticamente los docentes cuyo
correo coincide con una cuenta de profesor.

Selecciona el grupo para ver el detalle de notas y cargar un `.xlsx` con las
columnas **#**, **Código**, **Estudiante**, **Correo**, **P1**, **P2** y **Exa**.
Se usa **Código** para identificar al estudiante y **P1**, **P2** y **Exa** para
guardar `corte_1`, `corte_2` y `corte_3`. Las columnas **#**, **Estudiante** y
**Correo** son informativas y no modifican los datos del estudiante; también se
admiten archivos con solo **Código** y una o más columnas de notas.
Se detectan encabezados en las primeras tres filas. Los
códigos deben guardarse como texto si tienen ceros iniciales. Las notas admiten
coma o punto decimal, hasta dos decimales y valores entre 0,0 y 5,0 (escala
definida en `NOTA_MINIMA`/`NOTA_MAXIMA` de `riskmap/constants.py`; la base también
la exige con restricciones `CHECK`). El portal académico muestra 0.0 en los cortes
que aún no se han calificado: si una columna viene en 0 para **todos** los
estudiantes del archivo (sin celdas vacías, con al menos dos estudiantes), se toma
como corte sin calificar y no se guarda; un 0 real de un estudiante sí se guarda.

Cada nota presente reemplaza la del mismo corte; las celdas vacías conservan las
notas anteriores. Las filas sin notas se omiten. Solo se aceptan estudiantes ya
vinculados al grupo: esta operación no crea estudiantes ni matrículas. Un código
repetido, una nota inválida, un estudiante ajeno al grupo o un error de base de
datos cancela toda la carga. El resultado muestra los registros creados y
actualizados y el detalle guardado.

La carga guarda los cortes que tengan nota y conserva los demás; no calcula
notas acumuladas ni selecciona automáticamente el siguiente corte.

Si aparece el formulario con un error de conexión, verificar que MySQL esté
iniciado y que su puerto coincida con `DB_PORT` (3306 si no se define). El encabezado
del volcado SQL menciona el puerto 3307 (XAMPP); en ese caso usa `$env:DB_PORT = "3307"`.


## Estructura del proyecto

```text
app.py                         # Entrada, puerto y apertura del navegador
riskmap/
├── __init__.py                # Factoría create_app y registro de módulos
├── config.py                  # Parámetros de conexión a MySQL
├── constants.py               # Tablas permitidas y roles
├── database.py                # Conexión y tabla de cuentas
├── auth.py                    # Decoradores de permisos
├── cli.py                     # Comando crear-admin
├── routes/                    # Rutas Flask por módulo
│   ├── auth.py                # Inicio y cierre de sesión
│   ├── main.py                # Inicio e importación
│   └── admin.py               # Administración y CRUD
├── services/
│   ├── importacion.py         # Importación de estudiantes desde Excel
│   └── schema.py              # Metadatos para formularios CRUD
├── templates/
│   ├── base.html              # Encabezado, logo, favicon y estructura común
│   ├── auth/login.html
│   ├── main/inicio.html
│   └── admin/                 # Panel y formulario/listado CRUD
└── static/
    ├── css/main.css           # Estilos y colores institucionales
    └── images/                # Logo servido por Flask y usado como favicon
images/Logo.png                # Imagen original conservada
uni_alert.sql                  # Esquema SQL original
extract.py                     # Compatibilidad con importaciones anteriores
tests/test_app.py              # Comprobaciones con base de datos simulada
```

El comando para crear el administrador y las direcciones de las páginas se
mantienen. `extract.py` reexporta los servicios para conservar compatibilidad;
la configuración de MySQL se toma de las variables de entorno `DB_*` (ver `riskmap/config.py`).

Para ejecutar las comprobaciones sin modificar la base de datos:

```sh
python3 -m unittest discover -s tests -v
```
