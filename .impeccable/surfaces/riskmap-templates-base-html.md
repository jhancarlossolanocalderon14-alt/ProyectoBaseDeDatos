---
version: 1
slug: "riskmap-templates-base-html"
primary_target: "riskmap/templates/base.html"
related_targets: ["riskmap/static/css/main.css","riskmap/templates/main/inicio.html","riskmap/templates/riesgo/programa.html"]
---

# Aplicación (carcasa y pantallas internas)

Scope: toda la aplicación tras la entrada (inicio, mapa de riesgo y sus niveles, priorización, grupos del docente, calificaciones, importación, administración) y la entrada misma en lo tipográfico. Mode: Operate. Audiencia: docentes, Director de Programa y administrador de la sede Cúcuta; también jurados y público de la feria (5 a 8 minutos, proyector). Respuestas del usuario: rediseñar todo, entrada incluida; muy atado a lo institucional; lucir igual en la demo y en el uso diario.

## Direction contract

THESIS: Otra plataforma oficial de la Universidad Simón Bolívar, con la disciplina de un buen tablero de datos. Rechaza el panel SaaS de menú lateral, tarjetas de indicadores y donas.
OWN-WORLD: Verde Unisimón y verde profundo; franja de página en verde lavado bajo el menú; tarjetas blancas de filete salvia; firma en Cinzel; Source Sans 3 servida desde el proyecto, con cifras tabulares; niveles en tinte con punto saturado; iconos SVG de trazo; foco verde.
STORY: Quien entra reconoce su universidad, lee en la franja de cada pantalla dónde está (migas, título, programa y periodo) y cuántos estudiantes hay por nivel, y baja a la tabla para decidir a quién revisar. Momento propio: al navegar, el indicador blanco del menú se desliza a la nueva pestaña y la página sube suave; la barra de niveles se revela de izquierda a derecha y las filas la siguen en cascada.
FIRST VIEWPORT: Cabecera fija actual (firma 72 px y menú 44 px). Debajo, franja verde lavada de ancho completo: migas, h1 de 30 px, línea de contexto y, en el mapa, el total con una barra de niveles de 36 px y su leyenda con cifra y porcentaje por nivel; a la derecha, la búsqueda por código y los filtros de programa y periodo (solo cuando hay más de uno). Luego la columna de 1240 px con las tablas en tarjetas blancas; en celular cada fila conserva quién, puntaje y nivel.
FORM: Portal Unisimón, edición cuidada; tarjeta IMPECCABLE’S PICK (primera de mi lista), elegida por el usuario frente a la asignada «Semáforo de seguimiento». seed:eecd5af9d4de1059
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

Se mantienen por decisión del usuario: la firma de la cabecera tal cual (texto oficial original, tamaños de Aula Extendida), el foco azul del portal en los campos de la entrada, el banner de la entrada.
