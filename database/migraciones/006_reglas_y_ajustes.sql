-- ============================================================================
-- Migración 006: reglas del motor de alertas, rol docente y ajustes de integridad.
--
-- Para bases que ya tienen aplicada la 005 (tabla matricula). Una base nueva creada
-- con uni_alert.sql ya está así.
--
-- Cambios:
--   1. usuario.rol: el valor 'profesor' pasa a llamarse 'docente' (como la tabla docente).
--   2. usuario: la llave foránea se llama fk_usuario_programa y un director de programa
--      debe tener programa.
--   3. programa.cantidad_semestre pasa a cantidad_semestres; los semestres son TINYINT.
--   4. Tablas regla_alerta y nivel_riesgo: umbrales y puntos del motor de alertas,
--      editables desde el módulo de administración.
--   5. Vistas: nota acumulada 30/30/40 e indicadores por asignatura.
--
-- Cómo aplicarla: phpMyAdmin → base uni_alert → Importar → este archivo.
-- Importante: MySQL confirma cada ALTER/CREATE al instante. Si una sentencia falla,
-- corrige la causa y continúa desde esa sentencia; no repitas las anteriores.
-- Recomendado: exporta una copia de la base antes (phpMyAdmin → Exportar).
-- ============================================================================

SET NAMES utf8mb4;
USE `uni_alert`;

-- 1. Rol docente ---------------------------------------------------------------
ALTER TABLE `usuario`
  MODIFY `rol` enum('profesor','docente','director_programa','administrador') NOT NULL;
UPDATE `usuario` SET `rol` = 'docente' WHERE `rol` = 'profesor';
ALTER TABLE `usuario`
  MODIFY `rol` enum('docente','director_programa','administrador') NOT NULL;

-- 2. Llave foránea con nombre uniforme y director con programa -------------------
-- Si esta consulta devuelve filas, asígnales un programa antes de continuar:
SELECT `id_usuario`, `nombre` AS `director_sin_programa` FROM `usuario`
WHERE `rol` = 'director_programa' AND `id_programa` IS NULL;

ALTER TABLE `usuario` DROP FOREIGN KEY `usuario_ibfk_1`;
ALTER TABLE `usuario`
  -- RESTRICT: MariaDB no admite el CHECK de abajo si la llave tiene SET NULL o CASCADE (error 1901).
  ADD CONSTRAINT `fk_usuario_programa` FOREIGN KEY (`id_programa`) REFERENCES `programa` (`id_programa`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  ADD CONSTRAINT `chk_usuario_director` CHECK (`rol` <> 'director_programa' OR `id_programa` IS NOT NULL);

-- 3. Semestres -----------------------------------------------------------------
ALTER TABLE `programa`
  DROP CONSTRAINT IF EXISTS `chk_programa_semestres`,  -- las bases anteriores no la tienen
  CHANGE COLUMN `cantidad_semestre` `cantidad_semestres` tinyint(2) unsigned NOT NULL,
  ADD CONSTRAINT `chk_programa_semestres` CHECK (`cantidad_semestres` BETWEEN 1 AND 12);

ALTER TABLE `asignatura`
  MODIFY `semestre` tinyint(2) unsigned NOT NULL;

-- 4. Reglas del motor de alertas -------------------------------------------------
CREATE TABLE `regla_alerta` (
  `id_regla` int(11) NOT NULL AUTO_INCREMENT,
  `indicador` enum('calificacion','inasistencia','tendencia') NOT NULL
    COMMENT 'calificacion: nota 0 a 5; inasistencia: % 0 a 100; tendencia: notas descendentes',
  `descripcion` varchar(100) NOT NULL,
  `valor_minimo` decimal(5,2) NOT NULL DEFAULT 0 COMMENT 'La regla aplica si valor_minimo <= valor < valor_maximo',
  `valor_maximo` decimal(5,2) DEFAULT NULL COMMENT 'NULL = sin tope',
  `puntos` tinyint(3) unsigned NOT NULL,
  PRIMARY KEY (`id_regla`),
  UNIQUE KEY `uq_regla_rango` (`indicador`, `valor_minimo`),
  CONSTRAINT `chk_regla_puntos` CHECK (`puntos` <= 100),
  CONSTRAINT `chk_regla_rango` CHECK (`valor_minimo` >= 0 AND (`valor_maximo` IS NULL OR `valor_maximo` > `valor_minimo`))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `nivel_riesgo` (
  `id_nivel` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(50) NOT NULL,
  `color` enum('verde','amarillo','rojo') NOT NULL,
  `puntaje_minimo` tinyint(3) unsigned NOT NULL,
  `puntaje_maximo` tinyint(3) unsigned NOT NULL COMMENT 'Incluido en el nivel',
  PRIMARY KEY (`id_nivel`),
  UNIQUE KEY `uq_nivel_nombre` (`nombre`),
  UNIQUE KEY `uq_nivel_color` (`color`),
  UNIQUE KEY `uq_nivel_minimo` (`puntaje_minimo`),
  CONSTRAINT `chk_nivel_rango` CHECK (`puntaje_minimo` <= `puntaje_maximo` AND `puntaje_maximo` <= 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- Valores de la versión mínima del enunciado (sección 8). Los umbrales de inasistencia
-- son una propuesta; se ajustan desde Administrador → regla_alerta.
INSERT INTO `regla_alerta` (`indicador`, `descripcion`, `valor_minimo`, `valor_maximo`, `puntos`) VALUES
  ('calificacion', 'Nota menor que 3,0',              0.00, 3.00, 40),
  ('calificacion', 'Nota entre 3,0 y 3,49',           3.00, 3.50, 20),
  ('calificacion', 'Nota entre 3,5 y 3,99',           3.50, 4.00, 10),
  ('calificacion', 'Nota de 4,0 o más',               4.00, NULL,  0),
  ('inasistencia', 'Inasistencia baja (menos de 10 %)',  0.00, 10.00,  0),
  ('inasistencia', 'Inasistencia media (10 % a 19,99 %)', 10.00, 20.00, 15),
  ('inasistencia', 'Inasistencia alta (20 % o más)',  20.00, NULL, 30),
  ('tendencia',    'Notas descendentes en los cortes disponibles', 0.00, NULL, 20);

INSERT INTO `nivel_riesgo` (`nombre`, `color`, `puntaje_minimo`, `puntaje_maximo`) VALUES
  ('Bajo / Normal',       'verde',     0,  29),
  ('Requiere atención',   'amarillo', 30,  59),
  ('Atención prioritaria', 'rojo',    60, 100);

-- 5. Vistas ---------------------------------------------------------------------
-- nota_acumulada: lo que el estudiante lleva ganado de la nota final (P1 30 %, P2 30 %,
-- examen 40 %) con los cortes ya calificados.
CREATE OR REPLACE VIEW `v_notas_matricula` AS
SELECT m.id_matricula,
       MAX(CASE WHEN c.corte = 1 THEN c.nota END) AS corte_1,
       MAX(CASE WHEN c.corte = 2 THEN c.nota END) AS corte_2,
       MAX(CASE WHEN c.corte = 3 THEN c.nota END) AS corte_3,
       COUNT(c.id_calificacion) AS cortes_calificados,
       ROUND(AVG(c.nota), 2) AS promedio_disponible,
       ROUND(SUM(c.nota * CASE c.corte WHEN 1 THEN 0.30 WHEN 2 THEN 0.30 WHEN 3 THEN 0.40 END), 2) AS nota_acumulada
FROM matricula m
LEFT JOIN calificacion c ON c.id_matricula = m.id_matricula
GROUP BY m.id_matricula;

CREATE OR REPLACE VIEW `v_resumen_matricula` AS
SELECT m.id_matricula,
       pr.id_programa, pr.nombre AS programa,
       pe.id_periodo, pe.nombre AS periodo,
       a.semestre, a.id_asignatura, a.cod_asignatura, a.nombre AS asignatura,
       g.id_grupo, g.cod_grupo,
       e.id_estudiante, e.cod_estudiante, e.nombre AS estudiante,
       n.corte_1, n.corte_2, n.corte_3, n.cortes_calificados, n.promedio_disponible, n.nota_acumulada,
       ia.total_faltas, ia.semanas_registradas, ia.porcentaje_inasistencia
FROM matricula m
JOIN estudiante e ON e.id_estudiante = m.id_estudiante
JOIN grupo g ON g.id_grupo = m.id_grupo
JOIN asignatura a ON a.id_asignatura = g.id_asignatura
JOIN programa pr ON pr.id_programa = a.id_programa
JOIN periodo pe ON pe.id_periodo = g.id_periodo
JOIN v_notas_matricula n ON n.id_matricula = m.id_matricula
JOIN v_inasistencia_matricula ia ON ia.id_matricula = m.id_matricula;

-- Indicadores por asignatura en cada periodo (agrupando por semestre se obtiene el del semestre).
CREATE OR REPLACE VIEW `v_indicadores_asignatura` AS
SELECT r.id_periodo, r.periodo, r.id_programa, r.programa, r.semestre,
       r.id_asignatura, r.cod_asignatura, r.asignatura,
       COUNT(DISTINCT r.id_grupo) AS grupos,
       COUNT(*) AS matriculados,
       COUNT(r.promedio_disponible) AS con_notas,
       ROUND(AVG(r.promedio_disponible), 2) AS promedio,
       COALESCE(SUM(r.promedio_disponible < 3), 0) AS con_promedio_bajo,
       ROUND(AVG(r.porcentaje_inasistencia), 2) AS inasistencia_promedio
FROM v_resumen_matricula r
GROUP BY r.id_periodo, r.periodo, r.id_programa, r.programa, r.semestre,
         r.id_asignatura, r.cod_asignatura, r.asignatura;

-- Comprobación
SELECT (SELECT COUNT(*) FROM regla_alerta) AS reglas,
       (SELECT COUNT(*) FROM nivel_riesgo) AS niveles,
       (SELECT COUNT(*) FROM usuario WHERE rol = 'docente') AS cuentas_docente;
