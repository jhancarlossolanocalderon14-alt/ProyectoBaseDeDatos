// Barra lateral.
// - La pestaña activa sigue al mouse (o al foco del teclado) con un leve rebote y, al salir, vuelve a la
//   sección actual.
// - Colapsada, cada icono muestra su nombre en un globo al pasar el mouse o al enfocarlo con el teclado.
// - El botón de abajo la expande con los nombres y lo recuerda (localStorage). En pantallas angostas la barra
//   expandida queda encima de la página: tocar fuera o pulsar Escape la contrae, y no se recuerda.
// Sin este script la pestaña queda fija en la sección actual y los nombres siguen ahí para los lectores de pantalla.
(function () {
  var barra = document.getElementById("lateral");
  var pista = barra && barra.querySelector(".lateral-pista");
  if (!pista) return;
  var raiz = document.documentElement;
  var panel = barra.querySelector(".lateral-panel");
  var boton = barra.querySelector(".lateral-expandir");
  var angosta = window.matchMedia("(max-width: 767.98px)");
  var enlaces = Array.prototype.slice.call(pista.querySelectorAll(".lateral-lista a"));
  var actual = enlaces.findIndex(function (a) { return a.getAttribute("aria-current") === "page"; });

  function expandida() { return raiz.classList.contains("lateral-expandida"); }

  // ---------- Pestaña activa ----------
  function indicar(indice) {
    pista.style.setProperty("--actual", indice);
    pista.toggleAttribute("data-sin-actual", indice < 0);
    enlaces.forEach(function (a, i) { a.classList.toggle("indicado", i === indice); });
  }
  pista.setAttribute("data-js", "");
  pista.addEventListener("mouseleave", function () { indicar(actual); });
  pista.addEventListener("focusout", function (evento) {
    if (!pista.contains(evento.relatedTarget)) indicar(actual);
  });
  indicar(actual);

  // ---------- Globo con el nombre (solo con la barra colapsada) ----------
  // Va fuera del panel (que recorta su contenido) y oculto para lectores: el nombre ya está en el enlace.
  var globo = document.createElement("div");
  globo.className = "lateral-globo";
  globo.setAttribute("aria-hidden", "true");
  document.body.appendChild(globo);
  function mostrarGlobo(elemento, texto) {
    if (expandida()) return;
    var caja = elemento.getBoundingClientRect();
    globo.textContent = texto;
    globo.style.top = caja.top + caja.height / 2 + "px";
    globo.style.left = panel.getBoundingClientRect().right + 10 + "px";
    globo.classList.add("visible");
  }
  function ocultarGlobo() { globo.classList.remove("visible"); }

  enlaces.forEach(function (a, i) {
    var nombre = a.querySelector(".lateral-texto").textContent;
    a.addEventListener("mouseenter", function () { indicar(i); mostrarGlobo(a, nombre); });
    a.addEventListener("focus", function () {
      indicar(i);
      if (a.matches(":focus-visible")) mostrarGlobo(a, nombre);
    });
    a.addEventListener("mouseleave", ocultarGlobo);
    a.addEventListener("blur", ocultarGlobo);
  });

  // ---------- Expandir y contraer ----------
  if (!boton) return;
  function expandir(abierta, recordar) {
    raiz.classList.toggle("lateral-expandida", abierta);
    boton.setAttribute("aria-expanded", abierta ? "true" : "false");
    boton.setAttribute("aria-label", abierta ? "Contraer menú" : "Expandir menú");
    ocultarGlobo();
    if (recordar && !angosta.matches) {
      try { localStorage.setItem("lateral-expandida", abierta ? "1" : "0"); } catch (e) { /* sin almacenamiento */ }
    }
  }
  boton.hidden = false;
  // En celular empieza siempre contraída: expandida taparía la página.
  expandir(expandida() && !angosta.matches, false);
  boton.addEventListener("click", function () { expandir(!expandida(), true); });
  boton.addEventListener("mouseenter", function () { mostrarGlobo(boton, boton.getAttribute("aria-label")); });
  boton.addEventListener("focus", function () {
    if (boton.matches(":focus-visible")) mostrarGlobo(boton, boton.getAttribute("aria-label"));
  });
  boton.addEventListener("mouseleave", ocultarGlobo);
  boton.addEventListener("blur", ocultarGlobo);
  document.addEventListener("click", function (evento) {
    if (angosta.matches && expandida() && !barra.contains(evento.target)) expandir(false, false);
  });
  document.addEventListener("keydown", function (evento) {
    if (evento.key === "Escape" && angosta.matches && expandida()) { expandir(false, false); boton.focus(); }
  });
})();
