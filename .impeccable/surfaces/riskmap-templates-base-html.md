---
version: 1
slug: "riskmap-templates-base-html"
primary_target: "riskmap/templates/base.html"
related_targets: ["riskmap/static/css/componentes.css","riskmap/static/js/lateral.js","riskmap/templates/main/inicio.html","riskmap/templates/riesgo/programa.html"]
---

# Aplicación (carcasa y pantallas internas)

Scope: toda la aplicación tras la entrada (inicio, mapa de riesgo y sus niveles, priorización, grupos del docente, calificaciones, importación, administración) y la entrada misma en lo tipográfico. Mode: Operate. Audiencia: docentes, Director de Programa y administrador de la sede Cúcuta; también jurados y público de la feria (5 a 8 minutos, proyector). Respuestas del usuario: rediseñar todo, entrada incluida; muy atado a lo institucional; lucir igual en la demo y en el uso diario.

## Direction contract

THESIS: Otra plataforma oficial de la Universidad Simón Bolívar, con la disciplina de un buen tablero de datos. Navegación en barra lateral verde con pestaña activa curvada hacia afuera (referencia del usuario, 2026-11-19); rechaza tarjetas de indicadores y donas.
OWN-WORLD: Verde Unisimón #09843B y su escala en OKLCH; firma blanca arriba; barra lateral verde 700 de iconos que se despliega con los nombres; página y encabezado sobre el gris del lienzo, del que sale la pestaña activa; tarjetas blancas; Cinzel solo en el sello; Source Sans 3 con cifras tabulares; niveles con tinte, borde e icono de forma propia.
STORY: Quien entra reconoce su universidad (MAPAS DE RIESGO USB junto a la firma), ve en la barra lateral las secciones de su rol y la actual marcada por la pestaña, lee en el encabezado dónde está y cuántos estudiantes hay por nivel, y baja a la tabla para decidir a quién revisar. Momento propio: la pestaña sigue al mouse con un leve rebote y, al navegar, se desliza a la sección nueva; la barra de niveles se revela de izquierda a derecha.
FIRST VIEWPORT: Cabecera fija de 72 px: el escudo (62 px) centrado sobre los iconos de la barra lateral con 17 px de aire a la izquierda, arriba y abajo, un filete y MAPAS DE / RIESGO USB con su franja; la cuenta a la derecha. A la izquierda, la barra lateral de 84 px; a la derecha, sobre el gris de la página, migas, h1 de 28 px, contexto y, en el mapa, el total con la barra de niveles de 36 px y su leyenda; a la derecha la búsqueda y los filtros. Luego la columna de 1240 px con las tablas en tarjetas blancas. El inicio de cada rol es solo la bienvenida con su acción principal. La barra se despliega sin sombra (pestaña y página son un solo gris).
FORM: Portal Unisimón, edición cuidada; tarjeta IMPECCABLE’S PICK (primera de mi lista), elegida por el usuario frente a la asignada «Semáforo de seguimiento». seed:eecd5af9d4de1059
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

Se mantienen por decisión del usuario: la firma de la cabecera tal cual (texto oficial original, tamaños de Aula Extendida), el foco azul del portal en los campos de la entrada, el banner de la entrada.

Actualización 2026-11-20 (propuesta del usuario, todos los roles): la barra lateral muestra el nombre de cada icono en un globo y se expande con un botón inferior (ya no al pasar el mouse); el inicio de cada rol lleva el saludo sobre la trama del inicio de sesión, cuatro tarjetas de cifras del periodo y tres accesos rápidos; la administración va por dominios (2×2) con iconos y conteos, nombres para la persona, formulario en panel lateral, insignias de rol, píldoras de puntos y estados vacíos diseñados.
