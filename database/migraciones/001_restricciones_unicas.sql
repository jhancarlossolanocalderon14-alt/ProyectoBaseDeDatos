-- Evita registros duplicados de un mismo estudiante en un mismo grupo.
-- Para bases creadas antes de este cambio (uni_alert.sql ya lo incluye).
USE `uni_alert`;

-- 1) Revisa duplicados. Si alguna consulta devuelve filas, elimínalos antes del paso 2
--    o el ALTER TABLE fallará.
SELECT id_grupo, id_estudiante, COUNT(*) AS veces
FROM grupo_estudiante GROUP BY id_grupo, id_estudiante HAVING COUNT(*) > 1;

SELECT id_estudiante, id_grupo, COUNT(*) AS veces
FROM calificacion GROUP BY id_estudiante, id_grupo HAVING COUNT(*) > 1;

SELECT id_estudiante, id_grupo, COUNT(*) AS veces
FROM inasistencia GROUP BY id_estudiante, id_grupo HAVING COUNT(*) > 1;

-- 2) Agrega las restricciones.
ALTER TABLE `grupo_estudiante`
  ADD UNIQUE KEY `uq_grupo_estudiante` (`id_grupo`, `id_estudiante`);

ALTER TABLE `calificacion`
  ADD UNIQUE KEY `uq_calificacion_estudiante_grupo` (`id_estudiante`, `id_grupo`);

ALTER TABLE `inasistencia`
  ADD UNIQUE KEY `uq_inasistencia_estudiante_grupo` (`id_estudiante`, `id_grupo`);
