-- ============================================================================
-- UniAlert · Script de creación de la base de datos `uni_alert` (esquema versión 7)
-- MariaDB 10.4+ (XAMPP) o MySQL 8.0.16+ (las versiones anteriores ignoran los CHECK).
--
-- Modelo:
--   programa 1─N asignatura 1─N grupo N─1 periodo
--                                  │ N─1 docente 1─1 usuario N─1 rol
--   estudiante 1─N matricula N─1 grupo
--   matricula 1─N calificacion N─1 corte      (una fila por corte calificado)
--   matricula 1─N inasistencia                (una fila por semana del reporte)
--   regla_alerta N─1 indicador · nivel_riesgo: configuración del motor de alertas
--   importacion: bitácora de cada importación confirmada (grupo, cuenta, fecha, conteos)
--   version_esquema: versión de esta estructura (la aplicación la comprueba al iniciar)
--
-- Decisiones de diseño:
--   * Tercera forma normal. Ningún dato se guarda dos veces ni se guarda si se puede
--     calcular: el nombre y el correo de un docente están solo en su cuenta (usuario); el
--     límite superior de una regla o de un nivel es el mínimo del siguiente; el puntaje de
--     riesgo se calcula en cada consulta con las reglas vigentes.
--   * Tablas de búsqueda (rol, indicador, corte, nivel_riesgo) en lugar de ENUM: los valores
--     son datos con nombre visible, se amplían sin ALTER TABLE y las llaves foráneas los validan.
--   * Un docente es una cuenta con rol 'docente'. La llave foránea compuesta
--     docente(id_usuario, rol) → usuario(id_usuario, rol), con rol fijo en 'docente', hace
--     que la base rechace un docente ligado a una cuenta de otro rol, y que una cuenta no
--     pueda dejar el rol docente mientras tenga su registro de docente.
--   * Llaves foráneas: ON UPDATE RESTRICT siempre (las claves sustitutas no cambian);
--     ON DELETE RESTRICT para catálogos y personas, para no perder historial académico por
--     un borrado; ON DELETE CASCADE solo en las entidades débiles (las calificaciones y las
--     inasistencias pertenecen a su matrícula).
--   * Claves primarias: BIGINT UNSIGNED en las tablas que crecen con cada importación
--     (matricula, calificacion, inasistencia, importacion); INT UNSIGNED en personas y
--     catálogos; clave natural corta en las tablas de búsqueda.
--   * Un corte sin calificar NO tiene fila en `calificacion`; así se distingue de un 0,0
--     realmente registrado.
--   * El % de inasistencia lo calcula el portal sobre las horas del curso y no se puede
--     recalcular con el reporte; se guarda en la matrícula tal como viene.
--   * estudiante.correo admite NULL: el reporte de inasistencia no trae correos; se
--     completa con el reporte de notas. Es UNIQUE (admite varios NULL).
--   * Cotejamiento utf8mb4_spanish_ci: existe en MariaDB 10.4 y en MySQL 8, y ordena la ñ
--     como en español. (En MySQL 8 el equivalente moderno es utf8mb4_es_0900_ai_ci; MariaDB
--     10.4 no tiene los cotejamientos _0900_.)
--
-- Solo crea las tablas, vacías, con la configuración inicial del motor de alertas.
-- Para datos de prueba importa luego datos_demo.sql. Para pasar una base de la versión
-- anterior a esta, usa scripts/migrar_esquema.py (no borres nada a mano).
-- ============================================================================

SET NAMES utf8mb4;
-- Modo estricto: un dato inválido o demasiado largo es un error, no se recorta en silencio.
SET SESSION sql_mode = 'STRICT_ALL_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION';
CREATE DATABASE IF NOT EXISTS `uni_alert` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_spanish_ci;
USE `uni_alert`;

-- ---------------------------------------------------------------------------
-- Versión de la estructura
-- ---------------------------------------------------------------------------
CREATE TABLE `version_esquema` (
  `version` smallint unsigned NOT NULL,
  `descripcion` varchar(200) NOT NULL,
  `aplicada_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`version`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

-- ---------------------------------------------------------------------------
-- Tablas de búsqueda
-- ---------------------------------------------------------------------------
CREATE TABLE `rol` (
  `codigo` varchar(30) NOT NULL COMMENT 'Lo usa la aplicación para los permisos',
  `nombre` varchar(50) NOT NULL,
  PRIMARY KEY (`codigo`),
  UNIQUE KEY `uq_rol_nombre` (`nombre`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

CREATE TABLE `indicador` (
  `codigo` varchar(20) NOT NULL COMMENT 'Lo usa el motor de alertas',
  `nombre` varchar(50) NOT NULL,
  `descripcion` varchar(200) NOT NULL COMMENT 'Sobre qué valor se evalúan sus reglas',
  PRIMARY KEY (`codigo`),
  UNIQUE KEY `uq_indicador_nombre` (`nombre`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

CREATE TABLE `corte` (
  `id_corte` tinyint unsigned NOT NULL COMMENT 'Orden del corte en el periodo',
  `codigo` varchar(10) NOT NULL COMMENT 'Columna del reporte de notas: P1, P2, Exa',
  `nombre` varchar(50) NOT NULL,
  `peso` decimal(3,2) NOT NULL COMMENT 'Fracción de la nota final (0,30 = 30 %)',
  PRIMARY KEY (`id_corte`),
  UNIQUE KEY `uq_corte_codigo` (`codigo`),
  CONSTRAINT `chk_corte_peso` CHECK (`peso` > 0 AND `peso` <= 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

-- ---------------------------------------------------------------------------
-- Catálogo académico
-- ---------------------------------------------------------------------------
CREATE TABLE `programa` (
  `id_programa` int unsigned NOT NULL AUTO_INCREMENT,
  `cod_programa` varchar(20) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `cantidad_semestres` tinyint unsigned NOT NULL,
  PRIMARY KEY (`id_programa`),
  UNIQUE KEY `uq_programa_codigo` (`cod_programa`),
  UNIQUE KEY `uq_programa_nombre` (`nombre`),
  CONSTRAINT `chk_programa_semestres` CHECK (`cantidad_semestres` BETWEEN 1 AND 12)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

CREATE TABLE `periodo` (
  `id_periodo` int unsigned NOT NULL AUTO_INCREMENT,
  `anio` smallint unsigned NOT NULL,
  `numero` tinyint unsigned NOT NULL COMMENT '1 = primer semestre, 2 = segundo, 3 = intersemestral',
  `nombre` varchar(7) AS (CONCAT(`anio`, '-', `numero`)) VIRTUAL COMMENT 'Calculado: 2026-2',
  PRIMARY KEY (`id_periodo`),
  UNIQUE KEY `uq_periodo_anio_numero` (`anio`, `numero`),
  CONSTRAINT `chk_periodo_anio` CHECK (`anio` BETWEEN 2000 AND 2100),
  CONSTRAINT `chk_periodo_numero` CHECK (`numero` BETWEEN 1 AND 3)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

CREATE TABLE `asignatura` (
  `id_asignatura` int unsigned NOT NULL AUTO_INCREMENT,
  `cod_asignatura` varchar(20) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `id_programa` int unsigned NOT NULL,
  `semestre` tinyint unsigned NOT NULL COMMENT 'No puede superar programa.cantidad_semestres (trigger)',
  PRIMARY KEY (`id_asignatura`),
  UNIQUE KEY `uq_asignatura_codigo` (`cod_asignatura`),
  UNIQUE KEY `uq_asignatura_programa_nombre` (`id_programa`, `nombre`),
  CONSTRAINT `chk_asignatura_semestre` CHECK (`semestre` BETWEEN 1 AND 12),
  CONSTRAINT `fk_asignatura_programa` FOREIGN KEY (`id_programa`) REFERENCES `programa` (`id_programa`)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

-- ---------------------------------------------------------------------------
-- Cuentas de la aplicación y docentes
-- ---------------------------------------------------------------------------
CREATE TABLE `usuario` (
  `id_usuario` int unsigned NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) NOT NULL,
  `correo` varchar(150) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `rol` varchar(30) NOT NULL,
  `id_programa` int unsigned DEFAULT NULL COMMENT 'Programa que dirige (obligatorio para el Director de Programa)',
  PRIMARY KEY (`id_usuario`),
  UNIQUE KEY `uq_usuario_correo` (`correo`),
  UNIQUE KEY `uq_usuario_id_rol` (`id_usuario`, `rol`) COMMENT 'Destino de la llave compuesta de docente',
  KEY `ix_usuario_rol` (`rol`),
  KEY `ix_usuario_programa` (`id_programa`),
  CONSTRAINT `chk_usuario_director` CHECK (`rol` <> 'director_programa' OR `id_programa` IS NOT NULL),
  CONSTRAINT `fk_usuario_rol` FOREIGN KEY (`rol`) REFERENCES `rol` (`codigo`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_usuario_programa` FOREIGN KEY (`id_programa`) REFERENCES `programa` (`id_programa`)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

CREATE TABLE `docente` (
  `id_docente` int unsigned NOT NULL AUTO_INCREMENT,
  `cod_docente` varchar(20) NOT NULL,
  `id_usuario` int unsigned NOT NULL COMMENT 'Cuenta del docente: nombre y correo están allí',
  `rol` varchar(30) NOT NULL DEFAULT 'docente' COMMENT 'Siempre docente: amarra el registro al rol de la cuenta',
  PRIMARY KEY (`id_docente`),
  UNIQUE KEY `uq_docente_codigo` (`cod_docente`),
  UNIQUE KEY `uq_docente_usuario` (`id_usuario`, `rol`),
  CONSTRAINT `chk_docente_rol` CHECK (`rol` = 'docente'),
  CONSTRAINT `fk_docente_usuario` FOREIGN KEY (`id_usuario`, `rol`) REFERENCES `usuario` (`id_usuario`, `rol`)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

-- ---------------------------------------------------------------------------
-- Grupos (una asignatura dictada en un periodo por un docente)
-- ---------------------------------------------------------------------------
CREATE TABLE `grupo` (
  `id_grupo` int unsigned NOT NULL AUTO_INCREMENT,
  `cod_grupo` varchar(20) NOT NULL COMMENT 'Se puede repetir en otro periodo',
  `nombre` varchar(100) NOT NULL,
  `id_periodo` int unsigned NOT NULL,
  `id_asignatura` int unsigned NOT NULL,
  `id_docente` int unsigned NOT NULL,
  PRIMARY KEY (`id_grupo`),
  UNIQUE KEY `uq_grupo_codigo_periodo` (`cod_grupo`, `id_periodo`),
  KEY `ix_grupo_periodo_asignatura` (`id_periodo`, `id_asignatura`) COMMENT 'Mapa de riesgo: periodo y luego programa',
  KEY `ix_grupo_asignatura` (`id_asignatura`),
  KEY `ix_grupo_docente` (`id_docente`),
  CONSTRAINT `fk_grupo_periodo` FOREIGN KEY (`id_periodo`) REFERENCES `periodo` (`id_periodo`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_grupo_asignatura` FOREIGN KEY (`id_asignatura`) REFERENCES `asignatura` (`id_asignatura`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_grupo_docente` FOREIGN KEY (`id_docente`) REFERENCES `docente` (`id_docente`)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

-- ---------------------------------------------------------------------------
-- Estudiantes y matrículas
-- ---------------------------------------------------------------------------
CREATE TABLE `estudiante` (
  `id_estudiante` int unsigned NOT NULL AUTO_INCREMENT,
  `cod_estudiante` varchar(20) NOT NULL COMMENT 'Clave para homologar los reportes (texto: conserva ceros iniciales)',
  `id_programa` int unsigned NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `correo` varchar(150) DEFAULT NULL COMMENT 'El reporte de inasistencia no lo trae; se completa con el de notas',
  PRIMARY KEY (`id_estudiante`),
  UNIQUE KEY `uq_estudiante_codigo` (`cod_estudiante`),
  UNIQUE KEY `uq_estudiante_correo` (`correo`),
  KEY `ix_estudiante_programa` (`id_programa`),
  CONSTRAINT `fk_estudiante_programa` FOREIGN KEY (`id_programa`) REFERENCES `programa` (`id_programa`)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

CREATE TABLE `matricula` (
  `id_matricula` bigint unsigned NOT NULL AUTO_INCREMENT,
  `id_grupo` int unsigned NOT NULL,
  `id_estudiante` int unsigned NOT NULL,
  `porcentaje_inasistencia` decimal(5,2) DEFAULT NULL COMMENT '% del último reporte de inasistencia (0 a 100)',
  PRIMARY KEY (`id_matricula`),
  UNIQUE KEY `uq_matricula_grupo_estudiante` (`id_grupo`, `id_estudiante`),
  KEY `ix_matricula_estudiante` (`id_estudiante`),
  CONSTRAINT `chk_matricula_porcentaje` CHECK (`porcentaje_inasistencia` BETWEEN 0 AND 100),
  CONSTRAINT `fk_matricula_grupo` FOREIGN KEY (`id_grupo`) REFERENCES `grupo` (`id_grupo`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_matricula_estudiante` FOREIGN KEY (`id_estudiante`) REFERENCES `estudiante` (`id_estudiante`)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

-- ---------------------------------------------------------------------------
-- Datos importados de los reportes (entidades débiles de la matrícula)
-- ---------------------------------------------------------------------------
CREATE TABLE `calificacion` (
  `id_calificacion` bigint unsigned NOT NULL AUTO_INCREMENT,
  `id_matricula` bigint unsigned NOT NULL,
  `id_corte` tinyint unsigned NOT NULL,
  `nota` decimal(3,2) NOT NULL,
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_calificacion`),
  UNIQUE KEY `uq_calificacion_matricula_corte` (`id_matricula`, `id_corte`),
  KEY `ix_calificacion_corte` (`id_corte`),
  CONSTRAINT `chk_calificacion_nota` CHECK (`nota` BETWEEN 0 AND 5),
  CONSTRAINT `fk_calificacion_matricula` FOREIGN KEY (`id_matricula`) REFERENCES `matricula` (`id_matricula`)
    ON DELETE CASCADE ON UPDATE RESTRICT,
  CONSTRAINT `fk_calificacion_corte` FOREIGN KEY (`id_corte`) REFERENCES `corte` (`id_corte`)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

CREATE TABLE `inasistencia` (
  `id_inasistencia` bigint unsigned NOT NULL AUTO_INCREMENT,
  `id_matricula` bigint unsigned NOT NULL,
  `semana` tinyint unsigned NOT NULL COMMENT 'Semana del reporte, desde el inicio del periodo',
  `cantidad` smallint unsigned NOT NULL COMMENT 'Faltas registradas en esa semana',
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_inasistencia`),
  UNIQUE KEY `uq_inasistencia_matricula_semana` (`id_matricula`, `semana`),
  CONSTRAINT `chk_inasistencia_semana` CHECK (`semana` BETWEEN 1 AND 30),
  CONSTRAINT `fk_inasistencia_matricula` FOREIGN KEY (`id_matricula`) REFERENCES `matricula` (`id_matricula`)
    ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

-- ---------------------------------------------------------------------------
-- Configuración del motor de alertas (editable desde el módulo de administración)
-- ---------------------------------------------------------------------------
CREATE TABLE `regla_alerta` (
  `id_regla` int unsigned NOT NULL AUTO_INCREMENT,
  `indicador` varchar(20) NOT NULL,
  `descripcion` varchar(100) NOT NULL,
  `valor_minimo` decimal(5,2) NOT NULL DEFAULT 0
    COMMENT 'La regla aplica desde este valor hasta el mínimo de la siguiente regla del indicador',
  `puntos` tinyint unsigned NOT NULL,
  PRIMARY KEY (`id_regla`),
  UNIQUE KEY `uq_regla_indicador_minimo` (`indicador`, `valor_minimo`),
  CONSTRAINT `chk_regla_puntos` CHECK (`puntos` <= 100),
  CONSTRAINT `chk_regla_minimo` CHECK (`valor_minimo` >= 0),
  CONSTRAINT `fk_regla_indicador` FOREIGN KEY (`indicador`) REFERENCES `indicador` (`codigo`)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

CREATE TABLE `nivel_riesgo` (
  `codigo` varchar(10) NOT NULL COMMENT 'verde, amarillo, rojo: también es la clase visual del nivel',
  `nombre` varchar(50) NOT NULL,
  `puntaje_minimo` tinyint unsigned NOT NULL
    COMMENT 'El nivel va desde este puntaje hasta el mínimo del siguiente nivel',
  PRIMARY KEY (`codigo`),
  UNIQUE KEY `uq_nivel_nombre` (`nombre`),
  UNIQUE KEY `uq_nivel_minimo` (`puntaje_minimo`),
  CONSTRAINT `chk_nivel_minimo` CHECK (`puntaje_minimo` <= 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

-- ---------------------------------------------------------------------------
-- Bitácora de importaciones (quién cargó qué, cuándo y en qué grupo)
-- ---------------------------------------------------------------------------
CREATE TABLE `importacion` (
  `id_importacion` bigint unsigned NOT NULL AUTO_INCREMENT,
  `id_grupo` int unsigned NOT NULL,
  `id_usuario` int unsigned NOT NULL COMMENT 'Cuenta que confirmó la importación',
  `importado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `archivo_notas` varchar(255) DEFAULT NULL,
  `archivo_inasistencia` varchar(255) DEFAULT NULL,
  `estudiantes_nuevos` smallint unsigned NOT NULL DEFAULT 0,
  `estudiantes_vinculados` smallint unsigned NOT NULL DEFAULT 0,
  `notas_guardadas` smallint unsigned NOT NULL DEFAULT 0,
  `semanas_guardadas` smallint unsigned NOT NULL DEFAULT 0,
  PRIMARY KEY (`id_importacion`),
  KEY `ix_importacion_grupo_fecha` (`id_grupo`, `importado_en`),
  KEY `ix_importacion_usuario` (`id_usuario`),
  CONSTRAINT `chk_importacion_archivo` CHECK (`archivo_notas` IS NOT NULL OR `archivo_inasistencia` IS NOT NULL),
  CONSTRAINT `fk_importacion_grupo` FOREIGN KEY (`id_grupo`) REFERENCES `grupo` (`id_grupo`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_importacion_usuario` FOREIGN KEY (`id_usuario`) REFERENCES `usuario` (`id_usuario`)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

-- ---------------------------------------------------------------------------
-- Reglas entre tablas que un CHECK no puede expresar
-- ---------------------------------------------------------------------------
DELIMITER $$

CREATE TRIGGER `trg_asignatura_semestre_insert` BEFORE INSERT ON `asignatura` FOR EACH ROW
BEGIN
  IF NEW.semestre > (SELECT cantidad_semestres FROM programa WHERE id_programa = NEW.id_programa) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'El semestre de la asignatura supera la cantidad de semestres del programa.';
  END IF;
END$$

CREATE TRIGGER `trg_asignatura_semestre_update` BEFORE UPDATE ON `asignatura` FOR EACH ROW
BEGIN
  IF NEW.semestre > (SELECT cantidad_semestres FROM programa WHERE id_programa = NEW.id_programa) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'El semestre de la asignatura supera la cantidad de semestres del programa.';
  END IF;
END$$

CREATE TRIGGER `trg_programa_semestres_update` BEFORE UPDATE ON `programa` FOR EACH ROW
BEGIN
  IF NEW.cantidad_semestres < OLD.cantidad_semestres AND EXISTS (
      SELECT 1 FROM asignatura WHERE id_programa = OLD.id_programa AND semestre > NEW.cantidad_semestres) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'El programa tiene asignaturas en semestres mayores que la nueva cantidad de semestres.';
  END IF;
END$$

DELIMITER ;

-- ---------------------------------------------------------------------------
-- Datos iniciales (no son de prueba: la aplicación los necesita)
-- ---------------------------------------------------------------------------
INSERT INTO `version_esquema` (`version`, `descripcion`) VALUES
  (7, 'Esquema normalizado: tablas de búsqueda, docente ligado al rol, bitácora de importaciones');

INSERT INTO `rol` (`codigo`, `nombre`) VALUES
  ('administrador',     'Administrador'),
  ('director_programa', 'Director de Programa'),
  ('docente',           'Docente');

INSERT INTO `indicador` (`codigo`, `nombre`, `descripcion`) VALUES
  ('calificacion', 'Calificación', 'Promedio de los cortes ya calificados (0 a 5)'),
  ('inasistencia', 'Inasistencia', 'Porcentaje de inasistencia del reporte (0 a 100)'),
  ('tendencia',    'Tendencia',    'Dos o más cortes, cada nota menor que la anterior');

INSERT INTO `corte` (`id_corte`, `codigo`, `nombre`, `peso`) VALUES
  (1, 'P1',  'Primer parcial',  0.30),
  (2, 'P2',  'Segundo parcial', 0.30),
  (3, 'Exa', 'Examen final',    0.40);

-- Valores de la versión mínima del enunciado (sección 8). Los umbrales de inasistencia son
-- una propuesta y se pueden ajustar.
INSERT INTO `regla_alerta` (`indicador`, `descripcion`, `valor_minimo`, `puntos`) VALUES
  ('calificacion', 'Nota menor que 3,0',                   0.00, 40),
  ('calificacion', 'Nota entre 3,0 y 3,49',                3.00, 20),
  ('calificacion', 'Nota entre 3,5 y 3,99',                3.50, 10),
  ('calificacion', 'Nota de 4,0 o más',                    4.00,  0),
  ('inasistencia', 'Inasistencia baja (menos de 10 %)',    0.00,  0),
  ('inasistencia', 'Inasistencia media (10 % a 19,99 %)', 10.00, 15),
  ('inasistencia', 'Inasistencia alta (20 % o más)',      20.00, 30),
  ('tendencia',    'Notas descendentes en los cortes disponibles', 0.00, 20);

INSERT INTO `nivel_riesgo` (`codigo`, `nombre`, `puntaje_minimo`) VALUES
  ('verde',    'Bajo / Normal',         0),
  ('amarillo', 'Requiere atención',    30),
  ('rojo',     'Atención prioritaria', 60);

-- ---------------------------------------------------------------------------
-- Vistas para el dashboard, el motor de alertas y el módulo de administración
-- ---------------------------------------------------------------------------

-- Docente con el nombre y el correo de su cuenta.
CREATE OR REPLACE VIEW `v_docente` AS
SELECT d.id_docente, d.cod_docente, d.id_usuario, u.nombre, u.correo
FROM docente d
JOIN usuario u ON u.id_usuario = d.id_usuario;

-- Notas por matrícula en columnas (corte_1..3), con el promedio de los cortes calificados
-- y la nota acumulada: lo que lleva ganado de la nota final según el peso de cada corte.
CREATE OR REPLACE VIEW `v_notas_matricula` AS
SELECT m.id_matricula,
       MAX(CASE WHEN c.id_corte = 1 THEN c.nota END) AS corte_1,
       MAX(CASE WHEN c.id_corte = 2 THEN c.nota END) AS corte_2,
       MAX(CASE WHEN c.id_corte = 3 THEN c.nota END) AS corte_3,
       COUNT(c.id_calificacion) AS cortes_calificados,
       ROUND(AVG(c.nota), 2) AS promedio_disponible,
       ROUND(SUM(c.nota * co.peso), 2) AS nota_acumulada
FROM matricula m
LEFT JOIN calificacion c ON c.id_matricula = m.id_matricula
LEFT JOIN corte co ON co.id_corte = c.id_corte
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
