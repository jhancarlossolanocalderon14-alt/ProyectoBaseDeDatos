-- Liga cada docente con su cuenta de acceso mediante docente.id_usuario,
-- en lugar de comparar correos. Para bases creadas antes de este cambio
-- (uni_alert.sql ya lo incluye).
-- Nota: MySQL confirma cada ALTER TABLE al instante; si una sentencia falla,
-- corrige y vuelve a ejecutar desde esa línea.
USE `uni_alert`;

-- 1) Columna, índice único (una cuenta = un docente) y clave foránea.
ALTER TABLE `docente`
  ADD COLUMN `id_usuario` int(11) DEFAULT NULL COMMENT 'Cuenta con la que el docente entra a la aplicación';
ALTER TABLE `docente`
  ADD UNIQUE KEY `uq_docente_usuario` (`id_usuario`);
ALTER TABLE `docente`
  ADD CONSTRAINT `docente_ibfk_1` FOREIGN KEY (`id_usuario`) REFERENCES `usuario` (`id_usuario`)
  ON DELETE SET NULL ON UPDATE CASCADE;

-- 2) Enlaza automáticamente por correo, como funcionaba hasta ahora.
--    Solo cuando el correo pertenece a UN docente y a una cuenta con rol profesor.
UPDATE `docente` d
JOIN (SELECT LOWER(TRIM(correo)) AS correo FROM `docente`
      GROUP BY LOWER(TRIM(correo)) HAVING COUNT(*) = 1) unicos
  ON unicos.correo = LOWER(TRIM(d.correo))
JOIN `usuario` u
  ON LOWER(TRIM(u.correo)) = unicos.correo AND u.rol = 'profesor'
SET d.id_usuario = u.id_usuario
WHERE d.id_usuario IS NULL;

-- 3) Revisión. Lo que aparezca aquí se enlaza a mano desde el panel admin
--    (tabla docente → campo id_usuario).

-- Docentes sin cuenta ligada (no podrán ver sus grupos):
SELECT id_docente, cod_docente, nombre, correo FROM `docente` WHERE id_usuario IS NULL;

-- Cuentas de profesor que no están ligadas a ningún docente:
SELECT u.id_usuario, u.nombre, u.correo FROM `usuario` u
WHERE u.rol = 'profesor' AND NOT EXISTS (SELECT 1 FROM `docente` d WHERE d.id_usuario = u.id_usuario);
