// Zona de arrastre de la importación de reportes PDF.
// Sin JavaScript, el <input type="file"> cubre la zona y también acepta archivos soltados.
(function () {
  "use strict";
  const MAXIMO = 2;
  const zona = document.getElementById("zona-arrastre");
  const entrada = document.getElementById("reportes");
  const lista = document.getElementById("lista-reportes");
  const formulario = document.getElementById("form-importar");
  const boton = document.getElementById("boton-importar");
  const grupo = document.getElementById("id_grupo");
  const programa = document.getElementById("id_programa");
  if (!zona || !entrada || !lista) return;

  let archivos = [];

  function esPdf(archivo) {
    return /\.pdf$/i.test(archivo.name);
  }

  function sincronizar() {
    // Pasa la lista acumulada al <input> para que se envíe con el formulario.
    try {
      const transferencia = new DataTransfer();
      archivos.forEach(function (a) { transferencia.items.add(a); });
      entrada.files = transferencia.files;
    } catch (e) { /* navegador antiguo: se queda con la última selección */ }
    lista.innerHTML = "";
    archivos.forEach(function (archivo, indice) {
      const item = document.createElement("li");
      const nombre = document.createElement("span");
      nombre.textContent = archivo.name + " (" + Math.max(1, Math.round(archivo.size / 1024)) + " KB)";
      const quitar = document.createElement("button");
      quitar.type = "button";
      quitar.className = "quitar";
      quitar.textContent = "Quitar";
      quitar.setAttribute("aria-label", "Quitar " + archivo.name);
      quitar.addEventListener("click", function () {
        archivos.splice(indice, 1);
        sincronizar();
      });
      item.appendChild(nombre);
      item.appendChild(quitar);
      lista.appendChild(item);
    });
    zona.classList.toggle("con-archivos", archivos.length > 0);
  }

  function agregar(nuevos) {
    const rechazados = [];
    Array.prototype.forEach.call(nuevos, function (archivo) {
      if (!esPdf(archivo)) { rechazados.push(archivo.name); return; }
      // Reemplaza un archivo con el mismo nombre en vez de duplicarlo.
      archivos = archivos.filter(function (a) { return a.name !== archivo.name; });
      archivos.push(archivo);
    });
    if (archivos.length > MAXIMO) archivos = archivos.slice(-MAXIMO);
    sincronizar();
    if (rechazados.length) {
      const aviso = document.createElement("li");
      aviso.className = "rechazado";
      aviso.textContent = "Solo se aceptan PDF. Se ignoró: " + rechazados.join(", ");
      lista.appendChild(aviso);
    }
  }

  ["dragenter", "dragover"].forEach(function (evento) {
    zona.addEventListener(evento, function (e) {
      e.preventDefault();
      zona.classList.add("arrastrando");
    });
  });
  ["dragleave", "dragend"].forEach(function (evento) {
    zona.addEventListener(evento, function (e) {
      if (!zona.contains(e.relatedTarget)) zona.classList.remove("arrastrando");
    });
  });
  zona.addEventListener("drop", function (e) {
    e.preventDefault();
    zona.classList.remove("arrastrando");
    agregar(e.dataTransfer.files);
  });
  entrada.addEventListener("change", function () {
    // Al elegir con el diálogo se suman a los ya soltados.
    const elegidos = Array.prototype.slice.call(entrada.files);
    agregar(elegidos);
  });

  // Al cambiar de grupo, propone el programa de su asignatura.
  if (grupo && programa) {
    grupo.addEventListener("change", function () {
      const opcion = grupo.options[grupo.selectedIndex];
      if (opcion && opcion.dataset.programa) programa.value = opcion.dataset.programa;
    });
  }

  if (formulario && boton) {
    formulario.addEventListener("submit", function () {
      boton.disabled = true;
      boton.textContent = "Leyendo los PDF…";
    });
  }
})();
