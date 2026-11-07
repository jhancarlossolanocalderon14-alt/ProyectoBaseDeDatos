-- Cambia los borrados en cascada por RESTRICT: no se puede borrar un registro
-- mientras tenga datos ligados (protege el historial de notas e inasistencias).
-- grupo_estudiante sigue en cascada y usuario.id_programa sigue en SET NULL.
-- Para bases creadas antes de este cambio (uni_alert.sql ya lo incluye).
-- No borra ni modifica datos; solo redefine las claves foráneas.
USE `uni_alert`;

-- Nota: MySQL confirma cada ALTER TABLE al instante (no hay vuelta atrás con ROLLBACK).
-- Si una sentencia falla, corrige y vuelve a ejecutar desde esa línea.

ALTER TABLE `asignatura` DROP FOREIGN KEY `asignatura_ibfk_1`;
ALTER TABLE `asignatura` ADD CONSTRAINT `asignatura_ibfk_1` FOREIGN KEY (`id_programa`) REFERENCES `programa` (`id_programa`) ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE `estudiante` DROP FOREIGN KEY `estudiante_ibfk_1`;
ALTER TABLE `estudiante` ADD CONSTRAINT `estudiante_ibfk_1` FOREIGN KEY (`id_programa`) REFERENCES `programa` (`id_programa`) ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE `grupo` DROP FOREIGN KEY `grupo_ibfk_1`;
ALTER TABLE `grupo` ADD CONSTRAINT `grupo_ibfk_1` FOREIGN KEY (`id_asignatura`) REFERENCES `asignatura` (`id_asignatura`) ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE `grupo` DROP FOREIGN KEY `grupo_ibfk_2`;
ALTER TABLE `grupo` ADD CONSTRAINT `grupo_ibfk_2` FOREIGN KEY (`id_periodo`) REFERENCES `periodo` (`id_periodo`) ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE `grupo` DROP FOREIGN KEY `grupo_ibfk_3`;
ALTER TABLE `grupo` ADD CONSTRAINT `grupo_ibfk_3` FOREIGN KEY (`id_docente`) REFERENCES `docente` (`id_docente`) ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE `calificacion` DROP FOREIGN KEY `calificacion_ibfk_1`;
ALTER TABLE `calificacion` ADD CONSTRAINT `calificacion_ibfk_1` FOREIGN KEY (`id_estudiante`) REFERENCES `estudiante` (`id_estudiante`) ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE `calificacion` DROP FOREIGN KEY `calificacion_ibfk_2`;
ALTER TABLE `calificacion` ADD CONSTRAINT `calificacion_ibfk_2` FOREIGN KEY (`id_grupo`) REFERENCES `grupo` (`id_grupo`) ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE `inasistencia` DROP FOREIGN KEY `inasistencia_ibfk_1`;
ALTER TABLE `inasistencia` ADD CONSTRAINT `inasistencia_ibfk_1` FOREIGN KEY (`id_estudiante`) REFERENCES `estudiante` (`id_estudiante`) ON DELETE RESTRICT ON UPDATE CASCADE;

ALTER TABLE `inasistencia` DROP FOREIGN KEY `inasistencia_ibfk_2`;
ALTER TABLE `inasistencia` ADD CONSTRAINT `inasistencia_ibfk_2` FOREIGN KEY (`id_grupo`) REFERENCES `grupo` (`id_grupo`) ON DELETE RESTRICT ON UPDATE CASCADE;

-- Comprobación: todas deberían decir RESTRICT, salvo grupo_estudiante (CASCADE) y usuario (SET NULL).
SELECT TABLE_NAME, CONSTRAINT_NAME, DELETE_RULE
FROM information_schema.REFERENTIAL_CONSTRAINTS
WHERE CONSTRAINT_SCHEMA = 'uni_alert' ORDER BY TABLE_NAME;
