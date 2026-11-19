// En pantallas angostas el menú se desplaza de lado: al cargar, deja a la vista el acceso de la página actual.
(function () {
  var lista = document.querySelector(".menu ul");
  var actual = lista && lista.querySelector('[aria-current="page"]');
  if (!actual || lista.scrollWidth <= lista.clientWidth) return;
  var caja = lista.getBoundingClientRect();
  var enlace = actual.getBoundingClientRect();
  lista.scrollLeft += enlace.left - caja.left - (caja.width - enlace.width) / 2;
})();
