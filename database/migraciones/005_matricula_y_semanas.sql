-- ============================================================================
-- Migración 005: matrícula, calificación por corte e inasistencia por semana.
--
-- Para bases creadas con una versión anterior de uni_alert.sql (las que tienen la
-- tabla grupo_estudiante). Una base nueva creada con uni_alert.sql ya está así.
--
-- Cambios:
--   1. grupo_estudiante pasa a llamarse matricula y guarda el % de inasistencia.
--   2. calificacion pasa de columnas (corte_1, corte_2, corte_3) a una fila por
--      corte ligada a la matrícula. Las notas existentes se conservan.
--   3. inasistencia pasa a una fila por semana ligada a la matrícula. Los datos
--      viejos (faltas por corte) NO se pueden convertir a semanas: se descartan y
--      hay que volver a importar los reportes de inasistencia.
--   4. cod_grupo deja de ser único en toda la base: ahora es único por periodo.
--   5. Restricción de rango del semestre, correo del estudiante opcional (el reporte
--      de inasistencia no lo trae) y vistas para el dashboard.
--
-- Cómo aplicarla: phpMyAdmin → base uni_alert → Importar → este archivo.
-- Importante: MySQL confirma cada ALTER/CREATE/DROP al instante. Si una sentencia
-- falla, corrige la causa y continúa desde esa sentencia; no repitas las anteriores.
-- Recomendado: exporta una copia de la base antes (phpMyAdmin → Exportar).
-- ============================================================================

SET NAMES utf8mb4;
USE `uni_alert`;

-- 1. Matrícula -----------------------------------------------------------------
RENAME TABLE `grupo_estudiante` TO `matricula`;

ALTER TABLE `matricula`
  CHANGE COLUMN `id_grupo_estudiante` `id_matricula` int(11) NOT NULL AUTO_INCREMENT,
  ADD COLUMN `porcentaje_inasistencia` decimal(5,2) DEFAULT NULL
    COMMENT '% del último reporte de inasistencia (0 a 100)',
  ADD CONSTRAINT `chk_matricula_porcentaje` CHECK (`porcentaje_inasistencia` BETWEEN 0 AND 100);

-- Notas o faltas de estudiantes que no estaban vinculados al grupo: se les crea la
-- matrícula para no perder esos datos.
INSERT IGNORE INTO `matricula` (`id_grupo`, `id_estudiante`)
SELECT DISTINCT `id_grupo`, `id_estudiante` FROM `calificacion`
UNION
SELECT DISTINCT `id_grupo`, `id_estudiante` FROM `inasistencia`;

-- 2. Calificación: una fila por corte -------------------------------------------
CREATE TABLE `calificacion_nueva` (
  `id_calificacion` int(11) NOT NULL AUTO_INCREMENT,
  `id_matricula` int(11) NOT NULL,
  `corte` tinyint(1) NOT NULL COMMENT '1 = P1, 2 = P2, 3 = Exa',
  `nota` decimal(3,2) NOT NULL,
  PRIMARY KEY (`id_calificacion`),
  UNIQUE KEY `uq_calificacion_corte` (`id_matricula`, `corte`),
  CONSTRAINT `chk_calificacion_corte` CHECK (`corte` BETWEEN 1 AND 3),
  CONSTRAINT `chk_calificacion_nota` CHECK (`nota` BETWEEN 0 AND 5),
  CONSTRAINT `fk_calificacion_matricula` FOREIGN KEY (`id_matricula`) REFERENCES `matricula` (`id_matricula`)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `calificacion_nueva` (`id_matricula`, `corte`, `nota`)
SELECT m.id_matricula, 1, c.corte_1 FROM `calificacion` c
  JOIN `matricula` m ON m.id_grupo = c.id_grupo AND m.id_estudiante = c.id_estudiante
  WHERE c.corte_1 IS NOT NULL
UNION ALL
SELECT m.id_matricula, 2, c.corte_2 FROM `calificacion` c
  JOIN `matricula` m ON m.id_grupo = c.id_grupo AND m.id_estudiante = c.id_estudiante
  WHERE c.corte_2 IS NOT NULL
UNION ALL
SELECT m.id_matricula, 3, c.corte_3 FROM `calificacion` c
  JOIN `matricula` m ON m.id_grupo = c.id_grupo AND m.id_estudiante = c.id_estudiante
  WHERE c.corte_3 IS NOT NULL;

DROP TABLE `calificacion`;
RENAME TABLE `calificacion_nueva` TO `calificacion`;

-- 3. Inasistencia: una fila por semana (los datos por corte se descartan) --------
SELECT COUNT(*) AS `registros_de_inasistencia_descartados` FROM `inasistencia`;
DROP TABLE `inasistencia`;

CREATE TABLE `inasistencia` (
  `id_inasistencia` int(11) NOT NULL AUTO_INCREMENT,
  `id_matricula` int(11) NOT NULL,
  `semana` tinyint(2) NOT NULL COMMENT 'Semana del reporte, desde el inicio del semestre',
  `cantidad` smallint(4) NOT NULL COMMENT 'Faltas registradas en esa semana',
  PRIMARY KEY (`id_inasistencia`),
  UNIQUE KEY `uq_inasistencia_semana` (`id_matricula`, `semana`),
  CONSTRAINT `chk_inasistencia_semana` CHECK (`semana` >= 1),
  CONSTRAINT `chk_inasistencia_cantidad` CHECK (`cantidad` >= 0),
  CONSTRAINT `fk_inasistencia_matricula` FOREIGN KEY (`id_matricula`) REFERENCES `matricula` (`id_matricula`)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 4. Código de grupo único por periodo -----------------------------------------
ALTER TABLE `grupo`
  DROP INDEX `cod_grupo`,
  ADD UNIQUE KEY `uq_grupo_periodo` (`cod_grupo`, `id_periodo`);

-- 5. Semestre en rango, correo opcional y vistas -------------------------------
ALTER TABLE `asignatura`
  ADD CONSTRAINT `chk_asignatura_semestre` CHECK (`semestre` BETWEEN 1 AND 12);

-- El reporte de inasistencia no trae correos: el estudiante se crea sin correo y se
-- completa cuando se importa el reporte de notas.
ALTER TABLE `estudiante`
  MODIFY `correo` varchar(100) DEFAULT NULL COMMENT 'El reporte de inasistencia no lo trae; se completa con el de notas';

CREATE OR REPLACE VIEW `v_notas_matricula` AS
SELECT m.id_matricula,
       MAX(CASE WHEN c.corte = 1 THEN c.nota END) AS corte_1,
       MAX(CASE WHEN c.corte = 2 THEN c.nota END) AS corte_2,
       MAX(CASE WHEN c.corte = 3 THEN c.nota END) AS corte_3,
       COUNT(c.id_calificacion) AS cortes_calificados,
       ROUND(AVG(c.nota), 2) AS promedio_disponible
FROM matricula m
LEFT JOIN calificacion c ON c.id_matricula = m.id_matricula
GROUP BY m.id_matricula;

CREATE OR REPLACE VIEW `v_inasistencia_matricula` AS
SELECT m.id_matricula,
       COALESCE(SUM(i.cantidad), 0) AS total_faltas,
       COUNT(i.id_inasistencia) AS semanas_registradas,
       m.porcentaje_inasistencia
FROM matricula m
LEFT JOIN inasistencia i ON i.id_matricula = m.id_matricula
GROUP BY m.id_matricula, m.porcentaje_inasistencia;

CREATE OR REPLACE VIEW `v_resumen_matricula` AS
SELECT m.id_matricula,
       pr.id_programa, pr.nombre AS programa,
       pe.id_periodo, pe.nombre AS periodo,
       a.semestre, a.id_asignatura, a.cod_asignatura, a.nombre AS asignatura,
       g.id_grupo, g.cod_grupo,
       e.id_estudiante, e.cod_estudiante, e.nombre AS estudiante,
       n.corte_1, n.corte_2, n.corte_3, n.cortes_calificados, n.promedio_disponible,
       ia.total_faltas, ia.semanas_registradas, ia.porcentaje_inasistencia
FROM matricula m
JOIN estudiante e ON e.id_estudiante = m.id_estudiante
JOIN grupo g ON g.id_grupo = m.id_grupo
JOIN asignatura a ON a.id_asignatura = g.id_asignatura
JOIN programa pr ON pr.id_programa = a.id_programa
JOIN periodo pe ON pe.id_periodo = g.id_periodo
JOIN v_notas_matricula n ON n.id_matricula = m.id_matricula
JOIN v_inasistencia_matricula ia ON ia.id_matricula = m.id_matricula;

-- Comprobación
SELECT (SELECT COUNT(*) FROM matricula) AS matriculas,
       (SELECT COUNT(*) FROM calificacion) AS notas,
       (SELECT COUNT(*) FROM inasistencia) AS semanas_de_inasistencia;
