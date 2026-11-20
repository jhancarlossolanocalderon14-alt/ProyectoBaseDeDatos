# Sistema de diseño · Mapas de Riesgo USB (versión 2)

> **Cómo se usa:** antes de construir una pantalla, revisa si existe
> `docs/sistema-de-diseno/pantallas/<pantalla>.md`. Si existe, sus reglas **mandan** sobre
> este archivo; si no, se siguen las de aquí. Los valores viven en
> [`riskmap/static/css/tokens.css`](../../riskmap/static/css/tokens.css) y la guía viva de
> componentes en [`vista-previa.html`](vista-previa.html), que carga las mismas hojas que la aplicación.

**Proyecto:** Mapas de Riesgo USB (paquete `riskmap`) · Universidad Simón Bolívar, sede Cúcuta
**Fecha:** 2026-11-19 · aplicado a la aplicación el mismo día
**Categoría:** herramienta interna de análisis académico (tablero de datos con tablas)
**Estilo base:** Minimalismo suizo, la recomendación de la skill `ui-ux-pro-max` para tableros y
herramientas profesionales, aplicado con los colores institucionales de Unisimón.
**Pila:** Flask + plantillas Jinja + CSS propio. No hace falta otra tecnología (ver §11).

---

## 1. Dirección

**«Institucional sobrio».** La aplicación es una herramienta de trabajo para docentes y directivos.
Tiene que sentirse oficial (de la familia de Aula Extendida y el Portal Universitario), pero
tranquila: la mayor parte de la pantalla es blanca o gris muy claro, y el color aparece solo donde
significa algo.

- **El verde Unisimón identifica**: la firma, la barra lateral y la acción principal de cada pantalla.
- **Los colores de nivel informan**: rojo, amarillo y verde de riesgo son el único color fuerte del
  contenido, y siempre van con texto e icono.
- **Todo lo demás es neutro**: tablas, bordes, títulos y textos secundarios.

Palabras guía: limpio, legible, sereno, preciso, confiable.

## 2. Qué cambió respecto a la versión 1

La versión 1 era la interfaz anterior. La versión 2 conserva su estructura y sus decisiones de
identidad, y le baja la saturación:

| Elemento | Versión 1 | Versión 2 | Por qué |
|---|---|---|---|
| Verde de marca | `#008334` (aproximado) | **`#09843B`**, el oficial del manual | Coincide con el logo y con el manual de identidad |
| Neutros | Grises verdosos (`#f4f7f4`, `#d6e4da`) | Grises casi puros con apenas un rastro de verde | Menos tinte verde en toda la pantalla |
| Franja de página | Verde lavado a todo el ancho | **Blanca** con filete inferior; el h1 en tinta | El verde queda para la marca y la acción |
| Cabecera de tabla | Verde lavado con texto verde | Gris hundido con texto gris oscuro | Las tablas se leen como datos, no como marca |
| Botón secundario | Texto verde | Texto en tinta y borde gris | Una sola acción verde por zona |
| Niveles de riesgo | Saturados (`#e2483b`, `#3cc165`) | Rellenos medios y tintes suaves; **icono con forma distinta por nivel** | Menos estridentes y distinguibles sin color (daltonismo) |
| Verde de «riesgo bajo» | Igual de verde que la marca | Verde menta (matiz 165) | No se confunde «bajo riesgo» con «botón» |
| Tarjetas | Radio de 12 px | Radio de 8 px y sombra mínima | Más sobrio y profesional |
| Errores de formulario | Solo como aviso arriba | Aviso arriba **y** mensaje junto al campo (`.campo-error`) | Regla de la skill: el error va cerca del campo. Hoy el servidor rechaza el formulario completo, así que los formularios existentes solo muestran el aviso |
| Navegación | Menú horizontal `#005d26` bajo la firma | **Barra lateral** verde 700 con pestaña activa curvada (decisión del usuario, 2026-11-19) | Iconos siempre a la vista; globo con el nombre al pasar el mouse y botón inferior para expandirla |
| Nombre del proyecto | ALERTAS DE RIESGO USB | **MAPAS DE RIESGO USB** (decisión del usuario, 2026-11-19) | |
| Inicio de cada rol | Bienvenida y lista «Qué puedes hacer» | Solo la bienvenida, con la acción principal | Las secciones ya están en la barra lateral |
| Tarjeta de acceso | Banner en imagen y pie negro de contacto | Firma en HTML sobre el verde del banner; sin pie | El nombre nuevo es texto; el pie se quitó (decisión del usuario) |
| Avisos | Verdes salvo los errores; algunos sin icono | Cuatro estados (confirmación, error, aviso, información), siempre con icono | Los avisos de advertencia salían verdes, como si todo estuviera bien |
| Campos bloqueados | Iguales a los editables | Fondo hundido y texto secundario | Se ve de un vistazo qué no se puede editar |
| Puntos de quiebre | 900, 800, 760, 700, 640, 520 y 440 px | 1024 y 768 px, más 640 y 480 px solo para la firma y el acceso | Menos casos y más previsibles |
| Hojas de estilo | Un `main.css` de 600 líneas | `tokens.css`, `base.css`, `componentes.css` y `pantallas.css`, en capas | Cada valor sale de un token; cada pieza tiene su lugar |

**No cambian:**
- la firma de la cabecera, copiada del banner institucional;
- la tarjeta de acceso al estilo del portal estudiantil;
- Source Sans 3 para el trabajo y Cinzel solo para el nombre de la universidad;
- la barra apilada como resumen por nivel;
- las tablas que se apilan en celular;
- el funcionamiento sin internet.

## 3. Color

### Paleta primitiva

Verde Unisimón: el 500 es el oficial. El resto de la escala se calculó en OKLCH con el mismo matiz
(150°); los tintes claros llevan poco croma.

| Paso | 50 | 100 | 200 | 300 | 400 | **500** | 600 | 700 | 800 | 900 |
|---|---|---|---|---|---|---|---|---|---|---|
| Verde | `#F1F9F3` | `#E5F4E7` | `#CCE9D0` | `#A2D2AA` | `#64B375` | **`#09843B`** | `#216B37` | `#19572B` | `#12401F` | `#0D2814` |

Neutros: grises casi puros, con croma de 0,002 a 0,012 en el matiz del verde.

| Paso | 0 | 25 | 50 | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Neutro | `#FFFFFF` | `#F9FAF9` | `#F4F6F4` | `#E9ECEA` | `#DBDFDC` | `#C5CAC6` | `#8D928D` | `#707771` | `#565D57` | `#3E443F` | `#2A302B` | `#171C18` |

Niveles de riesgo e información. Cada uno tiene cinco tonos con un papel fijo:

| Familia | Tinte (fondo) | Borde | Relleno (barra) | Sólido (icono) | Tinta (texto) |
|---|---|---|---|---|---|
| Rojo · Atención prioritaria | `#FEEEEB` | `#FACAC4` | `#DC6E64` | `#C1413A` | `#822823` |
| Amarillo · Requiere atención | `#FEF4E4` | `#FCD8A2` | `#F7BE5F` | `#B57F0B` | `#6C4C0E` |
| Menta · Bajo / Normal | `#E4F8EE` | `#BDE6D3` | `#80D1AF` | `#2D9570` | `#17543E` |
| Gris · Sin datos | `#EBEDEB` | `#D1D5D2` | `#D5D9D5` | `#787D79` | `#4E544F` |
| Azul · Información | `#ECF5FE` | `#C4DAF2` | — | `#3772AC` | `#205282` |

### Tokens semánticos (los únicos que usan los componentes)

| Papel | Token | Valor |
|---|---|---|
| Acción principal, foco, sello | `--color-marca` | verde 500 `#09843B` |
| Hover y presionado de la acción | `--color-marca-hover` / `--color-marca-presionado` | verde 600 / 700 |
| Texto sobre la marca | `--color-sobre-marca` | blanco |
| Selección y zona de arrastre | `--color-marca-suave` / `--color-marca-suave-hover` | verde 50 / 100 |
| Enlaces y migas | `--color-enlace` / `--color-enlace-hover` | verde 600 / 700 |
| Barra lateral | `--color-menu` | verde 700 |
| Texto de la barra (reposo / hover) | `--color-menu-texto` / `--color-menu-texto-activo` | verde 200 / blanco |
| Texto sobre la pestaña activa | `--color-menu-indicado` | verde 700 sobre el gris de la página (7,93:1) |
| Fondo de la aplicación | `--color-lienzo` | neutro 50 |
| Tarjetas y campos | `--color-superficie` | blanco |
| Hover de fila, tarjeta de ayuda | `--color-superficie-sutil` | neutro 25 |
| Cabecera de tabla, código | `--color-superficie-hundida` | neutro 50 |
| Texto principal / secundario | `--color-texto` / `--color-texto-secundario` | neutro 900 / 600 |
| Placeholder (solo sobre blanco) | `--color-texto-placeholder` | neutro 500 |
| Bordes de tarjeta / entre filas | `--color-borde` / `--color-borde-sutil` | neutro 200 / 100 |
| Borde de campo (reposo / hover) | `--color-borde-control` / `--color-borde-control-hover` | neutro 400 / 500 |
| Estados del sistema | `--color-{exito,error,aviso,info}-{fondo,borde,texto}` | tinte, borde y tinta de su familia |
| Nivel de riesgo | `--nivel-{rojo,amarillo,verde,sin-datos}-{fondo,borde,relleno,icono,texto}` | familia del nivel |
| Cifra dentro de la barra | `--nivel-cifra` | neutro 900 en todos los niveles |

La clase CSS sale directamente del dato: `nivel-{codigo}`, con el `codigo` de `nivel_riesgo`
(`rojo`, `amarillo`, `verde`) o `sin_datos`. Cada clase toma sus tokens `--nivel-{codigo}-*`
(`sin-datos`, con guion).

### Reglas de color

1. **Un solo verde de marca.** El verde Unisimón y su escala son el único color de identidad.
   Fuera de la firma, el verde lleno (500) aparece solo en **una** acción principal por zona.
2. **El verde oficial no es color de texto.** Sobre blanco da 4,80:1, pero sobre tintes baja de
   4,5:1. Para texto verde se usa el 600 (enlaces) o el 700 (títulos sobre tinte).
3. **Par tinte + tinta.** Un estado o un nivel se muestra con su fondo claro y su texto oscuro;
   el tono sólido solo se usa en el icono, el punto o la franja, nunca como texto sobre blanco.
4. **Nunca solo color.** Cada nivel lleva su nombre y un icono de forma distinta:
   - Atención prioritaria: triángulo;
   - Requiere atención: círculo con signo de exclamación;
   - Bajo / Normal: círculo con visto bueno;
   - Sin datos: círculo con guion.
5. **Los colores de la firma son de la firma.** La franja verde, amarilla y roja de la firma del
   proyecto (`--firma-franja-*`) conserva los colores del banner del usuario y no se usa para
   datos. Los datos usan los tokens `--nivel-*`.

### Contraste verificado (WCAG 2.2)

Calculado con la fórmula de luminancia relativa de WCAG.

| Par | Contraste | Mínimo |
|---|---|---|
| Texto principal sobre blanco / sobre lienzo | 17,27 / 15,90 | 7 |
| Texto secundario sobre blanco / sobre lienzo y cabecera de tabla | 6,78 / 6,24 | 4,5 |
| Blanco sobre verde oficial (botón) | 4,80 | 4,5 |
| Blanco sobre verde 700 (barra lateral, hover) | 8,61 | 4,5 |
| Verde 200 sobre verde 700 (barra lateral en reposo) | 6,61 | 4,5 |
| Verde 700 sobre el gris de la página (pestaña activa) | 7,93 | 4,5 |
| Enlace (verde 600) sobre blanco | 6,52 | 4,5 |
| Borde de campo (neutro 400) sobre blanco | 3,17 | 3 (no texto) |
| Anillo de foco (verde 500) sobre blanco | 4,80 | 3 (no texto) |
| Etiquetas de nivel, tinta sobre tinte: rojo · amarillo · menta · gris | 8,19 · 7,20 · 7,99 · 6,60 | 4,5 |
| Cifra (neutro 900) sobre relleno de barra: rojo · amarillo · menta · gris | 5,31 · 10,27 · 9,59 · 12,10 | 4,5 |
| Icono de nivel sobre su tinte: rojo · amarillo · menta · gris | 4,56 · 3,21 · 3,36 · 3,56 | 3 (no texto) |
| Información, tinta sobre tinte | 7,36 | 4,5 |
| Texto de peligro (rojo sólido) sobre blanco | 5,14 | 4,5 |

**Daltonismo.** Separación entre los rellenos de barra, como distancia en OKLab (deuteranopía
simulada con la matriz de Machado 2009):

| Par | Visión normal | Deuteranopía |
|---|---|---|
| Rojo y amarillo | 0,207 | 0,180 |
| Rojo y menta | 0,257 | 0,136 |
| Amarillo y menta | 0,161 | 0,122 |

Los tres pares quedan por encima de 0,10. Además, cada tramo lleva su cifra y la leyenda su nombre.

## 4. Tipografía

| Uso | Familia | Archivo |
|---|---|---|
| Todo el trabajo (títulos, texto, tablas, botones) | **Source Sans 3** variable, 200–900 | `riskmap/static/fonts/source-sans-3-latin.woff2` |
| Solo el nombre de la universidad en la firma | **Cinzel** | `riskmap/static/fonts/cinzel-latin.woff2` |

Source Sans 3 es la fuente de texto del par «Corporate Trust» de la skill (para gobierno, salud y
entornos institucionales) y ya está en el proyecto. Una sola familia con pesos 400, 600 y 700 da
jerarquía suficiente y mantiene la sobriedad. Las tablas y las cifras usan
`font-variant-numeric: tabular-nums`.

| Rol | Tamaño / interlineado | Peso | Notas |
|---|---|---|---|
| Título de página (h1) | 28 / 1,2 (24 en celular) | 700 | Tinta, tracking −0,01 em |
| Cifra total | 28 / 1,1 | 700 | Cifras tabulares |
| Cifra por nivel | 24 / 1,15 | 700 | Cifras tabulares |
| Título de tarjeta (h2) | 20 / 1,3 | 600 | Tinta |
| Subtítulo (h3) | 18 / 1,35 | 600 | |
| Cuerpo | 16 / 1,55 | 400 | Párrafos de 70 ch como máximo |
| Celda de tabla | 15 / 1,4 | 400 | Números alineados a la derecha |
| Etiqueta de campo, cabecera de tabla, migas | 14 / 1,35 | 600 | Cabecera de tabla en texto secundario |
| Etiqueta de nivel, ayuda, pie | 13 / 1,45 | 600 / 400 | Nunca menos de 13 px |

**Regla del sello:** Cinzel no se usa para títulos, botones, datos ni para el nombre del proyecto.

## 5. Espaciado, forma y profundidad

- **Espaciado** (base 4 px, densidad de tablero): 4 · 8 · 12 · 16 · 20 · 24 · 32 · 40 · 48 · 64
  (`--esp-1` a `--esp-16`).
  - Relleno de tarjeta: 24 px (16 px en celular).
  - Separación entre tarjetas: 20 px.
  - Separación entre campos: 16 px.
- **Radios:**
  - 4 px: casillas, código y tarjeta de acceso;
  - 6 px: botones, campos, avisos y barra de niveles;
  - 8 px: tarjetas, tablas y zona de arrastre;
  - píldora: etiquetas.
- **Líneas:** filetes de 1 px. El foco es un contorno de 2 px desplazado 2 px.
- **Profundidad:** el borde define el contenedor y la sombra solo acompaña.
  - `--sombra-1`: tarjetas, siempre con su borde.
  - `--sombra-2`: desplegables.
  - `--sombra-3`: diálogos y tarjeta de acceso.
  - `--sombra-cabecera`: la cabecera, cuando el contenido pasa por debajo.
  - Botones y campos no llevan sombra.

## 6. Diseño de pantalla

```text
┌──────────────────────────────────────────────────────────────────────────┐
│ [escudo] │ MAPAS DE RIESGO USB                                 Cuenta│  blanco, 72 px, fija
├──────┬───────────────────────────────────────────────────────────────────┤
│ ▓▓▓▓ │ ENCABEZADO  Mapa de riesgo › Semestre                             │  gris de la página,
│  ⌂   │   Título de la pantalla (h1)                  [filtros] [acción]  │  filete inferior
│ ╭────┤   Programa X · Periodo 2026-2                                     │
│ (▣    ←── pestaña activa: gris de la página, curvas hacia afuera        │
│ ╰────┤   ┌ Resumen por nivel: total · barra apilada · leyenda ┐          │
│  ⇪   ├───────────────────────────────────────────────────────────────────┤
│  ▤   │ LIENZO (gris 50) · columna de 1240 px                             │
│  ≡   │   ┌ Tarjeta ────────────────────────────────┐                     │
│      │   │ h2 + acción · tabla                     │                     │
│ BARRA│   └─────────────────────────────────────────┘                     │
│ 84 px│ PIE  Universidad Simón Bolívar · Barranquilla y Cúcuta – Colombia │
└──────┴───────────────────────────────────────────────────────────────────┘
  Al pasar el mouse sobre un icono aparece su nombre; el botón de abajo expande la barra a 256 px.
```

- **Columna:** máximo 1240 px, margen lateral de 24 px (16 px bajo 768 px).
- **Cabecera:** fija arriba, de 72 px (56 px bajo 768 px), con `scroll-padding-top` del mismo alto
  más 16 px.
- **Barra lateral:** fija bajo la cabecera, de 84 px (64 px bajo 768 px); desplegada mide 256 px y
  queda por encima de la página sin moverla.
- **Puntos de quiebre:**
  - bajo 1024 px: la cuenta queda en su inicial y las vistas con ayuda pasan de dos columnas a una;
  - bajo 768 px: las tablas de casos se apilan, los filtros ocupan todo el ancho, la barra lateral
    se angosta a 64 px, la cabecera baja a 56 px con el escudo de 44 px y «Cerrar sesión» queda en icono;
  - bajo 480 px (solo la firma y el acceso): el nombre del proyecto baja a 15 px y la firma de la
    tarjeta de acceso se apila.
- **Rejillas:** `auto-fit` con mínimos.
  - Leyenda del resumen: 160 px.
  - Filtros: 200 px.
  - Lista de tablas: 190 px.
- **Sin desplazamiento horizontal de la página.** Una tabla ancha se desplaza dentro de su tarjeta.

## 7. Componentes

Dónde está cada componente en la aplicación:

| Componente | En la app |
|---|---|
| Barra lateral | `nav.lateral` en `base.html` (`.lateral-panel`, `.lateral-pista`, `.lateral-indicador`, `.lateral-lista`), con `static/js/lateral.js` |
| Encabezado de página | `.banda` en `base.html` (bloque `banda`), con `.migas`, `.banda-cabeza`, `.banda-titulo`, `.banda-contexto` y `.banda-acciones` |
| Resumen por nivel | macro `resumen()` de `riesgo/_macros.html` (`.resumen`, `.resumen-niveles`) |
| Barra de niveles | macro `barra()` de `riesgo/_macros.html` (`.barra-niveles`, `.barra-grande`) |
| Etiqueta de nivel | macro `nivel()` de `riesgo/_macros.html` (`.nivel .nivel-{codigo}` con su icono) |
| Tarjeta | `.card`, `.card-cabeza`, `.card-ayuda` |
| Botón principal / secundario / peligro | `button` o `.button` / `.secondary` / `.danger`; `.boton-fila` para el compacto |
| Acción discreta | `.enlace-accion` |
| Campo, ayuda y error | `label` + `input`/`select`, `.ayuda`, `.campo-error` con `aria-invalid` |
| Aviso | macro `aviso(tipo, titulo)` de `_ui.html` (`.notice` y `.error`, `.aviso` o `.info`); los mensajes flash pasan por `_avisos.html` |
| Tablas | `.tablewrap` con `table`, `.tabla-casos` (se apila en celular) o `.mapa` |
| Etiquetas de estado | `.etiqueta` y `.etiqueta-nuevo`, `.etiqueta-vinculado`, `.etiqueta-nuevo_sin_correo` |
| Zona de arrastre | `.zona-arrastre` (en `pantallas.css`) |
| Estado de error | `.estado-vacio` con `.estado-icono` |

### Firma y cabecera
Decisión del usuario (2026-11-19): sale el logotipo «Universidad Simón Bolívar» y el nombre del
proyecto ocupa su lugar.
- **Escudo:** `--firma-escudo` de ancho (62 px; 44 px bajo 768 px), centrado sobre el eje de los
  iconos de la barra lateral, con el mismo aire a la izquierda, arriba y abajo: 17 px con la
  cabecera de 72 px y la barra de 84 px (14 px en celular). Si cambia el alto de la cabecera o el
  ancho de la barra, se recalcula el ancho del escudo para conservar esa igualdad.
- Un filete vertical.
- «MAPAS DE / RIESGO USB» sobre la franja de tres colores (20 px; 16 px bajo 768 px; 15 px bajo
  480 px).

A la derecha va la cuenta: inicial en un círculo verde 50, nombre, rol y «Cerrar sesión» como botón
secundario.
- Bajo 1024 px se ocultan el nombre y el rol; queda la inicial.
- Bajo 768 px, «Cerrar sesión» queda solo con su icono en un cuadrado de 44 px; el texto sigue
  disponible para lectores de pantalla.

### Barra lateral
Referencia del usuario: «Sidebar Menu · Curved outside Active tab».
- **Panel:** verde 700, fijo bajo la cabecera, 84 px de ancho (64 px bajo 768 px).
- **Colapsada:** solo los iconos de 20 px en `--color-menu-texto`, centrados en la pestaña.
- **Globo:** colapsada, al pasar el mouse o enfocar un icono aparece su nombre en un globo oscuro
  (neutro 800, 14 px) a la derecha de la barra, con una flecha hacia el icono.
- **Expandida (256 px):** con el botón de abajo (flecha doble que gira). Empuja la página en pantalla
  ancha y queda encima en celular (tocar fuera o Escape la contrae). La preferencia se recuerda en
  el navegador, salvo en celular. Sin sombra (la pestaña activa y la página se leen como un solo
  gris); muestra el nombre de cada sección (15 px, 600). Los nombres siempre están en el
  documento: los lectores de pantalla los leen aunque la barra esté colapsada.
- **Pestaña activa:** del gris de la página (`--color-lienzo`), redondeada a la izquierda y abierta
  a la derecha, con dos curvas hacia afuera de 16 px arriba y abajo: la sección actual parece
  salir de la página. El texto sobre ella pasa a `--color-menu-indicado`.
- **Movimiento:** con JavaScript la pestaña sigue al mouse o al foco con un leve rebote
  (`--curva-elastica`, 350 ms) y vuelve a la sección actual al salir. Al navegar se desliza a la
  sección nueva (transición entre documentos). Sin JavaScript queda fija en la sección actual.
- **Expansión:** 340 ms con `--curva-lateral` (arranca y llega sin golpe); los nombres entran cuando
  la barra ya va abriendo. Al contraerse los nombres se apagan primero y el panel cierra en 260 ms.
- **Foco:** contorno blanco de 2 px por dentro; verde sobre la pestaña.
- **Secciones e iconos por rol** (el icono dice lo mismo que el nombre):

| Rol | Secciones (icono) |
|---|---|
| Docente | Inicio (casa) · Mis grupos (personas) · Importar reportes (subir) · Mapa de riesgo (mapa) · Priorización (lista ordenada). «Cargar notas desde Excel» está dentro de cada grupo y cuenta como «Mis grupos». |
| Director de Programa | Inicio · Mapa de riesgo · Priorización |
| Administrador | Inicio · Tablas de la base (base de datos) · Cuentas (persona en círculo) · Reglas de alerta (controles deslizantes) · Bitácora de importaciones (reloj con flecha) |

### Encabezado de página
- **Fondo:** el gris de la página, con filete inferior `--color-borde`. Así la pestaña activa de la
  barra lateral se funde con la página a cualquier altura.
- **Migas:** 14 px; enlaces en `--color-enlace` separados por un chevrón gris de 14 px; la página
  actual en texto secundario.
- **Título:** h1 de 28 px en tinta.
- **Contexto:** 16 px en texto secundario, con lo variable en tinta.
- **Filtros y acciones:** a la derecha, alineados abajo.
- **En las vistas de riesgo:** el resumen por nivel debajo.

### Resumen por nivel (componente firma de la app)
- **Contenido:** total (cifra de 28 px y unidad en texto secundario), barra apilada grande y leyenda.
- **Leyenda, por nivel:**
  - icono de nivel de 16 px;
  - cifra de 24 px;
  - porcentaje 600 de 15 px;
  - nombre del nivel en texto secundario.
- **Separación:** filetes verticales de 1 px entre niveles. Nunca tarjetas de indicadores ni donas.
- «Sin datos» solo aparece si hay casos.

### Barra de niveles
- **Tamaño:** 24 px de alto (36 px la grande), radio de 6 px.
- **Tramos:** proporcionales, separados por 2 px de blanco, con el relleno `--nivel-*-relleno` y
  la cifra 700 en `--nivel-cifra`.
- **Accesibilidad:** `role="img"` con la cuenta en texto (`aria-label`).
- **Entrada:** se revela de izquierda a derecha en `--duracion-barra` (600 ms); en las tablas,
  cada fila 30 ms después de la anterior, hasta 12 filas.

### Etiqueta de nivel
- **Forma:** píldora de 13 px, peso 600, con relleno de 2 px arriba y abajo, 10 px a la derecha y
  8 px a la izquierda.
- **Colores:** fondo `--nivel-*-fondo`, texto `--nivel-*-texto` y borde de 1 px `--nivel-*-borde`.
- **Icono:** 14 px en `--nivel-*-icono`, con la forma propia de su nivel (§3, regla 4).
- **Texto:** siempre el nombre del nivel.

### Tablas
- **Contenedor:** dentro de una tarjeta; envoltura con `overflow-x: auto` y radio de 8 px.
- **Cabecera:** `--color-superficie-hundida`, texto secundario 14 px 600 en tipo oración (no
  mayúsculas), filete inferior `--color-borde`.
- **Celdas:** 15 px tabulares, relleno de 10 px arriba y abajo y 12 px a los lados, filete
  `--color-borde-sutil` entre filas.
- **Cifras:** a la derecha.
- **Hover de fila:** `--color-superficie-sutil`.
- **Nombres enlazados:** peso 600, con subrayado al hover.
- **Ordenar:** si una tabla permite ordenar, la cabecera lleva `aria-sort` y un botón con su
  icono.
- **Fila vacía:** centrada, en texto secundario, con una acción si existe.
- **Celular (< 768 px):** las tablas de casos apilan cada fila en dos líneas: código y etiqueta;
  nombre y «Puntaje N». Los motivos van en una tercera línea.

### Botones
- **Medidas comunes:** 44 px de alto, radio de 6 px, texto 600 de 15 px, relleno lateral de 16 px,
  icono de 18 px a 8 px del texto.

| Variante | Reposo | Hover | Uso |
|---|---|---|---|
| Principal | fondo `--color-marca`, texto blanco | `--color-marca-hover` | Una por zona: Guardar, Importar, Ingresar |
| Secundario | fondo blanco, borde `--color-borde-control`, texto tinta | fondo `--color-superficie-sutil`, borde `--color-borde-control-hover` | Cancelar, Filtrar, Cerrar sesión |
| Discreto | sin fondo, texto `--color-enlace` | fondo `--color-marca-suave` | Acciones de fila, «Ver detalle» |
| Peligro | fondo blanco, borde `--color-error-borde`, texto `--color-error-solido` | fondo `--color-error-fondo`, borde `--color-error-solido` | Eliminar, Quitar |

- **Presionado:** baja 1 px.
- **Deshabilitado:** opacidad 0,45 y `cursor: not-allowed`.
- **Enviando:** el texto cambia («Guardando…»), el botón queda deshabilitado y aparece el cursor de
  progreso.
- **Botón compacto (36 px):** solo en filas de tabla y con `@media (pointer: fine)`.

### Campos
- **Forma:** fondo blanco, borde de 1 px `--color-borde-control` (hover
  `--color-borde-control-hover`), radio de 6 px, 44 px de alto y relleno de 10 px por 12 px.
- **Etiqueta:** siempre visible, encima del campo, 14 px 600. El placeholder no la reemplaza.
- **Ayuda:** debajo, 13 px en texto secundario, enlazada con `aria-describedby`.
- **Foco:** contorno de 2 px `--color-foco` desplazado 2 px.
- **Error:**
  - borde `--color-error-solido`;
  - debajo, un mensaje de 13 px 600 en `--color-error-texto` con icono de alerta;
  - `aria-invalid="true"`;
  - además, el aviso de resumen arriba del formulario.
- **Select:** sin apariencia nativa, con chevrón SVG gris a 12 px del borde.
- **Archivo:** botón secundario compacto.

### Avisos
- **Forma:** tinte, borde de 1 px y tinta de su estado (éxito, error, aviso o información), radio
  de 6 px, relleno de 12 px por 16 px.
- **Contenido:** icono de 18 px y título 600.
- **Anuncio:** los errores con `role="alert"`; el resto con `role="status"`.

### Etiquetas de estado (importación)
- **Forma:** píldora de 13 px 600 sin icono.
- **Variantes:**
  - neutra: gris;
  - «Nuevo»: verde 50 con texto verde 700;
  - «Se vincula»: información;
  - «Nuevo (sin correo)»: aviso.
- **Significado:** describen el dato; no son filtros.

### Tarjetas
- **Forma:** fondo blanco, borde de 1 px `--color-borde`, radio de 8 px, `--sombra-1` y relleno
  de 24 px.
- **Cabecera:** h2 a la izquierda y la acción a la derecha.
- **Tarjeta de ayuda:** fondo `--color-superficie-sutil`.

### Zona de arrastre
- **Forma:** mínimo 160 px de alto, borde discontinuo de 2 px `--color-borde-control`, radio de
  8 px, fondo `--color-marca-suave` e icono de 32 px.
- **Hover o arrastre:** fondo `--color-marca-suave-hover` y borde `--color-marca`.
- **Con archivos:** el borde pasa a sólido.
- **Sin JavaScript:** el campo de archivo cubre toda el área.

### Estados vacíos y de carga
- **Vacío:** un aviso de información que dice qué falta y quién lo resuelve (por ejemplo, «No tienes
  grupos asignados»).
- **Error de carga:** tarjeta centrada con el icono de alerta de 40 px en rojo de error, una frase y
  el botón «Reintentar».
- **Carga de más de 300 ms:** esqueleto con el alto final reservado (sin saltos de diseño) o
  texto «Cargando…».

### Pie
Centrado, 13 px en texto secundario, con un punto medio verde entre las partes: «Universidad Simón
Bolívar · Barranquilla y Cúcuta – Colombia · Vigilada Mineducación».

## 8. Movimiento

Sutil (nivel 2 de 10): el movimiento confirma una acción; no decora.

| Qué | Duración | Curva |
|---|---|---|
| Hover (color, fondo, borde) | 120 ms | `--curva-estandar` |
| Cambio de estado | 180 ms | `--curva-estandar` |
| Entrada de página (sube 8 px y aparece) | 320 ms | `--curva-entrada` |
| Barra de niveles | 600 ms | `--curva-entrada` |

- **Navegación:** transición entre documentos (`@view-transition`). La cabecera queda quieta y el
  pestaña activa de la barra lateral se desliza a la sección nueva. Sin soporte, la página
  simplemente cambia.
- **Qué se anima:** solo `opacity`, `transform` y `clip-path`; nunca el ancho ni el alto.
- **Movimiento reducido:** con `prefers-reduced-motion: reduce`, las duraciones de los tokens
  quedan en 0 y se anulan la transición entre documentos y los revelados.
- **Sin librerías de animación:** CSS basta.

## 9. Iconos

- **Formato:** SVG en línea de 24 × 24, trazo de 1,7 px, extremos redondeados y `currentColor`.
  Ya existen en la macro `icono()` de `_ui.html`.
- **Tamaños:** 16, 18 y 22 px.
- **Accesibilidad:** son decorativos (`aria-hidden="true"`), porque siempre los acompaña texto. Un
  botón que solo tiene icono lleva `aria-label`.
- **Nuevos para los niveles:** `nivel-rojo` (triángulo), `nivel-amarillo` (círculo con signo de
  exclamación), `nivel-verde` (círculo con visto bueno) y `nivel-sin_datos` (círculo con guion).
- **Nunca:** emojis, fuentes de iconos ni glifos de texto.

## 10. Accesibilidad (mínimos)

- Contraste AA verificado en todos los pares de §3.
- Foco visible en todo lo interactivo; nunca `outline: none` sin reemplazo.
- Objetivos de 44 × 44 px (36 px solo con puntero fino, en filas de tabla).
- Navegación completa con teclado, en el orden visual.
- `lang="es"`, títulos en orden (un solo h1 por pantalla), migas con `aria-label="Ruta"` y
  `aria-current`.
- Los niveles nunca se comunican solo con color (texto + icono con forma propia).
- Avisos anunciados (`role="alert"` o `role="status"`); errores junto al campo con
  `aria-describedby`.
- Zoom hasta el 200 % sin pérdida de contenido; sin desplazamiento horizontal de la página.

## 11. Tecnología

**Se mantiene Flask + Jinja + CSS propio. No se agrega Tailwind, Bootstrap ni GSAP.**

| Opción | Decisión | Motivo |
|---|---|---|
| Tailwind CSS | No | Necesita Node para compilar, o un CDN que falla sin internet (la demostración debe funcionar sin conexión) |
| Bootstrap | No | Trae su propia estética, que pelearía con la identidad institucional; habría que sobrescribirla |
| GSAP | No | El movimiento definido (nivel 2 de 10) se resuelve con CSS |
| **Tokens en CSS** | **Sí** | Variables nativas, sin compilación; `tokens.css` es la fuente única de valores |
| **Capas de cascada** | **Sí** | `@layer tokens, base, componentes, pantallas;` ordena la cascada sin `!important` |
| **Macros Jinja** | **Sí** | `icono()`, `migas()` y `aviso()` en `_ui.html`; `nivel()`, `barra()` y `resumen()` en `riesgo/_macros.html`. Botones, campos y tarjetas siguen como HTML con sus clases |
| **Guía viva** | **Sí** | `vista-previa.html` carga las hojas de la aplicación; se abre con doble clic, sin servidor |

`riskmap/static/css/`, cargado en este orden desde `base.html`:

```text
tokens.css        valores (capa tokens) y el orden de las capas
base.css          fuentes, reinicio, tipografía, enlaces y transición entre páginas (capa base)
componentes.css   cabecera, barra lateral, encabezado, resumen, tarjetas, campos, botones, avisos,
                  tablas, niveles, etiquetas y pie (capa componentes)
pantallas.css     inicio, administración, importación, ficha del estudiante e inicio de sesión
                  (capa pantallas)
```

## 12. Anti-patrones (no hacer)

- Tarjetas de indicadores o donas para resumir niveles.
- Más de una acción verde llena por zona.
- Usar verde para títulos de página, cabeceras de tabla o bordes decorativos.
- Mostrar un nivel solo con color, o un color de nivel como texto sobre blanco.
- Usar el verde de nivel bajo (menta) como color de marca, o al revés.
- Usar la franja de tres colores de la firma como adorno o como dato.
- Cinzel fuera del nombre de la universidad.
- Rótulos pequeños en mayúsculas sobre los títulos (sobretítulos): el título se basta solo; si la
  idea importa, va en el título o en una línea de contexto debajo.
- Fuentes, scripts o imágenes desde internet.
- Fotografías de la sede o imágenes institucionales inventadas.
- Nombres, correos o códigos reales de estudiantes en material público.
- Emojis o fuentes de iconos.
- Valores de color, tamaño o tiempo escritos a mano en un componente: siempre un token.
- Animar ancho o alto; animaciones que no se anulan con movimiento reducido.

## 13. Lista de verificación antes de entregar una pantalla

- [ ] Solo usa tokens semánticos (ningún `#hex` fuera de `tokens.css`, salvo los del portal en el
  inicio de sesión).
- [ ] Una sola acción principal verde por zona.
- [ ] Niveles con texto e icono; cifras tabulares alineadas a la derecha.
- [ ] Contraste AA (texto ≥ 4,5:1, bordes de control e iconos ≥ 3:1).
- [ ] Foco visible y orden de tabulación lógico.
- [ ] Controles de 44 px de alto como mínimo.
- [ ] Errores junto al campo y aviso de resumen con `role="alert"`.
- [ ] Probada a 375, 768, 1024 y 1440 px, sin desplazamiento horizontal de la página.
- [ ] Movimiento reducido: nada se mueve.
- [ ] Funciona sin internet.

## Fuentes de las decisiones

- Verde oficial `#09843B` (RGB 9, 132, 59; CMYK 86, 22, 97, 7): manual de imagen e identidad
  corporativa de Unisimón ([unisimon.edu.co](https://unisimon.edu.co/english/showimagen/showpdf/centrodocumentos/20191115083820_0.pdf)).
  Es también el color dominante de `riskmap/static/images/logo-universidad.png`.
- Verde profundo de referencia `#025525`: el fondo del banner del usuario
  (`riskmap/static/images/cabecera-acceso.webp`).
- Estilo, tipografía, gráfico y reglas de UX: `ui-ux-pro-max`.
  - Estilo: «Minimalism & Swiss Style».
  - Tipografía: par «Corporate Trust».
  - Gráfico: barra apilada para proporciones, con etiquetas directas y tabla de respaldo.
  - Reglas de UX: «Color Only», «Table Handling» y objetivos de 44 px.
- La propuesta de colores de la skill (azul marino y ámbar) **no se usó**: se reemplazó por la
  paleta institucional, como pediste. Sus patrones de página («Portfolio Grid», «Enterprise
  Gateway») tampoco, porque son para sitios de presentación, no para una herramienta interna.
