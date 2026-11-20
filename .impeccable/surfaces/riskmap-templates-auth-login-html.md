---
version: 1
slug: "riskmap-templates-auth-login-html"
primary_target: "riskmap/templates/auth/login.html"
related_targets: ["riskmap/templates/base.html","riskmap/static/css/main.css","riskmap/static/js/acceso.js"]
---

# Login

Scope: `/login`. Mode: Operate. Audience: docentes, Director de Programa y administrador de la sede Cúcuta. Task: entrar con correo y contraseña.

## Direction contract

THESIS: El login es otra puerta del portal de la Universidad Simón Bolívar (referencia: captura de cucuta.unisimon.edu.co/estudiante que dio el usuario); rechaza la tarjeta genérica de SaaS y la pantalla partida con foto. Firma doble como Aula Extendida: universidad | "ALERTAS DE / RIESGO USB" con una franja verde-amarillo-rojo (los niveles de riesgo).
OWN-WORLD: Fondo blanco puro; tarjeta única con esquinas de 4px, en blanco puro con filete gris fino y sombra marcada, en tres bandas: cabecera verde oscuro con el logo blanco junto al nombre de la universidad en capitales romanas espaciadas (Cinzel, servida desde el proyecto), cuerpo blanco con el formulario, pie negro de contacto. Título en verde oliva de peso regular, etiquetas en negrita, campos con icono a la derecha, radios pequeños, botón verde con icono de entrada.
STORY: El docente reconoce el portal de su universidad, escribe correo y contraseña y entra; si no tiene cuenta, la ayuda le dice a quién acudir ("¿Necesitas acceso? Contacta al administrador de tu facultad."). Momento propio: el ojo muestra u oculta la clave, aviso de Bloq Mayús, el botón pasa a "Ingresando…".
FIRST VIEWPORT: Tarjeta de 480 px centrada, el ancho de la tarjeta del portal estudiantil (pedido del usuario). Cabecera: sobre 520 px, el banner del usuario (cabecera-acceso.webp, ~167 px de alto) con la firma ya compuesta; en celular, la firma en HTML apilada. Contenido de la firma: logo blanco, "UNIVERSIDAD / SIMÓN BOLÍVAR" con la línea "SEDE CÚCUTA / NORTE DE SANTANDER" en dos líneas, filete vertical y "ALERTAS DE" (fina) / "RIESGO USB" (negrita) sobre la franja de riesgo; por debajo de 520 px la firma se apila con un filete horizontal. Cuerpo: "Iniciar sesión" centrado, dos campos y el botón "Ingresar" a todo el ancho. Pie negro en dos columnas: Información de Contacto (pregrado y posgrado: teléfono y correo) y Portales (Unisimón, Aula Extendida, Portal Estudiantil); debajo, "Todos los derechos reservados © Universidad Simón Bolívar - 2026".
FORM: Tarjeta de portal institucional en tres bandas; no salió de la tirada: el usuario descartó la mano (asignada «Carné institucional») y dirigió hacia el portal de su universidad con una captura. seed:11c07d75930aad25
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

Fuera por decisión del usuario: Microsoft, QR, Conocer usuario, Restablecer contraseña, Crédito Institucional. Egresados se cambió por Portal Estudiantil (https://cucuta.unisimon.edu.co/estudiante/) a pedido del usuario.

Actualización 2026-11-19 (decisión del usuario): el nombre pasa a MAPAS DE RIESGO USB; la cabecera de la tarjeta deja de ser la imagen del banner y se arma en HTML con los mismos textos y composición, sobre el verde del banner recreado en CSS; el pie negro de contacto y portales se quitó. Reglas vigentes: docs/sistema-de-diseno/pantallas/acceso.md.

Actualización 2026-11-20 (decisión del usuario): la cabecera de la tarjeta vuelve a ser imagen, el banner nuevo del usuario (cabecera-acceso.webp, 1024×363, con MAPAS DE RIESGO USB), entero; la tarjeta tiene bordes de 16 px y los campos y el botón de 6 px. El fondo (trama y destellos) no cambia.
