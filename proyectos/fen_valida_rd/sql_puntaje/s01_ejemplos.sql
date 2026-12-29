-- s01 ejemplos: del puntaje al nivel R en seis distritos, antes y después de marzo de 2024
SELECT ubigeo, corte,
       sd_lluvia_severidad AS ll_sev, sd_lluvia_recurrencia AS ll_rec, sd_lluvia_fragilidad AS ll_fra, sd_lluvia_exposicion AS ll_exp,
       sd_lluvia_puntaje AS ll_puntaje, CAST(sd_lluvia_nivel_por_puntaje AS integer) AS ll_nivel_por_puntaje, CAST(sd_lluvia_r AS integer) AS ll_r,
       sd_sequia_puntaje AS sq_puntaje, CAST(sd_sequia_r AS integer) AS sq_r, cmp_r_propuesta AS r_final
FROM disc_model_owner.t_fen_modelo_x
WHERE ubigeo IN ('150124', '150117', '200105', '130101', '040101', '080101')
ORDER BY ubigeo, corte
