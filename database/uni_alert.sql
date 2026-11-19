-- ============================================================================
-- UniAlert · Script de creación de la base de datos `uni_alert`
-- MariaDB 10.4+ (XAMPP) o MySQL 8.0.16+ (las versiones anteriores ignoran CHECK).
--
-- Modelo (basado en la Figura 4 del enunciado):
--   programa 1─N asignatura 1─N grupo N─1 periodo
--                                  │ N─1 docente N─0..1 usuario
--   estudiante 1─N matricula N─1 grupo
--   matricula 1─N calificacion   (una fila por corte con nota)
--   matricula 1─N inasistencia   (una fila por semana del reporte)
--   regla_alerta y nivel_riesgo: configuración del motor de alertas (sin llaves foráneas)
--
-- Decisiones de diseño:
--   * Las reglas de puntaje y los niveles de riesgo son datos, no código: el enunciado
--     pide reglas configurables. El puntaje calculado NO se guarda, porque se deriva de
--     las notas, la inasistencia y estas reglas.
--   * El rol de la cuenta se llama 'docente', igual que la tabla docente. Un director
--     de programa debe tener programa (CHECK chk_usuario_director). Por eso la llave
--     usuario → programa es RESTRICT: MariaDB no admite en un CHECK una columna cuya
--     llave foránea tiene SET NULL o CASCADE (error 1901).
--   * El semestre es un atributo de la asignatura (1..12), no una tabla aparte:
--     depende solo de la asignatura, así que no genera redundancia.
--   * Un corte sin calificar NO tiene fila en `calificacion`; así se distingue de
--     un 0,0 realmente registrado.
--   * El % de inasistencia lo calcula el portal sobre las horas del curso y no se
--     puede recalcular con el reporte; se guarda en la matrícula tal como viene.
--   * estudiante.correo admite NULL: el reporte de inasistencia no trae correos, y así
--     un estudiante puede crearse con él; el correo se completa con el reporte de notas.
--
-- Solo crea las tablas, vacías. Para datos de prueba importa luego datos_demo.sql.
-- Si ya tienes una base creada con una versión anterior, usa database/migraciones/.
-- ============================================================================

SET NAMES utf8mb4;
CREATE DATABASE IF NOT EXISTS `uni_alert` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE `uni_alert`;

-- ---------------------------------------------------------------------------
-- Catálogo académico
-- ---------------------------------------------------------------------------
CREATE TABLE `programa` (
  `id_programa` int(11) NOT NULL AUTO_INCREMENT,
  `cod_programa` varchar(50) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `cantidad_semestres` tinyint(2) unsigned NOT NULL,
  PRIMARY KEY (`id_programa`),
  UNIQUE KEY `cod_programa` (`cod_programa`),
  CONSTRAINT `chk_programa_semestres` CHECK (`cantidad_semestres` BETWEEN 1 AND 12)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `periodo` (
  `id_periodo` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(50) NOT NULL COMMENT 'Por ejemplo 2026-2',
  PRIMARY KEY (`id_periodo`),
  UNIQUE KEY `nombre` (`nombre`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `asignatura` (
  `id_asignatura` int(11) NOT NULL AUTO_INCREMENT,
  `cod_asignatura` varchar(50) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `id_programa` int(11) NOT NULL,
  `semestre` tinyint(2) unsigned NOT NULL,
  PRIMARY KEY (`id_asignatura`),
  UNIQUE KEY `cod_asignatura` (`cod_asignatura`),
  KEY `id_programa` (`id_programa`),
  CONSTRAINT `chk_asignatura_semestre` CHECK (`semestre` BETWEEN 1 AND 12),
  CONSTRAINT `fk_asignatura_programa` FOREIGN KEY (`id_programa`) REFERENCES `programa` (`id_programa`)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- ---------------------------------------------------------------------------
-- Cuentas de la aplicación y docentes
-- ---------------------------------------------------------------------------
CREATE TABLE `usuario` (
  `id_usuario` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) NOT NULL,
  `correo` varchar(150) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `rol` enum('docente','director_programa','administrador') NOT NULL,
  `id_programa` int(11) DEFAULT NULL COMMENT 'Programa que dirige o al que pertenece la cuenta',
  PRIMARY KEY (`id_usuario`),
  UNIQUE KEY `correo` (`correo`),
  KEY `id_programa` (`id_programa`),
  CONSTRAINT `chk_usuario_director` CHECK (`rol` <> 'director_programa' OR `id_programa` IS NOT NULL),
  CONSTRAINT `fk_usuario_programa` FOREIGN KEY (`id_programa`) REFERENCES `programa` (`id_programa`)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `docente` (
  `id_docente` int(11) NOT NULL AUTO_INCREMENT,
  `cod_docente` varchar(50) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `correo` varchar(100) NOT NULL,
  `id_usuario` int(11) DEFAULT NULL COMMENT 'Cuenta con la que el docente entra a la aplicación',
  PRIMARY KEY (`id_docente`),
  UNIQUE KEY `cod_docente` (`cod_docente`),
  UNIQUE KEY `uq_docente_usuario` (`id_usuario`),
  CONSTRAINT `fk_docente_usuario` FOREIGN KEY (`id_usuario`) REFERENCES `usuario` (`id_usuario`)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- ---------------------------------------------------------------------------
-- Grupos (una asignatura dictada en un periodo por un docente)
-- ---------------------------------------------------------------------------
CREATE TABLE `grupo` (
  `id_grupo` int(11) NOT NULL AUTO_INCREMENT,
  `cod_grupo` varchar(50) NOT NULL COMMENT 'Se puede repetir en otro periodo',
  `nombre` varchar(100) NOT NULL,
  `id_periodo` int(11) NOT NULL,
  `id_asignatura` int(11) NOT NULL,
  `id_docente` int(11) NOT NULL,
  PRIMARY KEY (`id_grupo`),
  UNIQUE KEY `uq_grupo_periodo` (`cod_grupo`, `id_periodo`),
  KEY `id_asignatura` (`id_asignatura`),
  KEY `id_periodo` (`id_periodo`),
  KEY `id_docente` (`id_docente`),
  CONSTRAINT `fk_grupo_asignatura` FOREIGN KEY (`id_asignatura`) REFERENCES `asignatura` (`id_asignatura`)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_grupo_periodo` FOREIGN KEY (`id_periodo`) REFERENCES `periodo` (`id_periodo`)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_grupo_docente` FOREIGN KEY (`id_docente`) REFERENCES `docente` (`id_docente`)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- ---------------------------------------------------------------------------
-- Estudiantes y matrículas
-- ---------------------------------------------------------------------------
CREATE TABLE `estudiante` (
  `id_estudiante` int(11) NOT NULL AUTO_INCREMENT,
  `cod_estudiante` varchar(50) NOT NULL COMMENT 'Clave para homologar los reportes (texto: conserva ceros iniciales)',
  `id_programa` int(11) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `correo` varchar(100) DEFAULT NULL COMMENT 'El reporte de inasistencia no lo trae; se completa con el de notas',
  PRIMARY KEY (`id_estudiante`),
  UNIQUE KEY `cod_estudiante` (`cod_estudiante`),
  KEY `id_programa` (`id_programa`),
  CONSTRAINT `fk_estudiante_programa` FOREIGN KEY (`id_programa`) REFERENCES `programa` (`id_programa`)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `matricula` (
  `id_matricula` int(11) NOT NULL AUTO_INCREMENT,
  `id_grupo` int(11) NOT NULL,
  `id_estudiante` int(11) NOT NULL,
  `porcentaje_inasistencia` decimal(5,2) DEFAULT NULL COMMENT '% del último reporte de inasistencia (0 a 100)',
  PRIMARY KEY (`id_matricula`),
  UNIQUE KEY `uq_matricula` (`id_grupo`, `id_estudiante`),
  KEY `id_estudiante` (`id_estudiante`),
  CONSTRAINT `chk_matricula_porcentaje` CHECK (`porcentaje_inasistencia` BETWEEN 0 AND 100),
  CONSTRAINT `fk_matricula_grupo` FOREIGN KEY (`id_grupo`) REFERENCES `grupo` (`id_grupo`)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_matricula_estudiante` FOREIGN KEY (`id_estudiante`) REFERENCES `estudiante` (`id_estudiante`)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- ---------------------------------------------------------------------------
-- Datos importados de los reportes
-- ---------------------------------------------------------------------------
CREATE TABLE `calificacion` (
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

-- ---------------------------------------------------------------------------
-- Configuración del motor de alertas (editable desde el módulo de administración)
-- ---------------------------------------------------------------------------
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

-- Valores de la versión mínima del enunciado (sección 8). No son datos de prueba: el motor
-- los necesita. Los umbrales de inasistencia son una propuesta y se pueden ajustar.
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

-- ---------------------------------------------------------------------------
-- Vistas para el dashboard y el motor de alertas
-- ---------------------------------------------------------------------------

-- Notas por matrícula en columnas (corte_1..3), con el promedio de los cortes calificados
-- y la nota acumulada: lo que lleva ganado de la nota final (P1 30 %, P2 30 %, examen 40 %).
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

-- Faltas acumuladas por matrícula.
CREATE OR REPLACE VIEW `v_inasistencia_matricula` AS
SELECT m.id_matricula,
       COALESCE(SUM(i.cantidad), 0) AS total_faltas,
       COUNT(i.id_inasistencia) AS semanas_registradas,
       m.porcentaje_inasistencia
FROM matricula m
LEFT JOIN inasistencia i ON i.id_matricula = m.id_matricula
GROUP BY m.id_matricula, m.porcentaje_inasistencia;

-- Situación de cada estudiante en cada asignatura: Programa → Semestre → Asignatura → Estudiante.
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
