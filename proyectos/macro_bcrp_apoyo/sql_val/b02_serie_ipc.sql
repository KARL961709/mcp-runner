-- 02 serie ipc de e_perm_aws.t_mst_bcrp_rsk desde 202501: porc_ipc frente a la variacion del indice
with wrk_bcrp as (
  select cast(cod_mes as varchar) as cod_mes,
  count(*) as n_filas,
  count(distinct cast(porc_ipc as double)) as n_valores,
  max(cast(porc_ipc as double)) as porc_ipc,
  max(cast(mto_idx_precios_ipc_hc3r as double)) as idx_ipc
  from e_perm_aws.t_mst_bcrp_rsk
  where cast(cod_mes as varchar) between '202401' and '202912'
  group by 1
)
select a.cod_mes, a.n_filas, a.n_valores, a.porc_ipc, a.idx_ipc,
(a.idx_ipc / p.idx_ipc - 1.0) * 100.0 as var_m_indice,
a.porc_ipc - (a.idx_ipc / p.idx_ipc - 1.0) * 100.0 as dif_m,
(a.idx_ipc / q.idx_ipc - 1.0) * 100.0 as var_12m_indice
from wrk_bcrp a
left join wrk_bcrp p on p.cod_mes = date_format(date_add('month', -1, date_parse(a.cod_mes, '%Y%m')), '%Y%m')
left join wrk_bcrp q on q.cod_mes = date_format(date_add('month', -12, date_parse(a.cod_mes, '%Y%m')), '%Y%m')
where a.cod_mes >= '202501'
order by a.cod_mes
