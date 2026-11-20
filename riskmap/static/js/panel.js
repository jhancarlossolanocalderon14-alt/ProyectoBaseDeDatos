// Panel lateral del formulario del administrador: un <dialog> modal que entra desde la derecha.
// «Nuevo registro» lo abre sin recargar; al editar, la página llega con el panel abierto (?editar=ID).
// Cerrar (botón, Cancelar, Escape o clic en el fondo) vuelve al listado; si se estaba editando, recarga
// el listado sin el registro. Sin este script el panel llega abierto y los enlaces de cerrar navegan.
(function () {
  var panel = document.getElementById("panel-registro");
  if (!panel || typeof panel.showModal !== "function") return;
  var editando = panel.hasAttribute("data-editando");
  var volver = panel.getAttribute("data-volver");

  function abrir() {
    if (panel.open) panel.close();  // llegó abierto sin modo modal (?nuevo o ?editar)
    panel.showModal();
    var primero = panel.querySelector(".panel-cuerpo input:not([type=hidden]):not([disabled]), .panel-cuerpo select:not([disabled])");
    if (primero) primero.focus();
  }
  function cerrar() {
    if (editando) { window.location.href = volver; return; }
    panel.close();
    history.replaceState(null, "", volver);
  }

  if (panel.hasAttribute("data-abrir")) abrir();
  document.querySelectorAll("[data-abrir-panel]").forEach(function (enlace) {
    enlace.addEventListener("click", function (evento) {
      if (editando) return;  // el formulario tiene un registro cargado: se recarga en modo «nuevo»
      evento.preventDefault();
      abrir();
      history.replaceState(null, "", enlace.href);
    });
  });
  panel.querySelectorAll("[data-cerrar-panel]").forEach(function (enlace) {
    enlace.addEventListener("click", function (evento) { evento.preventDefault(); cerrar(); });
  });
  panel.addEventListener("cancel", function (evento) { evento.preventDefault(); cerrar(); });
  // El fondo oscuro es parte del <dialog>: un clic ahí (y no en el formulario) cierra.
  panel.addEventListener("click", function (evento) { if (evento.target === panel) cerrar(); });
})();
