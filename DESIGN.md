---
name: riskmap
description: Alertas de Riesgo USB, plataforma de riesgo académico de la Universidad Simón Bolívar, sede Cúcuta.
colors:
  usb-green: "#008334"
  usb-green-dark: "#005d26"
  usb-green-soft: "#edf7f0"
  green-hover: "#dcefe2"
  sage-line: "#8fb59b"
  band-hairline: "#c9ddcf"
  row-hover: "#f6faf7"
  menu-text: "#d7e9dd"
  portal-green: "#0a5a2b"
  portal-olive: "#4f6b33"
  portal-sede: "#d6eadc"
  portal-black: "#0b0c0c"
  portal-footer-text: "#dfe4e1"
  portal-footer-muted: "#b4bbb7"
  portal-focus: "#80bdff"
  portal-autofill: "#e8f0fe"
  ink: "#1d2e24"
  signature-ink: "#1b211d"
  muted: "#566a5e"
  border: "#d6e4da"
  border-strong: "#aabeb0"
  field-border-access: "#7d9184"
  surface: "#ffffff"
  canvas: "#f4f7f4"
  notice-tint: "#e5f3e9"
  notice-line: "#9cc9aa"
  danger: "#a83434"
  danger-line: "#e3b4b4"
  danger-tint: "#fceeee"
  danger-ink: "#7b2020"
  warning-line: "#e6c46a"
  warning-tint: "#fff8e6"
  warning-ink: "#5c4300"
  caution-ink: "#6b4e00"
  info-tint: "#e3eefc"
  info-ink: "#1f4f8a"
  risk-red: "#e2483b"
  risk-yellow: "#f2c230"
  risk-green: "#3cc165"
  risk-grey: "#9aa79f"
  level-red-tint: "#fbe4e1"
  level-red-ink: "#7b1c14"
  level-yellow-tint: "#fdf1c9"
  level-yellow-dot: "#d9a514"
  level-green-tint: "#e1f3e6"
  level-green-ink: "#0b4d24"
  level-none-tint: "#e9edea"
  level-none-ink: "#4d5a52"
  bar-red: "#ec7d71"
  bar-red-ink: "#3d0a05"
  bar-yellow-ink: "#3a2a00"
  bar-green: "#5fca7e"
  bar-green-ink: "#08361a"
  bar-none: "#dfe5e1"
  bar-none-ink: "#46524a"
typography:
  seal-name:
    fontFamily: "Cinzel, Times New Roman, serif"
    fontSize: "27px"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "0em"
  seal-spaced:
    fontFamily: "Cinzel, Times New Roman, serif"
    fontSize: "18px"
    fontWeight: 700
    lineHeight: 0.9
  seal-access:
    fontFamily: "Cinzel, Times New Roman, serif"
    fontSize: "21px"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "0.03em"
  official-line:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "7.6px"
    fontWeight: 600
    lineHeight: 1.2
  project-lockup:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "20px"
    fontWeight: 700
    lineHeight: 1.04
    letterSpacing: "0.02em"
  headline:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "32px"
    fontWeight: 700
    lineHeight: 1.15
  headline-card:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "30px"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "-0.015em"
  figure-total:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "32px"
    fontWeight: 700
    lineHeight: 1
    fontFeature: "tnum"
  figure:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "26px"
    fontWeight: 700
    lineHeight: 1.15
    fontFeature: "tnum"
  portal-title:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "22px"
    fontWeight: 400
    lineHeight: 1.25
  title:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "20px"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "-0.005em"
  context:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.5
  body:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.55
  table:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    fontFeature: "tnum"
  label:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 600
    lineHeight: 1.2
  table-head:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 600
  chip:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1.5
  caption:
    fontFamily: "Source Sans 3, Segoe UI, Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.5
rounded:
  sm: "4px"
  md: "6px"
  lg: "8px"
  xl: "12px"
  pill: "999px"
spacing:
  xs: "8px"
  sm: "12px"
  md: "16px"
  gutter: "24px"
  card: "28px"
  xl: "32px"
components:
  button-primary:
    backgroundColor: "{colors.usb-green}"
    textColor: "{colors.surface}"
    typography: "{typography.label}"
    rounded: "{rounded.md}"
    padding: "0 18px"
    height: "44px"
  button-primary-hover:
    backgroundColor: "{colors.usb-green-dark}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.usb-green-dark}"
    typography: "{typography.label}"
    rounded: "{rounded.md}"
    padding: "0 18px"
    height: "44px"
  button-secondary-hover:
    backgroundColor: "{colors.usb-green-soft}"
  button-danger:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.danger}"
    rounded: "{rounded.md}"
    padding: "0 18px"
    height: "44px"
  button-danger-hover:
    backgroundColor: "{colors.danger-tint}"
  button-row:
    padding: "0 14px"
    height: "44px"
  button-access:
    backgroundColor: "{colors.usb-green}"
    textColor: "{colors.surface}"
    rounded: "{rounded.sm}"
    height: "44px"
    width: "100%"
  button-access-busy:
    backgroundColor: "{colors.usb-green-dark}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "10px 12px"
    height: "44px"
  select:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "10px 40px 10px 12px"
    height: "44px"
  input-access:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "10px 48px 10px 12px"
    height: "44px"
  page-band:
    backgroundColor: "{colors.usb-green-soft}"
    textColor: "{colors.ink}"
    padding: "22px 24px 26px"
    width: "100%"
  page-column:
    padding: "0 24px"
    width: "1240px"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.xl}"
    padding: "24px 28px"
  table-header:
    backgroundColor: "{colors.usb-green-soft}"
    textColor: "{colors.usb-green-dark}"
    typography: "{typography.table-head}"
    rounded: "{rounded.lg}"
    padding: "11px 10px"
  level-chip-red:
    backgroundColor: "{colors.level-red-tint}"
    textColor: "{colors.level-red-ink}"
    typography: "{typography.chip}"
    rounded: "{rounded.pill}"
    padding: "2px 10px 2px 8px"
  level-chip-yellow:
    backgroundColor: "{colors.level-yellow-tint}"
    textColor: "{colors.warning-ink}"
  level-chip-green:
    backgroundColor: "{colors.level-green-tint}"
    textColor: "{colors.level-green-ink}"
  level-chip-none:
    backgroundColor: "{colors.level-none-tint}"
    textColor: "{colors.level-none-ink}"
  level-bar:
    rounded: "{rounded.md}"
    height: "24px"
  level-bar-large:
    rounded: "{rounded.lg}"
    height: "36px"
  level-bar-red:
    backgroundColor: "{colors.bar-red}"
    textColor: "{colors.bar-red-ink}"
  level-bar-yellow:
    backgroundColor: "{colors.risk-yellow}"
    textColor: "{colors.bar-yellow-ink}"
  level-bar-green:
    backgroundColor: "{colors.bar-green}"
    textColor: "{colors.bar-green-ink}"
  level-bar-none:
    backgroundColor: "{colors.bar-none}"
    textColor: "{colors.bar-none-ink}"
  menu:
    backgroundColor: "{colors.usb-green-dark}"
    textColor: "{colors.menu-text}"
    height: "44px"
    padding: "0 16px"
  notice:
    backgroundColor: "{colors.notice-tint}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "14px 18px"
  notice-error:
    backgroundColor: "{colors.danger-tint}"
    textColor: "{colors.danger-ink}"
  notice-warning:
    backgroundColor: "{colors.warning-tint}"
    textColor: "{colors.warning-ink}"
  tag:
    backgroundColor: "#eef1ef"
    textColor: "{colors.muted}"
    typography: "{typography.chip}"
    rounded: "{rounded.pill}"
    padding: "2px 10px"
  tag-new:
    backgroundColor: "{colors.green-hover}"
    textColor: "{colors.usb-green-dark}"
  tag-linked:
    backgroundColor: "{colors.info-tint}"
    textColor: "{colors.info-ink}"
  tag-no-email:
    backgroundColor: "#fff3d6"
    textColor: "{colors.caution-ink}"
  drop-zone:
    backgroundColor: "{colors.usb-green-soft}"
    textColor: "{colors.usb-green-dark}"
    rounded: "{rounded.xl}"
    padding: "24px"
    height: "170px"
  portal-card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.sm}"
    width: "480px"
  portal-footer:
    backgroundColor: "{colors.portal-black}"
    textColor: "{colors.portal-footer-text}"
    typography: "{typography.caption}"
    padding: "22px 20px 16px"
---

# Design System: riskmap

<!-- Nombre del proyecto: ALERTAS DE RIESGO USB, junto a la firma de la universidad en la entrada y en la cabecera fija de la aplicación (decisión del usuario, a partir de un banner institucional que entregó). "riskmap" es el nombre técnico del paquete. -->

## Overview

**Creative North Star: "Portal Unisimón, edición cuidada"**

La aplicación se presenta como una plataforma oficial más de la Universidad Simón Bolívar, sede Cúcuta, con la disciplina de un buen tablero de datos. Todo el color de marca sale del verde del logo; la superficie de trabajo es sobria (lienzo gris verdoso, tarjetas blancas con filete salvia) y la letra es Source Sans 3, servida desde el proyecto, con cifras tabulares en las tablas. La interfaz ordena datos para que las personas decidan a quién revisar; no decora. Rechaza el panel SaaS de menú lateral, las tarjetas de indicadores y las donas.

Cada pantalla se lee igual: cabecera fija con la firma institucional y el menú verde profundo; debajo, una franja verde lavada de ancho completo que dice dónde se está (migas, título, «Programa X · periodo Y», acciones y filtros a la derecha) y, en las vistas de riesgo, cuántos estudiantes hay por nivel con una barra apilada grande y su leyenda; luego la columna de 1240 px con las tablas en tarjetas blancas. El nivel de riesgo es el único color fuerte del contenido: tinte con punto saturado en las etiquetas, rellenos firmes con cifra en tinta oscura en las barras.

El inicio de sesión es la entrada institucional y se aparta a propósito de la carcasa: una tarjeta de tres bandas al estilo del portal estudiantil de la sede (banner del usuario, cuerpo blanco con título oliva, pie negro). El movimiento es uno solo y breve: al navegar la cabecera queda quieta, el indicador blanco del menú se desliza a la pestaña nueva y la página sube 10 px; las barras de nivel se revelan de izquierda a derecha en cascada. Todo funciona sin internet: fuentes propias, iconos SVG en línea, ningún recurso externo.

**Key Characteristics:**
- Un solo tono de marca (verde del logo) con su versión profunda para el menú, títulos, enlaces y hover.
- Franja de página verde lavada bajo el menú: identidad de cada pantalla y resumen por nivel separado por filetes, nunca tarjetas de indicadores.
- Source Sans 3 para todo el trabajo, con cifras tabulares; Cinzel solo para el nombre de la universidad.
- Niveles de riesgo siempre con texto: tinte claro, tinta oscura y punto saturado en las etiquetas; rellenos firmes con cifra oscura en las barras.
- Iconos SVG de trazo de 1,7 px que heredan el color del texto; nunca glifos ni fuentes de iconos.
- Movimiento corto al navegar y al revelar barras, anulado por completo con movimiento reducido.

## Colors

Una paleta de un solo acento verde institucional sobre neutros teñidos de verde, con los tres niveles de riesgo como único color fuerte del contenido y los estados en pares de tinte y tinta.

### Primary
- **Verde Unisimón** (usb-green): botón principal, anillo de foco de 2 px, iconos de la lista de tablas y de la zona de arrastre, punto separador del pie. Es el verde tomado del logo y también el nombre de la universidad en la firma.
- **Verde Unisimón profundo** (usb-green-dark): banda del menú, h1, enlaces y migas, hover del botón principal, texto de botones secundarios, cabeceras de tabla y títulos del lanzador.
- **Verde lavado** (usb-green-soft): la franja de página, cabeceras de tabla, zona de arrastre, círculo de la cuenta y de los iconos del lanzador, hover de botones secundarios.
- **Verde hover** (green-hover): zona de arrastre activa y etiqueta "Nuevo".
- **Verde menú** (menu-text): texto de los accesos del menú en reposo, sobre verde profundo.
- **Salvia firme** (sage-line): borde hover de botones secundarios y de la lista de tablas, borde discontinuo de la zona de arrastre y de la tarjeta en edición.

### Secondary (solo la entrada)
- **Verde portal** (portal-green): fondo de la cabecera de la tarjeta de acceso y del banner mientras carga.
- **Oliva portal** (portal-olive): solo el título "Iniciar sesión", en peso regular.
- **Verde sede** (portal-sede): la línea de sede bajo el nombre en la cabecera HTML del acceso.
- **Azul de foco del portal** (portal-focus) y **azul de autocompletado** (portal-autofill): foco y autocompletado de los campos de acceso, copiados del portal estudiantil.
- **Negro portal** (portal-black) con **texto de pie** (portal-footer-text) y **texto de pie apagado** (portal-footer-muted): solo el pie de la tarjeta de acceso.

### Tertiary (niveles de riesgo)
- **Rojo, amarillo y verde de riesgo** (risk-red, risk-yellow, risk-green) y **gris sin datos** (risk-grey): los niveles que calcula la aplicación, saturados. Van en la franja de la firma del proyecto, en el punto de las etiquetas y de la leyenda del resumen. El amarillo es también el relleno de su tramo de barra.
- **Etiquetas de nivel**: tinte claro y tinta oscura por nivel (level-red-tint/ink, level-yellow-tint con warning-ink, level-green-tint/ink, level-none-tint/ink). El punto amarillo de la etiqueta usa level-yellow-dot, más oscuro que el amarillo de riesgo, para que se vea sobre su tinte.
- **Barras apiladas**: rellenos firmes que se leen en proyector con la cifra en tinta oscura: bar-red con bar-red-ink, risk-yellow con bar-yellow-ink, bar-green con bar-green-ink, bar-none con bar-none-ink. Tramos separados por 2 px de blanco.

### Neutral
- **Tinta bosque** (ink): texto principal, h2, cifras.
- **Tinta de firma** (signature-ink): casi negro de la línea oficial, del filete vertical y del nombre del proyecto en la cabecera.
- **Gris salvia** (muted): contexto de la franja, ayudas, rol de la cuenta, motivos y textos secundarios.
- **Borde salvia** (border): filetes de tarjeta, separadores de tabla y de listas, borde inferior de la franja.
- **Borde firme** (border-strong): contorno de campos, de selects, del botón secundario y del botón de archivo.
- **Borde de campo de acceso** (field-border-access): contorno más oscuro de los campos de la entrada; también el hover de los campos de la aplicación.
- **Filete de franja** (band-hairline): separador vertical entre las cifras de la leyenda y de las filas de cifras.
- **Lienzo** (canvas), **superficie** (surface) y **hover de fila** (row-hover): fondo de la aplicación, tarjetas y campos, y fila o acceso bajo el cursor.

### Estados
- **Confirmación**: notice-tint con borde notice-line y tinta ink.
- **Error**: danger-tint, borde danger-line, tinta danger-ink. El rojo danger es el texto del botón destructivo y su borde al hover.
- **Aviso**: warning-tint, borde warning-line, tinta warning-ink. El aviso de Bloq Mayús y la etiqueta "Nuevo (sin correo)" usan caution-ink.
- **Información**: info-tint con info-ink, solo en la etiqueta "Se vincula".

### Named Rules
**The One Green Rule.** El único color de marca es el verde del logo y sus derivados. Todo lo demás es neutro teñido de verde, un nivel de riesgo o un estado semántico.

**The Portal Exception Rule.** El verde portal, el oliva, el azul de foco del portal y el negro del pie pertenecen solo a la tarjeta de acceso. No migran a la carcasa de la aplicación.

**The Pair Rule.** Un estado o un nivel se expresa con su tinte de fondo y su tinta oscura juntos; el color saturado queda para el punto, la franja y el relleno de barra, nunca como texto sobre blanco.

**The Risk Stripe Rule.** La franja de tres colores (verde, amarillo, rojo) va solo en la firma del proyecto, en la cabecera y en la entrada. Sus colores significan niveles de riesgo; fuera de la firma solo aparecen como dato (etiqueta, leyenda, barra).

## Typography

**Display Font:** Cinzel (con Times New Roman, serif), servida desde `static/fonts/cinzel-latin.woff2`
**Body Font:** Source Sans 3 variable, pesos 200 a 900 (con Segoe UI, Arial, sans-serif), servida desde `static/fonts/source-sans-3-latin.woff2`

**Character:** Capitales romanas de inscripción para el nombre de la universidad, como en un sello; una sans humanista clara y compacta para todo el trabajo con datos, con cifras tabulares que alinean columnas y conteos.

### Hierarchy
- **Sello** (Cinzel 700, 27 px, interlineado 1): "SIMÓN BOLÍVAR" en la firma de la cabecera; "UNIVERSIDAD" encima a 18 px, cada letra repartida al ancho de la línea siguiente. En la entrada (cabecera HTML de celular) Cinzel 600 a 21/17 px, con 0,26 em de tracking en "UNIVERSIDAD".
- **Línea oficial** (600, 7,6 px): "BARRANQUILLA Y CÚCUTA – COLOMBIA | VIGILADA MINEDUCACIÓN" bajo el sello, en tinta de firma, partida por una barra de 1 px.
- **Firma del proyecto** (20 px, mayúsculas, 1,04): "ALERTAS DE" en 400 y "RIESGO USB" en 700, tracking 0,02 em. 16 px bajo 640 px y 15 px bajo 440 px.
- **Headline** (700, 32 px, 1,15): h1 de la franja, en verde profundo. 26 px bajo 700 px. Fuera de la franja el h1 es de 30 px.
- **Cifra total** (700, 32 px, tabular): el total del resumen. 28 px bajo 700 px.
- **Cifra** (700, 26 px, tabular): cifra por nivel en la leyenda; 28 px en las filas de cifras de la ficha y la vista previa.
- **Title** (700, 20 px): h2 de tarjeta. 18 px en la tarjeta de ayuda y en los grupos de tablas.
- **Portal title** (400, 22 px): "Iniciar sesión", centrado, en oliva.
- **Contexto** (400, 17 px, 1,5): «Programa X · periodo Y» bajo el h1, en gris salvia con lo variable en tinta.
- **Body** (400, 16 px, 1,55; 1,6 en párrafos, máximo 75 ch).
- **Tabla** (15 px, cifras tabulares en toda la tabla): celdas; cabecera de tabla a 14 px 600.
- **Label** (600, 15 px): etiquetas de campo y botones; 700 en la entrada.
- **Chip** (600, 13 px): etiquetas de nivel y de estado; términos de las listas de contexto.
- **Caption** (13 px): pie, motivos (14 px), ayudas (14 px), notas (15 px).

### Named Rules
**The Seal Rule.** Cinzel se usa solo para el nombre de la universidad: en verde Unisimón en la firma de la cabecera y en blanco en la cabecera de acceso. Nunca para títulos de pantalla, botones, datos ni el nombre del proyecto.

**The Tabular Rule.** Toda cifra que se compara (tablas, totales, leyendas, puntos de explicación) va con cifras tabulares, y en tabla se alinea a la derecha.

## Layout

La cabecera ocupa todo el ancho de la ventana: la firma contra la esquina izquierda y la cuenta contra la derecha, con margen `clamp(16px, 2vw, 32px)` (16 px bajo 700 px). Queda fija arriba (`position: sticky`) con 116 px de alto: fila de firma de 72 px (logo de 56 px, tamaño guiado por la barra de Aula Extendida) y menú de 44 px; 106 px bajo 640 px. El documento reserva ese alto más 16 px con `scroll-padding-top`.

Bajo el menú, la **franja** verde lavada ocupa todo el ancho, con filete salvia inferior. Su contenido y el de la página van en una columna centrada de máximo 1240 px con 24 px de margen lateral (16 px bajo 700 px). En la franja: migas (15 px), luego una fila que reparte el bloque de título (h1 y contexto, base de 420 px) a la izquierda y las acciones o filtros a la derecha, alineados abajo; en las vistas de riesgo, el resumen 22 px más abajo. Relleno de la franja 22/26 px (18/22 px bajo 700 px).

El contenido son tarjetas apiladas con 20 px entre ellas, 28 px de margen superior. Rejillas internas auto-fit: leyenda del resumen de 170 px mínimo, cifras de 150 px, filtros de 200 a 280 px (380 a 460 px el ancho), lista de tablas de 190 px, listas de contexto de 220 px. Las vistas con ayuda usan dos columnas (contenido y 340 px) que se apilan bajo 900 px; los grupos de tablas de administración, título de 200 a 280 px y lista, se apilan bajo 760 px.

En celular (700 px o menos) las tablas de casos dejan de ser tablas: cada fila se apila en una rejilla de dos columnas (código y etiqueta de nivel arriba; nombre y «Puntaje N» debajo; los motivos en una tercera línea apagada, separados por punto medio). Las columnas secundarias se ocultan. La leyenda del resumen y las cifras pasan a dos columnas sin filetes, y acciones y filtros ocupan todo el ancho.

La entrada es una tarjeta única de 480 px (el ancho de la tarjeta del portal estudiantil) centrada sobre fondo blanco, con 40 px de margen (16 px bajo 520 px). Sobre 520 px la cabecera es el banner del usuario (`static/images/cabecera-acceso.webp`, 960x334). Bajo 520 px el banner se oculta y aparece la firma en HTML, apilada: universidad, filete horizontal y proyecto. Cuerpo con 30/36 px de relleno (24/22 px en celular) y 18 px entre campos; pie de dos columnas que pasa a una.

Puntos de quiebre: 900, 800, 760 y 700 px (aplicación), 640 y 440 px (firma y cuenta), 520 px (entrada).

### Named Rules
**The Band Rule.** Cada pantalla se presenta en su franja: migas, título, contexto y acciones. El resumen por nivel se lee como total, barra y leyenda separados por filetes de 1 px, nunca como tarjetas de indicadores.

## Elevation & Depth

Sistema plano. Las tarjetas se separan del lienzo por su filete salvia y una sombra de reposo muy tenue; la franja no tiene sombra, solo filete. La cabecera gana una sombra corta cuando el contenido pasa por debajo (animación ligada al scroll, sin JavaScript; sin soporte simplemente no hay sombra). La tarjeta de acceso, que flota sola sobre blanco, usa una sombra doble más honda con un filete de 1 px #d9dedb. No hay sombras en botones, campos ni hover; el estado se expresa con color y borde.

### Shadow Vocabulary
- **Tarjeta** (`box-shadow: 0 1px 2px rgb(16 36 24 / .05), 0 10px 28px -16px rgb(16 36 24 / .22)`): todas las tarjetas de la aplicación.
- **Cabecera al desplazar** (`box-shadow: 0 8px 18px -12px rgb(16 36 24 / .45)`): aparece en los primeros 48 px de scroll.
- **Tarjeta portal** (`box-shadow: 0 2px 4px rgb(16 36 24 / .08), 0 24px 48px -20px rgb(16 36 24 / .38)`): solo la tarjeta de acceso.

### Named Rules
**The Border First Rule.** Un contenedor se define primero por su filete salvia de 1 px; la sombra solo acompaña y nunca lo sustituye dentro de la aplicación.

## Shapes

Esquinas suaves y pequeñas. 6 px es la medida de trabajo (botones, campos, barra de niveles); 8 px para avisos, filas de archivo, accesos de la lista de tablas, filas del lanzador, barra grande y las esquinas superiores de la cabecera de tabla; 12 px para tarjetas y zona de arrastre; píldora para etiquetas. La entrada se cierra más: 4 px en tarjeta, campos y botón, y la tarjeta recorta sus bandas con `overflow: hidden`. Círculos solo para la inicial de la cuenta, el fondo de los iconos del lanzador y los puntos de nivel. Las líneas son de 1 px; las únicas gruesas son la franja de riesgo de la firma (5 px en la cabecera, 4 px en la entrada) y el indicador blanco de 3 px con esquinas superiores redondeadas bajo el acceso activo del menú. La única discontinua es el borde de 2 px de la zona de arrastre vacía.

## Components

### Buttons
Directos y planos; verde lleno para la acción, blanco con borde para la alternativa, rojo de contorno para destruir.
- **Shape:** esquinas suaves (6 px), 44 px de alto, icono de 18 px a la izquierda con 8 px de separación.
- **Primary:** verde Unisimón con texto blanco, 600 15 px, relleno lateral 18 px.
- **Hover / Focus:** hover a verde profundo; al presionar baja 1 px. Foco visible: contorno verde de 2 px desplazado 3 px. Deshabilitado: opacidad 0,45.
- **Secondary:** blanco con borde firme (border-strong) y texto verde profundo; hover a verde lavado con borde salvia firme.
- **Danger:** blanco con borde danger-line y texto rojo; hover a tinte de error con borde rojo.
- **Botón de fila:** relleno 14 px, 14 px de texto, icono de 16 px.
- **Enlace de acción:** enlace 600 con icono de 16 px, subrayado al hover.
- **Botón de acceso:** a todo el ancho, 44 px, 16 px, 4 px de radio, icono de entrada de 18 px. Al enviar dice "Ingresando…" con fondo verde profundo y cursor de progreso.
- **Cerrar sesión:** blanco con borde salvia e icono; bajo 900 px queda solo el icono en un cuadrado de 44 px (el texto sigue para lectores de pantalla).

### Chips
- **Etiqueta de nivel:** píldora 13 px 600, relleno 2/10/2/8 px, tinte claro y tinta oscura del nivel con un punto de 8 px del color saturado. Siempre lleva el nombre del nivel; el color nunca va solo.
- **Etiquetas de estado de importación:** píldora 13 px 600 sin punto: neutra (gris), "Nuevo" (verde), "Se vincula" (azul información), "Nuevo (sin correo)" (ámbar). Son estados de dato, no filtros.

### Cards / Containers
- **Corner Style:** 12 px en la aplicación; 4 px en la tarjeta de acceso.
- **Background:** blanco; la tarjeta de ayuda en #fafcfa.
- **Shadow Strategy:** ver Elevation & Depth.
- **Border:** 1 px salvia; en edición, salvia firme.
- **Internal Padding:** 24/28 px (20 px en celular). La cabecera de tarjeta reparte h2 y acción en una fila.

### Inputs / Fields
- **Style:** blanco, borde firme de 1 px, 6 px de radio, 44 px de alto, etiqueta 600 15 px encima. Hover: borde #7d9184.
- **Focus:** un solo anillo: contorno verde de 2 px desplazado 2 px.
- **Select:** sin apariencia nativa, con chevrón SVG de trazo en gris salvia a 12 px del borde derecho.
- **Archivo:** el botón selector es blanco con borde firme, 5 px de radio, 32 px de alto, texto verde profundo 600 14 px; hover a verde lavado.
- **Campo de acceso:** borde #7d9184 que se oscurece al hover (#536a5c), 4 px de radio, icono SVG de 20 px a la derecha (sobre, candado) que pasa de gris a tinta con el foco. Foco y autocompletado copian los del portal estudiantil (decisión del usuario): borde portal-focus con halo `0 0 0 .2rem rgb(0 123 255 / .25)` y fondo de autocompletado portal-autofill; el contorno transparente reaparece en alto contraste. Con JavaScript, el candado se cambia por un botón de ojo de 38 px. El aviso de Bloq Mayús va debajo en ámbar 14 px 600.
- **Error:** los errores se muestran como aviso sobre el formulario, no en el borde del campo.

### Tables
- **Cabecera:** verde lavado, texto verde profundo 14 px 600, esquinas superiores de 8 px, filete inferior #c4dccb.
- **Celdas:** 15 px con cifras tabulares, relleno 11/10 px, filete salvia entre filas, sin salto de línea salvo nombre y motivos. Números alineados a la derecha.
- **Hover de fila:** row-hover. Nombres enlazados en 600, subrayado al hover. Fila vacía centrada en gris salvia.
- **Celular:** las tablas de casos se apilan como se describe en Layout; las columnas secundarias se ocultan.

### Navigation
- **Cabecera de la aplicación (fija):** dos bandas que no desaparecen al desplazarse.
  - **Firma (banda blanca, 72 px):** copia tal cual del banner institucional del usuario, al tamaño de la barra de Aula Extendida (70 px de barra, firma de unos 56 px; el usuario pidió guiarse por ella). Logo verde de 56 px, "UNIVERSIDAD" (Cinzel 18 px) / "SIMÓN BOLÍVAR" (Cinzel 27 px) en verde Unisimón y la línea oficial "BARRANQUILLA Y CÚCUTA – COLOMBIA | VIGILADA MINEDUCACIÓN" en Source Sans 3 600 a 7,6 px; las tres líneas miden lo mismo (unos 229 px): si cambia una, se ajusta la otra. Luego un filete vertical de 1 px en tinta de firma y "ALERTAS DE" / "RIESGO USB" a 20 px sobre la franja de riesgo de 5 px. La línea oficial no se reemplaza (decisión del usuario). Toda la firma es un enlace al inicio.
  - **Cuenta (a la derecha):** inicial en círculo de 38 px (verde lavado, verde profundo), nombre 15 px 700 y rol 13 px gris, cortados con puntos suspensivos, y "Cerrar sesión".
  - **Menú (banda verde profundo, 44 px):** accesos con icono de 18 px y texto 600 15 px en verde menú (blanco al hover y en el acceso actual); hover con velo blanco al 8 %; el acceso actual lleva `aria-current="page"`, fondo oscurecido al 16 % y el indicador blanco de 3 px. Foco: contorno blanco de 2 px por dentro.
  - **Responsive:** bajo 900 px "Cerrar sesión" queda en icono; bajo 800 px la cuenta muestra solo la inicial; bajo 640 px la firma conserva el logo (46 px) y el nombre del proyecto, sin el sello, y la cuenta vuelve a mostrar nombre y rol; bajo 700 px el menú se desliza de lado sin barra, con el borde derecho desvanecido, y al cargar centra el acceso actual (`static/js/cabecera.js`); bajo 440 px la cuenta vuelve a solo la inicial.
- **Migas:** enlaces 600 verde profundo separados por un chevrón de 14 px; la página actual en gris salvia.
- **Pie:** centrado, 13 px gris, con punto medio verde: Universidad Simón Bolívar · Barranquilla y Cúcuta – Colombia · Vigilada Mineducación.

### Notices
- **Base:** tinte de confirmación, borde notice-line, 8 px de radio, relleno 14/18 px, icono de 18 px en el título. Error y aviso cambian tinte, borde y tinta según la paleta de estados. Los errores se anuncian con `role="alert"`, el resto con `role="status"`.

### Franja de página y resumen por nivel (signature)
Verde lavado de ancho completo bajo el menú. En las vistas de riesgo lleva el total (cifra de 32 px y la unidad en gris), la barra grande de 36 px y la leyenda: por nivel, punto de 10 px, cifra de 26 px, porcentaje 600 16 px y el texto del nivel en gris debajo; los niveles se separan con filetes verticales de 1 px (band-hairline). "Sin datos" solo aparece si hay casos.

### Barra de niveles (signature)
Barra apilada de 24 px (36 px la grande), 6 px de radio (8 px la grande), tramos proporcionales separados por 2 px de blanco, cada uno con su cifra en 12 px 700 (15 px la grande) y tinta oscura. Lleva `role="img"` con la cuenta en texto. Se revela de izquierda a derecha con `clip-path` en 0,9 s (`cubic-bezier(.16, 1, .3, 1)`); en una tabla, cada fila sigue a la barra del resumen con 30 ms de retraso por fila, hasta 12 filas.

### Lanzador y lista de tablas
- **Lanzador (Inicio):** lista de lo que puede hacer cada rol, filas separadas por filete: icono de 22 px en círculo verde lavado de 44 px, título 18 px verde profundo, descripción gris y chevrón que avanza 3 px al hover.
- **Lista de tablas (Administración):** grupos con título a la izquierda; accesos de 44 px con borde salvia y 8 px de radio, icono verde, nombre 600 y chevrón gris; hover a verde lavado con borde salvia firme.

### Zona de arrastre
Área de 170 px mínimo con borde discontinuo salvia firme de 2 px, 12 px de radio y fondo verde lavado; icono de 36 px y el input de archivo la cubre entera para aceptar archivos sin JavaScript. Hover o arrastre: fondo verde hover, borde verde y el icono sube 3 px. Con archivos, el borde pasa a sólido. Debajo, filas de archivo de 8 px de radio con botón "quitar" rojo de contorno.

### Tarjeta de portal institucional (signature)
La entrada: tarjeta de 480 px en tres bandas. Cabecera: el banner del usuario (con la firma doble ya compuesta) o, en celular, la firma en HTML sobre verde portal con el logo blanco de 78 px (80 px en celular). Cuerpo blanco con el título oliva, avisos, formulario y una ayuda gris centrada. Pie negro con dos columnas (Información de Contacto, Portales) bajo títulos de 13 px con filete gris, enlaces subrayados en reposo, iconos de contacto de 14 px y la línea de derechos centrada. Un portal sin URL confirmada se muestra como texto apagado. Entra subiendo 16 px en 0,7 s (`cubic-bezier(.16, 1, .3, 1)`).

### Movimiento
- **Navegación:** transición entre documentos. La cabecera no se anima; el indicador del menú (`view-transition-name: menu-indicador`) se desliza a la pestaña nueva en 0,45 s; la página sale con un fundido de 0,14 s y entra subiendo 10 px en 0,4 s (`cubic-bezier(.16, 1, .3, 1)`). Sin soporte, la página simplemente cambia.
- **Estados:** color, borde y fondo en 0,15 s `ease-out`; hover de fila en 0,12 s.
- **Movimiento reducido:** se anulan la transición entre documentos, la revelación de barras, la entrada del acceso, las transiciones de estado y los desplazamientos de iconos. La sombra de la cabecera ligada al scroll se conserva.

## Do's and Don'ts

### Do:
- **Do** usar el verde Unisimón para la acción principal y el verde profundo para el menú, títulos, enlaces y hover.
- **Do** abrir cada pantalla con su franja verde lavada: migas, h1 de 32 px, «Programa X · periodo Y» y acciones o filtros a la derecha.
- **Do** resumir los niveles con total, barra apilada y leyenda separada por filetes de 1 px.
- **Do** mostrar el nivel siempre con su nombre: etiqueta de tinte, tinta oscura y punto saturado; barra con relleno firme y cifra en tinta oscura.
- **Do** usar cifras tabulares en toda tabla y alinear los números a la derecha.
- **Do** construir el contenido con tarjetas blancas de 12 px, filete salvia y la sombra de tarjeta, dentro de la columna de 1240 px.
- **Do** expresar los estados con su par de tinte y tinta y anunciarlos con `role="alert"` o `role="status"`.
- **Do** dibujar los iconos como SVG en línea de trazo 1,7 px con `currentColor`, ocultos a lectores de pantalla.
- **Do** dar a todo control 44 px de alto mínimo y el anillo de foco verde de 2 px.
- **Do** mantener la firma de la cabecera tal cual el banner institucional, con la línea oficial original y los tamaños de Aula Extendida; bajo 640 px, logo y nombre del proyecto.
- **Do** apilar las filas de las tablas de casos en celular (código y nivel, nombre y puntaje, motivos) y ocultar las columnas secundarias.
- **Do** anular todo el movimiento con `prefers-reduced-motion`.

### Don't:
- **Don't** resumir con tarjetas de indicadores, donas ni un menú lateral de panel.
- **Don't** llevar el verde portal, el oliva, el azul de foco del portal ni el negro del pie a la carcasa de la aplicación; son de la entrada.
- **Don't** usar Cinzel fuera del nombre de la universidad.
- **Don't** usar la franja de riesgo fuera de la firma del proyecto (entrada y cabecera): sus tres colores significan niveles, no son adorno.
- **Don't** poner un color de nivel como texto sobre blanco ni dejar un nivel expresado solo con color.
- **Don't** enlazar un portal sin URL confirmada; se muestra como texto apagado.
- **Don't** cargar fuentes ni recursos desde internet: la aplicación debe funcionar sin conexión.
- **Don't** usar fotografías de la sede ni inventar imágenes institucionales.
- **Don't** mostrar nombres, correos ni códigos de estudiantes reales en material público.
- **Don't** usar fuentes de iconos, emoji ni glifos de texto como iconos.
