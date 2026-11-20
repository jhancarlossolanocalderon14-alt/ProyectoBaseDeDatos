---
name: riskmap
description: Mapas de Riesgo USB, plataforma de riesgo académico de la Universidad Simón Bolívar, sede Cúcuta. Sistema de diseño versión 2, «Institucional sobrio».
colors:
  verde-50: "#F1F9F3"
  verde-100: "#E5F4E7"
  verde-200: "#CCE9D0"
  verde-300: "#A2D2AA"
  verde-400: "#64B375"
  verde-500: "#09843B"
  verde-600: "#216B37"
  verde-700: "#19572B"
  verde-800: "#12401F"
  verde-900: "#0D2814"
  neutro-0: "#FFFFFF"
  neutro-25: "#F9FAF9"
  neutro-50: "#F4F6F4"
  neutro-100: "#E9ECEA"
  neutro-200: "#DBDFDC"
  neutro-300: "#C5CAC6"
  neutro-400: "#8D928D"
  neutro-500: "#707771"
  neutro-600: "#565D57"
  neutro-700: "#3E443F"
  neutro-800: "#2A302B"
  neutro-900: "#171C18"
  rojo-tinte: "#FEEEEB"
  rojo-borde: "#FACAC4"
  rojo-relleno: "#DC6E64"
  rojo-solido: "#C1413A"
  rojo-tinta: "#822823"
  amarillo-tinte: "#FEF4E4"
  amarillo-borde: "#FCD8A2"
  amarillo-relleno: "#F7BE5F"
  amarillo-solido: "#B57F0B"
  amarillo-tinta: "#6C4C0E"
  menta-tinte: "#E4F8EE"
  menta-borde: "#BDE6D3"
  menta-relleno: "#80D1AF"
  menta-solido: "#2D9570"
  menta-tinta: "#17543E"
  gris-tinte: "#EBEDEB"
  gris-borde: "#D1D5D2"
  gris-relleno: "#D5D9D5"
  gris-solido: "#787D79"
  gris-tinta: "#4E544F"
  azul-tinte: "#ECF5FE"
  azul-borde: "#C4DAF2"
  azul-solido: "#3772AC"
  azul-tinta: "#205282"
  firma-tinta: "#1B211D"
  firma-franja-verde: "#3CC165"
  firma-franja-amarillo: "#F2C230"
  firma-franja-rojo: "#E2483B"
  portal-banner-carga: "#0B3A22"
  portal-olive: "#4F6B33"
  portal-sede: "#D6EADC"
  portal-field: "#7D9184"
  portal-field-hover: "#536A5C"
  portal-focus: "#80BDFF"
  portal-autofill: "#E8F0FE"
  portal-trama-fondo: "#EFF2F0"
  portal-trama-oliva: "#68773F"
  portal-trama-verde: "#174F2B"
  portal-trama-menta: "#96C7A4"
  portal-destello: "#22E36A"
  portal-destello-luz: "#D9FFE5"
  portal-destello-resplandor: "#4BEF8C"
typography:
  seal-name:
    fontFamily: "Cinzel, Times New Roman, serif"
    fontSize: "27px"
    fontWeight: 700
    lineHeight: 1
  official-line:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "7.6px"
    fontWeight: 600
    lineHeight: 1.2
  project-lockup:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "20px"
    fontWeight: 700
    lineHeight: 1.04
    letterSpacing: "0.02em"
  headline:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "28px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  figure-total:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "28px"
    fontWeight: 700
    lineHeight: 1.1
    fontFeature: "tnum"
  figure:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "24px"
    fontWeight: 700
    lineHeight: 1.15
    fontFeature: "tnum"
  title:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "20px"
    fontWeight: 600
    lineHeight: 1.3
  subtitle:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "18px"
    fontWeight: 600
    lineHeight: 1.35
  body:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.55
  table:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.4
    fontFeature: "tnum"
  label:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 600
    lineHeight: 1.35
  chip:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1.45
  caption:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.45
rounded:
  sm: "4px"
  md: "6px"
  lg: "8px"
  pill: "999px"
spacing:
  "1": "4px"
  "2": "8px"
  "3": "12px"
  "4": "16px"
  "5": "20px"
  "6": "24px"
  "8": "32px"
  "10": "40px"
  "12": "48px"
  "16": "64px"
components:
  button-primary:
    backgroundColor: "{colors.verde-500}"
    textColor: "{colors.neutro-0}"
    typography: "{typography.label}"
    rounded: "{rounded.md}"
    padding: "0 16px"
    height: "44px"
  button-primary-hover:
    backgroundColor: "{colors.verde-600}"
  button-secondary:
    backgroundColor: "{colors.neutro-0}"
    textColor: "{colors.neutro-900}"
    rounded: "{rounded.md}"
    padding: "0 16px"
    height: "44px"
  button-secondary-hover:
    backgroundColor: "{colors.neutro-25}"
  button-danger:
    backgroundColor: "{colors.neutro-0}"
    textColor: "{colors.rojo-solido}"
    rounded: "{rounded.md}"
    height: "44px"
  button-danger-hover:
    backgroundColor: "{colors.rojo-tinte}"
  button-row:
    padding: "0 12px"
    height: "36px"
  input:
    backgroundColor: "{colors.neutro-0}"
    textColor: "{colors.neutro-900}"
    rounded: "{rounded.md}"
    padding: "10px 12px"
    height: "44px"
  input-disabled:
    backgroundColor: "{colors.neutro-50}"
    textColor: "{colors.neutro-600}"
  page-band:
    backgroundColor: "{colors.neutro-0}"
    textColor: "{colors.neutro-900}"
    padding: "20px 24px 24px"
    width: "100%"
  page-column:
    padding: "0 24px"
    width: "1240px"
  card:
    backgroundColor: "{colors.neutro-0}"
    rounded: "{rounded.lg}"
    padding: "24px"
  table-header:
    backgroundColor: "{colors.neutro-50}"
    textColor: "{colors.neutro-600}"
    typography: "{typography.label}"
    rounded: "{rounded.lg}"
    padding: "10px 12px"
  sidebar:
    backgroundColor: "{colors.verde-700}"
    textColor: "{colors.verde-200}"
    width: "84px"
  sidebar-expanded:
    width: "256px"
  sidebar-item:
    height: "48px"
    rounded: "24px 0 0 24px"
  sidebar-active-tab:
    backgroundColor: "{colors.neutro-50}"
    textColor: "{colors.verde-700}"
    rounded: "24px 0 0 24px"
  level-chip-red:
    backgroundColor: "{colors.rojo-tinte}"
    textColor: "{colors.rojo-tinta}"
    typography: "{typography.chip}"
    rounded: "{rounded.pill}"
    padding: "2px 10px 2px 8px"
  level-chip-yellow:
    backgroundColor: "{colors.amarillo-tinte}"
    textColor: "{colors.amarillo-tinta}"
  level-chip-green:
    backgroundColor: "{colors.menta-tinte}"
    textColor: "{colors.menta-tinta}"
  level-chip-none:
    backgroundColor: "{colors.gris-tinte}"
    textColor: "{colors.gris-tinta}"
  level-bar:
    rounded: "{rounded.md}"
    height: "24px"
  level-bar-large:
    height: "36px"
  level-bar-red:
    backgroundColor: "{colors.rojo-relleno}"
    textColor: "{colors.neutro-900}"
  level-bar-yellow:
    backgroundColor: "{colors.amarillo-relleno}"
    textColor: "{colors.neutro-900}"
  level-bar-green:
    backgroundColor: "{colors.menta-relleno}"
    textColor: "{colors.neutro-900}"
  level-bar-none:
    backgroundColor: "{colors.gris-relleno}"
    textColor: "{colors.neutro-900}"
  notice-success:
    backgroundColor: "{colors.verde-50}"
    textColor: "{colors.verde-700}"
    rounded: "{rounded.md}"
    padding: "12px 16px"
  notice-error:
    backgroundColor: "{colors.rojo-tinte}"
    textColor: "{colors.rojo-tinta}"
  notice-warning:
    backgroundColor: "{colors.amarillo-tinte}"
    textColor: "{colors.amarillo-tinta}"
  notice-info:
    backgroundColor: "{colors.azul-tinte}"
    textColor: "{colors.azul-tinta}"
  drop-zone:
    backgroundColor: "{colors.verde-50}"
    textColor: "{colors.neutro-900}"
    rounded: "{rounded.lg}"
    padding: "24px"
    height: "160px"
  portal-card:
    backgroundColor: "{colors.neutro-0}"
    rounded: "16px"
    width: "480px"
  portal-header:
    backgroundColor: "{colors.portal-banner-carga}"
    height: "170px"
---

# Design System: riskmap

<!-- Versión 2 (2026-11-19). Especificación completa, con la verificación de contraste y la tabla de
     cambios frente a la versión 1: docs/sistema-de-diseno/MASTER.md. Valores:
     riskmap/static/css/tokens.css. Guía viva: docs/sistema-de-diseno/vista-previa.html. -->

## Overview

**Creative North Star: «Institucional sobrio»**

Una herramienta de trabajo para docentes y directivos de la Universidad Simón Bolívar, sede Cúcuta,
que se siente oficial (de la familia de Aula Extendida y el Portal Universitario) pero tranquila.
La mayor parte de la pantalla es blanca o gris muy claro y el color aparece solo donde significa
algo: el verde Unisimón identifica (firma, barra lateral, una acción principal por zona) y los colores de
nivel informan (siempre con texto e icono). Estilo base: minimalismo suizo, recomendado por la
skill `ui-ux-pro-max` para tableros y herramientas profesionales.

Cada pantalla se lee igual: cabecera fija con la firma institucional; a la izquierda, la barra
lateral verde con los iconos de las secciones del rol (su nombre aparece en un globo al pasar el
mouse; el botón de abajo la expande con los nombres) y marca la sección actual con una pestaña del gris de la página curvada hacia afuera; a la
derecha, sobre ese mismo gris, el encabezado con filete que dice dónde se está (migas, título,
«Programa X · periodo Y», acciones y filtros) y, en las vistas de riesgo, el resumen por nivel;
luego la columna de 1240 px con las tablas en tarjetas blancas. El inicio de sesión se aparta a
propósito: es una tarjeta al estilo del portal estudiantil de la sede (reglas propias en
`docs/sistema-de-diseno/pantallas/acceso.md`). Todo funciona sin internet.

**Key Characteristics:**
- Verde oficial `#09843B` (manual de identidad de Unisimón y logo) con una escala calculada en OKLCH.
- Neutros casi puros: la saturación general es baja.
- Niveles de riesgo en tinte, borde, relleno, icono y tinta; cada nivel con un icono de forma propia.
- Source Sans 3 para todo, con cifras tabulares. El nombre de la universidad del inicio de sesión
  va dentro del banner del usuario (imagen); Cinzel queda disponible pero sin uso.
- CSS propio en cuatro capas (`tokens`, `base`, `componentes`, `pantallas`), sin dependencias.

## Colors

Un solo acento verde institucional sobre neutros casi puros; los tres niveles de riesgo son el
único color fuerte del contenido; los estados van en pares de tinte y tinta.

### Primary
- **Verde Unisimón** (verde-500, `#09843B`): botón principal, anillo de foco, iconos de marca,
  sello de la firma. No se modifica y no se usa como color de texto sobre tintes.
- **Verde 600 / 700**: enlaces y migas (600), hover del botón y del enlace (600/700), barra
  lateral (700, hermano sobrio del verde profundo del banner) y texto sobre su pestaña activa (700).
- **Verde 50 / 100 / 200**: selección, zona de arrastre, avisos de confirmación, inicial de la
  cuenta, iconos y nombres de la barra lateral en reposo (200).

### Neutral
- **Lienzo** (neutro-50), **superficie** (blanco), **superficie sutil** (neutro-25: hover de fila,
  tarjeta de ayuda), **superficie hundida** (neutro-50: cabecera de tabla, campo bloqueado).
- **Texto** (neutro-900) y **texto secundario** (neutro-600); placeholder neutro-500 solo sobre blanco.
- **Bordes**: neutro-200 (tarjetas, banda), neutro-100 (entre filas), neutro-400 y 500 (campos y
  su hover, 3,17:1 sobre blanco).

### Tertiary (niveles de riesgo y estados)
- **Rojo · Atención prioritaria**, **amarillo · Requiere atención**, **menta · Bajo / Normal**
  (matiz 165, distinto del verde de marca) y **gris · Sin datos**: tinte (fondo de etiqueta),
  borde, relleno (barra), sólido (icono) y tinta (texto).
- **Estados**: confirmación con la escala verde, error con la familia roja, aviso con la amarilla e
  información con la azul.
- **Firma**: la franja de tres colores conserva los del banner del usuario (`firma-franja-*`).
- **Portal**: los colores `portal-*` son solo del inicio de sesión.

### Named Rules
**The One Green Rule.** El único color de marca es el verde Unisimón y su escala; todo lo demás es
neutro, un nivel de riesgo o un estado.

**The One Action Rule.** Una sola acción verde llena por zona; las demás son secundarias (neutras),
discretas (enlace) o de peligro.

**The Pair Rule.** Un estado o un nivel se expresa con su tinte y su tinta; el tono sólido queda
para el icono, el punto o la franja, nunca como texto sobre blanco.

**The Shape Rule.** Un nivel nunca se comunica solo con color: lleva su nombre y su icono
(triángulo, círculo con exclamación, círculo con visto bueno, círculo con guion).

**The Portal Exception Rule.** Los colores `portal-*` pertenecen solo al inicio de sesión: la tarjeta
de acceso y su fondo, una trama isométrica de líneas oliva, verde y menta recorrida por destellos de
luz verde neón (referencia del usuario). Es el único movimiento continuo del sistema.

## Typography

**Display Font:** Cinzel (con Times New Roman, serif), `static/fonts/cinzel-latin.woff2`. Sin uso
desde el 2026-11-20: la cabecera de la tarjeta de acceso es el banner del usuario como imagen.
**Body Font:** Source Sans 3 variable, 200 a 900 (con Segoe UI, system-ui, Arial, sans-serif),
`static/fonts/source-sans-3-latin.woff2`.

### Hierarchy
- **Headline** (700, 28 px; 24 px bajo 768 px): h1 de la banda, en tinta.
- **Cifra total** (700, 28 px, tabular) y **cifra** (700, 24 px, tabular): resumen y fichas.
- **Title** (600, 20 px): h2 de tarjeta. **Subtitle** (600, 18 px): h3.
- **Body** (400, 16 px, 1,55): párrafos de 70 ch como máximo.
- **Table** (400, 15 px, tabular): celdas; cifras a la derecha.
- **Label** (600, 14 px): etiquetas de campo, cabecera de tabla, migas.
- **Chip** (600, 13 px) y **caption** (400, 13 px): etiquetas, ayudas, pie. Nada menor de 13 px
  salvo la línea oficial de la firma.

### Named Rules
**The Seal Rule.** Cinzel solo para el nombre de la universidad (tarjeta de acceso).

**The Tabular Rule.** Toda cifra que se compara va con cifras tabulares, y en tabla a la derecha.

## Layout

Cabecera fija de 72 px (56 px bajo 768 px) a todo el ancho. Debajo, la barra lateral fija de 84 px
(64 px bajo 768 px; 256 px desplegada, por encima de la página) y, a su derecha, el encabezado con
filete y una columna de 1240 px con 24 px de margen (16 px bajo 768 px) con las tarjetas a 20 px
entre ellas. Puntos de quiebre: 1024 px (cuenta en su inicial, vistas con ayuda en una columna),
768 px (tablas de casos apiladas, filtros a todo el ancho, barra lateral angosta, «Cerrar sesión» en
icono), y solo para la firma y el acceso 480 px.

### Named Rules
**The Band Rule.** Cada pantalla se presenta en su encabezado: migas, título, contexto y acciones. El
resumen por nivel se lee como total, barra y leyenda separados por filetes, nunca como tarjetas de
indicadores.

**The Curved Tab Rule.** La sección actual se marca con la pestaña curvada hacia afuera, del mismo
gris de la página; por eso el encabezado y el lienzo junto a la barra son de ese gris, nunca blancos.

## Elevation & Depth

Sistema plano: el borde define el contenedor y la sombra solo acompaña. Tarjetas con `sombra-1`
(`0 1px 2px` al 6 %); la cabecera gana `sombra-cabecera` cuando el contenido pasa por debajo; la
tarjeta de acceso usa `sombra-3`. Botones y campos no llevan sombra.

## Shapes

Radios de 4 px (casillas, código, tarjeta de acceso), 6 px (botones, campos, avisos, barra de
niveles), 8 px (tarjetas, tablas, zona de arrastre) y píldora (etiquetas). Filetes de 1 px; foco de
2 px desplazado 2 px; la franja de la firma (5 px) es la única línea gruesa. La pestaña activa de
la barra lateral es redondeada a la izquierda (24 px) con curvas hacia afuera de 16 px a la derecha.

## Components

- **Botones:** 44 px, radio 6 px, 600 15 px, icono de 18 px. Principal verde, secundario blanco con
  borde gris y texto en tinta, peligro blanco con texto rojo, compacto de 36 px solo con puntero fino.
- **Campos:** blancos, borde gris de 1 px, 44 px, etiqueta encima; foco verde de 2 px; error con
  borde rojo, `aria-invalid` y mensaje con icono debajo; bloqueados en superficie hundida.
- **Avisos:** macro `aviso(tipo)`: confirmación, error (`role="alert"`), aviso e información, con icono.
- **Tablas:** cabecera gris hundida en tipo oración, filas con filete suave, hover sutil.
- **Etiqueta de nivel:** píldora con tinte, borde, tinta e icono del nivel (macro `nivel()`).
- **Barra de niveles:** apilada, 24 px (36 px la grande), rellenos medios con cifra en tinta, se
  revela de izquierda a derecha en 600 ms.
- **Firma:** el escudo de la universidad, un filete y «MAPAS DE / RIESGO USB» con su franja (sin el
  logotipo «Universidad Simón Bolívar», decisión del usuario del 2026-11-19). El escudo (62 px; 44 px
  bajo 768 px) se centra sobre los iconos de la barra lateral y deja el mismo aire a la izquierda,
  arriba y abajo (17 px; 14 px en celular).
- **Barra lateral:** verde 700; iconos de 20 px que dicen lo mismo que el nombre de su sección;
  colapsada, cada icono muestra su nombre en un globo oscuro al pasar el mouse o al enfocarlo; el botón
  de abajo (flecha doble) la expande con los nombres y lo recuerda (en celular queda encima y no se
  recuerda). Pestaña activa del gris de la página que sigue al mouse con un leve rebote
  (`static/js/lateral.js`). Expandida empuja la página, sin sombra, en 340 ms con `--curva-lateral`;
  se contrae en 260 ms.
- **Inicio de cada rol:** el saludo sobre la trama del inicio de sesión (desvanecida hacia el texto),
  cuatro tarjetas con cifras del periodo (cada una lleva a donde se revisa; la de atención
  prioritaria con el icono y el tinte rojo del nivel) y tres accesos rápidos con icono y una línea.
- **Administración:** dominios en cuadrícula 2×2 con encabezado (icono blanco sobre verde, nombre,
  una línea y ayuda «?») y tablas con icono propio y conteo. Cada tabla con nombre y columnas para
  la persona, «Nuevo registro» arriba a la derecha y el formulario en un panel lateral (`<dialog>`,
  460 px, entra desde la derecha). Usuarios con avatar de iniciales e insignia de rol (verde,
  azul, gris); reglas con puntos en píldoras de nivel (0 verde, menos de 20 amarillo, 20 o más rojo)
  e indicadores con icono propio; bitácora con celdas de dos líneas, sin desplazamiento horizontal.
- **Estado vacío:** icono en un círculo verde suave, título que dice qué falta y cómo se llena.
- **Zona de arrastre:** verde 50 con borde discontinuo gris; al arrastrar, borde verde.

## Do's and Don'ts

### Do:
- **Do** usar el verde Unisimón para la acción principal y el foco; verde 600 para enlaces.
- **Do** abrir cada pantalla con su encabezado sobre el gris de la página y su h1 en tinta.
- **Do** mostrar cada nivel con su nombre y su icono; cifras tabulares a la derecha.
- **Do** expresar los estados con el macro `aviso()` y su icono.
- **Do** usar solo tokens de `tokens.css` en los componentes.
- **Do** anular el movimiento con `prefers-reduced-motion`.

### Don't:
- **Don't** usar verde para títulos de página, cabeceras de tabla o bordes decorativos.
- **Don't** poner más de una acción verde llena por zona.
- **Don't** usar el verde menta de nivel como marca, ni el verde de marca como nivel.
- **Don't** resumir las vistas de riesgo con tarjetas de indicadores ni donas (las tarjetas de cifras
  son solo del inicio, pedido del usuario del 2026-11-20).
- **Don't** poner fondos blancos junto a la barra lateral: rompen la pestaña curvada.
- **Don't** usar rótulos pequeños en mayúsculas sobre los títulos.
- **Don't** llevar los colores `portal-*` fuera del inicio de sesión.
- **Don't** cargar fuentes, scripts o imágenes desde internet.
- **Don't** mostrar nombres, correos ni códigos reales de estudiantes en material público.
- **Don't** usar emojis, fuentes de iconos ni glifos como iconos.
