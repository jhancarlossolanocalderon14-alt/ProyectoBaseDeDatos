# Pantalla de acceso (inicio de sesión) · reglas propias

> Estas reglas **mandan** sobre `MASTER.md` en la pantalla de inicio de sesión.

La entrada imita a propósito el portal estudiantil de la sede (decisión del usuario) y no usa la
carcasa de la aplicación: ni cabecera fija, ni barra lateral, ni encabezado de página.

- **Tarjeta única** de 480 px, centrada sobre la trama isométrica, con bordes suavizados de 16 px
  (pedido del usuario, 2026-11-20), `--sombra-3` y filete de 1 px. Tiene dos bandas:
  - **Cabecera:** el banner institucional del usuario (2026-11-20) como imagen,
    `static/images/cabecera-acceso.webp` (1024×363), entero y a todo el ancho de la tarjeta:
    escudo, «UNIVERSIDAD / SIMÓN BOLÍVAR», «SEDE CÚCUTA / NORTE DE SANTANDER», filete y «MAPAS DE /
    RIESGO USB» con la franja, sobre verde geométrico. Sus textos van en el texto alternativo. En
    celular se escala sin recortes.
  - **Cuerpo:** blanco, con el título «Iniciar sesión» en oliva (`#4F6B33`) y peso regular, los
    avisos, el formulario y una ayuda gris centrada.
- **Sin pie:** el pie negro de contacto y portales se quitó (decisión del usuario, 2026-11-19).
- **Fondo (referencia del usuario, 2026-11-20):** trama isométrica fija de cajas en proyección 2:1,
  con contornos oliva, verde y menta, caras rayadas y caras con tinte verde claro en degradado, sobre
  gris `#EFF2F0` y un velo claro al centro. Es `static/images/fondo-acceso.svg`, generada con
  `scripts/generar_trama_acceso.py` (lienzo de 1600×1000, recorte *cover*).
- **Destellos:** encima de la trama, un SVG en línea con el mismo lienzo y recorte (`slice`) lleva
  9 trazos que siguen aristas de la trama. Una luz verde neón (trazo `#D9FFE5`, halo `#22E36A` y
  resplandor `#4BEF8C`) de unos 165 px recorre cada trazo a ~300 px/s durante el 40 % de su ciclo
  (4,3 a 8 s) y se apaga el resto. Cada trazo tiene su retraso, así hay de uno a tres a la vez.
  Con movimiento reducido la luz no recorre: la arista entera se enciende y se apaga despacio.
  Para mover o cambiar destellos se edita `DESTELLOS` en el script y se pegan los `<path>` que imprime
  en `auth/login.html`.
- **Colores exclusivos de esta pantalla:**
  - verde de la cabecera mientras carga el banner `#0B3A22`;
  - sede `#D6EADC`;
  - oliva `#4F6B33`;
  - borde de campo `#7D9184` (hover `#536A5C`);
  - foco de campo `#80BDFF` con halo `0 0 0 .2rem rgb(0 123 255 / .25)`;
  - autocompletado `#E8F0FE`;
  - trama: fondo `#EFF2F0`, oliva `#68773F`, verde `#174F2B`, menta `#96C7A4`, tinte `#B4DBBF`;
  - destellos: `#D9FFE5`, `#22E36A`, `#4BEF8C`.

  No pasan a la aplicación.
- **Campos:** radio de 6 px (como el botón Ingresar), icono a la derecha (sobre, candado) y botón de mostrar contraseña de
  38 px.
- **Botón Ingresar:** a todo el ancho y en `--color-marca`. Al enviar dice «Ingresando…».
- **Entrada:** la tarjeta sube 16 px en 0,7 s; con movimiento reducido no se mueve.
- **Desde los tokens:** el verde de marca, la tipografía y los avisos.
