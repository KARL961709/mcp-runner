-- s03 sequía: distritos por puntaje y nivel R, con el daño hasta 2023-24
SELECT ROUND(sd_sequia_puntaje, 3) AS puntaje, CAST(sd_sequia_r AS integer) AS r_sequia, COUNT(*) AS distritos
FROM disc_model_owner.t_fen_modelo_x
WHERE corte = 'despues'
GROUP BY 1, 2
ORDER BY 1, 2
