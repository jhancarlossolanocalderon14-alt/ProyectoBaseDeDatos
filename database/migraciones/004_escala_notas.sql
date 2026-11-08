-- Exige la escala de notas 0,0 a 5,0 en la tabla calificacion.
-- Para bases creadas antes de este cambio (uni_alert.sql ya lo incluye).
-- Requiere MariaDB 10.2+ o MySQL 8.0.16+ (versiones anteriores ignoran CHECK).
-- Nota: MySQL confirma cada ALTER TABLE al instante; si una sentencia falla,
-- corrige y vuelve a ejecutar desde esa línea.
USE `uni_alert`;

-- 1) Notas fuera de rango. Si aparece alguna, corrígela antes del paso 2
--    o el ALTER TABLE fallará.
SELECT id_calificacion, id_estudiante, id_grupo, corte_1, corte_2, corte_3
FROM calificacion
WHERE corte_1 NOT BETWEEN 0 AND 5 OR corte_2 NOT BETWEEN 0 AND 5 OR corte_3 NOT BETWEEN 0 AND 5;

-- 2) Restricciones (un NULL = corte sin nota sigue permitido).
ALTER TABLE `calificacion`
  ADD CONSTRAINT `chk_calificacion_corte_1` CHECK (`corte_1` BETWEEN 0 AND 5);
ALTER TABLE `calificacion`
  ADD CONSTRAINT `chk_calificacion_corte_2` CHECK (`corte_2` BETWEEN 0 AND 5);
ALTER TABLE `calificacion`
  ADD CONSTRAINT `chk_calificacion_corte_3` CHECK (`corte_3` BETWEEN 0 AND 5);

-- 3) Revisión de ceros falsos: el portal muestra 0.0 en cortes sin calificar, y antes
--    de este cambio la carga los guardaba. Grupos donde un corte está en 0 para todos
--    sus estudiantes (con al menos dos registros):
SELECT id_grupo, COUNT(*) AS estudiantes,
       SUM(corte_1 = 0) = COUNT(*) AS corte_1_todo_cero,
       SUM(corte_2 = 0) = COUNT(*) AS corte_2_todo_cero,
       SUM(corte_3 = 0) = COUNT(*) AS corte_3_todo_cero
FROM calificacion
GROUP BY id_grupo
HAVING COUNT(*) >= 2
   AND (SUM(corte_1 = 0) = COUNT(*) OR SUM(corte_2 = 0) = COUNT(*) OR SUM(corte_3 = 0) = COUNT(*));

-- Si confirmas que son ceros del portal (corte aún no calificado), déjalos vacíos.
-- Cambia el número de grupo y la columna, quita el "-- " y ejecuta:
-- UPDATE calificacion SET corte_2 = NULL WHERE id_grupo = 1 AND corte_2 = 0;
