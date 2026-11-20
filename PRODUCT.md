# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Docentes** de la Universidad Simón Bolívar, sede Cúcuta (Norte de Santander): hoy suben el Excel de calificaciones de sus grupos; la meta es que también importen los PDF de calificaciones e inasistencia de sus propios grupos. Consultan el nivel de riesgo de sus estudiantes.
- **Director de Programa** (Ingeniería de Datos e Inteligencia Artificial): revisa el mapa de riesgo por programa, semestre, asignatura y estudiante, y la cola de casos prioritarios.
- **Administrador**: mantiene el catálogo, las cuentas, las reglas del motor de alertas y, hoy, la importación de los PDF por grupo. También ve los niveles de riesgo.

Usan la aplicación en un computador de oficina o de aula, entre clases y en reuniones de seguimiento.

## Product Purpose

Integra los reportes de calificaciones e inasistencia que los docentes descargan del sistema académico y los convierte en un mapa de riesgo académico (verde, amarillo, rojo) para que docentes y Dirección de Programa decidan a quién revisar primero. Es el Proyecto Integrador de las asignaturas Bases de Datos y Estructura de Datos.

## Positioning

Una vista consolidada del programa (programa → semestre → asignatura → estudiante) construida con reglas de puntaje transparentes y explicables, no con predicción automática.

## Operating Context

- Entrada: reportes PDF institucionales de calificaciones y de inasistencia.
- Flujo: importar, validar, integrar por código de estudiante, guardar, calcular alertas, visualizar.
- Demostración pública en feria académica, de 5 a 8 minutos, con datos ficticios o anonimizados.

## Capabilities and Constraints

- Flask + MySQL (XAMPP), plantillas Jinja y CSS propio; debe funcionar sin conexión a internet durante la demostración.
- Hecho: inicio de sesión por rol (docente, director de programa, administrador; protegido con CSRF) y administración de tablas.
- Hecho: importación web de los PDF de calificaciones e inasistencia (el administrador elige el grupo; la app reconoce cada PDF, muestra vista previa con avisos y guarda en una sola transacción); carga de calificaciones del docente desde Excel; tablas `regla_alerta` y `nivel_riesgo` con los valores del enunciado, editables por el administrador.
- Pendiente: el cálculo del motor de alertas, las vistas de riesgo de los tres roles (docente, Director, administrador) y la importación de PDF por el docente.
- El puntaje no se guarda: se deriva de las notas (nota acumulada P1 30 %, P2 30 %, examen 40 %), el % de inasistencia del reporte y las reglas vigentes.
- Los tres roles verán los niveles de riesgo; el alcance de cada uno (sus grupos, su programa o todo) está por definir.
- La aplicación no decide sobre estudiantes. Los niveles son indicadores internos; no son diagnósticos, sanciones ni predicciones de deserción.
- Nunca se muestran nombres, correos ni códigos reales en material público.

## Brand Commitments

- Nombre del proyecto: **MAPAS DE RIESGO USB** (decisión del usuario, 2026-11-19; reemplaza a ALERTAS DE RIESGO USB). Antes: **ALERTAS DE RIESGO USB**, en mayúsculas, junto a la firma de la universidad en la cabecera del inicio de sesión, a la manera de "AULA EXTENDIDA" (decisión del usuario, 2026-11-16; reemplaza a UniAlert). Desde el mismo día, la cabecera fija de todas las pantallas lleva también la firma doble (universidad | nombre del proyecto con la franja de niveles), tomada de un banner institucional que dio el usuario. Los nombres técnicos se quedan: paquete `riskmap`, base de datos `uni_alert`, repositorio riskMapUSB.
- Logo: `riskmap/static/images/logo-universidad.png` (U con la firma "Simón Bolívar", verde).
- Verde institucional tomado del logo.
- Debe sentirse de la misma familia que las otras plataformas de la universidad (Aula Extendida, Portal Universitario) y nombrar la sede Cúcuta.

## Evidence on Hand

- Enunciado: `docs/enunciado-proyecto-integrador.pdf`.
- Catálogo ficticio: `database/datos_demo.sql`.
- No hay fotografías propias de la sede ni permiso para reutilizar las de la universidad; no se deben inventar ni copiar.

## Product Principles

1. Explicable antes que inteligente: todo puntaje se puede justificar.
2. Prioriza la revisión humana; la aplicación ordena, las personas deciden.
3. Privacidad por defecto.
4. Claro y demostrable antes que complejo.
