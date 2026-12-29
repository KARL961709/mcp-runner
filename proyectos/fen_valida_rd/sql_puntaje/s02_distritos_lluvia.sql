-- s02 lluvia: distritos por puntaje, nivel por puntaje y nivel R, con el daño hasta 2023-24
SELECT ROUND(sd_lluvia_puntaje, 3) AS puntaje, CAST(sd_lluvia_nivel_por_puntaje AS integer) AS nivel_por_puntaje, CAST(sd_lluvia_r AS integer) AS r_lluvia, COUNT(*) AS distritos
FROM disc_model_owner.t_fen_modelo_x
WHERE corte = 'despues'
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3
