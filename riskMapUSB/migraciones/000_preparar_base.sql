-- Prepara bases creadas con una versión anterior del volcado. Aplicar ANTES de 001-004.
--   * Corrige el nombre de la tabla `inansistencia` -> `inasistencia` (el código usa
--     `inasistencia`; con el nombre viejo, las cargas de inasistencias fallan).
--   * Crea la tabla `usuario` si todavía no existe (la migración 003 la necesita).
-- Si tu base ya tiene `inasistencia` y `usuario`, sáltate este archivo.
-- Nota: MySQL confirma cada ALTER TABLE al instante; si una sentencia falla,
-- corrige y vuelve a ejecutar desde esa línea.
USE `uni_alert`;

-- 1) Nombre de la tabla. InnoDB renombra solas sus claves foráneas
--    (inansistencia_ibfk_N -> inasistencia_ibfk_N), que usa la migración 002.
RENAME TABLE `inansistencia` TO `inasistencia`;

-- 2) Cuentas de acceso de la aplicación (misma definición que uni_alert.sql).
CREATE TABLE IF NOT EXISTS `usuario` (
  `id_usuario` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) NOT NULL,
  `correo` varchar(150) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `rol` enum('profesor','director_programa','administrador') NOT NULL,
  `id_programa` int(11) DEFAULT NULL,
  PRIMARY KEY (`id_usuario`),
  UNIQUE KEY `correo` (`correo`),
  KEY `id_programa` (`id_programa`),
  CONSTRAINT `usuario_ibfk_1` FOREIGN KEY (`id_programa`) REFERENCES `programa` (`id_programa`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
