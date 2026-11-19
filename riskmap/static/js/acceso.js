// Inicio de sesión: ver u ocultar la contraseña, aviso de Bloq Mayús y envío único.
// Sin JavaScript el formulario funciona igual: queda el candado y no aparece el botón del ojo.
(function () {
  "use strict";
  var formulario = document.getElementById("form-acceso");
  var clave = document.getElementById("clave");
  var ver = document.getElementById("ver-clave");
  var candado = document.getElementById("icono-candado");
  var aviso = document.getElementById("aviso-mayus");
  var ingresar = document.getElementById("boton-ingresar");
  // Solo cambia el texto: el icono del botón se queda.
  var textoIngresar = document.getElementById("texto-ingresar") || ingresar;
  if (!formulario || !clave) return;

  var TEXTO_BOTON = textoIngresar ? textoIngresar.textContent : "";
  var enviando = false;

  function ocultarClave() {
    clave.type = "password";
    if (ver) ver.setAttribute("aria-pressed", "false");
  }

  if (ver) {
    if (candado) candado.setAttribute("hidden", "");  // Es SVG: no tiene la propiedad .hidden.
    ver.hidden = false;
    ver.addEventListener("click", function () {
      var mostrar = clave.type === "password";
      clave.type = mostrar ? "text" : "password";
      ver.setAttribute("aria-pressed", String(mostrar));
    });
  }

  if (aviso) {
    var revisarMayus = function (evento) {
      if (!evento.getModifierState) return;
      var texto = evento.getModifierState("CapsLock") ? "Bloq Mayús está activado." : "";
      if (aviso.textContent !== texto) aviso.textContent = texto;
    };
    clave.addEventListener("keydown", revisarMayus);
    clave.addEventListener("keyup", revisarMayus);
    clave.addEventListener("blur", function () { aviso.textContent = ""; });
  }

  // El evento submit solo llega si el navegador ya validó los campos obligatorios.
  formulario.addEventListener("submit", function (evento) {
    if (enviando) {
      evento.preventDefault();
      return;
    }
    enviando = true;
    ocultarClave();  // Que la clave no quede a la vista mientras carga la siguiente página.
    if (ingresar) {
      ingresar.setAttribute("aria-busy", "true");
      textoIngresar.textContent = "Ingresando…";
    }
  });

  // Al volver con «Atrás», el navegador puede restaurar la página tal como quedó.
  window.addEventListener("pageshow", function (evento) {
    if (!evento.persisted) return;
    enviando = false;
    if (ingresar) {
      ingresar.removeAttribute("aria-busy");
      textoIngresar.textContent = TEXTO_BOTON;
    }
  });
})();
