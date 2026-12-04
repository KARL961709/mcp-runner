-- === 03. REE 202612: MACRO VIVA (202612) Y CONGELADA (202609) SEGUN LA SERIE DE LA COPIA, LA T_CAL, LA ENTRADA DEL JOB Y EL SCORE ===
with ipc as (
  select cast(cod_mes as varchar) as cod_mes, mto_cobre_ica_tm_f as ipc_mes
  from disc_model_owner.t_mst_bcrp_rsk
  where mto_cobre_ica_tm_f is not null
),
meses as (
  select '202612' as cm, '1 viva' as tipo
  union all
  select '202609', '2 congelada'
),
yy as (
  select m.cm, u.k, (exp(sum(ln(1.0 + i.ipc_mes / 100.0))) - 1.0) * 100.0 as yy, count(i.ipc_mes) as n
  from meses m
  cross join unnest(array[0, 1, 2]) as u(k)
  inner join ipc i
    on i.cod_mes between date_format(date_add('month', -(u.k + 11), date_parse(m.cm, '%Y%m')), '%Y%m')
                     and date_format(date_add('month', -u.k, date_parse(m.cm, '%Y%m')), '%Y%m')
  group by 1, 2
),
ma3 as (
  select cm, avg(yy) as ma3, min(n) as n_meses_min, count(*) as n_ventanas
  from yy
  group by cm
),
tcal as (
  select cast(p_codmes as varchar) as cm, count(*) as n_tcal, count(distinct var_macro_01) as n_valores_tcal,
  min(cast(var_macro_01 as double)) as macro_tcal
  from disc_model_owner.t_cal_cppibkren_rsk
  where cast(p_codmes as varchar) in ('202609', '202612')
  group by 1
),
mi as (
  select count(*) as n_mi,
  count(distinct var_macro_01) as n_val_viva, min(cast(var_macro_01 as double)) as mi_viva,
  count(distinct var_macro_01_freeze) as n_val_frz, min(cast(var_macro_01_freeze as double)) as mi_frz,
  count(distinct cod_mes_freeze) as n_mes_frz, max(cast(cod_mes_freeze as varchar)) as mes_frz
  from disc_model_owner.model_input_cppibkren_rsk
  where cast(cod_mes as varchar) = '202612'
),
sc as (
  select count(*) as n_scr,
  count(distinct fct_macro) as n_ft, min(try_cast(fct_macro as double)) as ft_min, max(try_cast(fct_macro as double)) as ft_max,
  count(distinct fct_macro_freeze) as n_ftz, min(try_cast(fct_macro_freeze as double)) as ftz_min, max(try_cast(fct_macro_freeze as double)) as ftz_max,
  count(distinct cod_mes_freeze) as n_mes_frz, max(cod_mes_freeze) as mes_frz
  from disc_model_owner.scr_cppibkren_rsk
  where p_codmes = '202612'
)
select m.tipo, m.cm as mes,
a.n_ventanas, a.n_meses_min, a.ma3 as ma3_serie, round(a.ma3, 6) as ma3_6dec,
greatest(-0.0303843813162465, 0.0538554432 * (round(a.ma3, 6) - 2.102263845185468)) as ft_esperado,
t.n_tcal, t.n_valores_tcal, t.macro_tcal,
mi.n_mi, case when m.tipo = '1 viva' then mi.n_val_viva else mi.n_val_frz end as n_valores_entrada,
case when m.tipo = '1 viva' then mi.mi_viva else mi.mi_frz end as macro_entrada_job,
mi.mes_frz as cod_mes_freeze_entrada,
sc.n_scr, case when m.tipo = '1 viva' then sc.n_ft else sc.n_ftz end as n_ft_score,
case when m.tipo = '1 viva' then sc.ft_min else sc.ftz_min end as ft_score_min,
case when m.tipo = '1 viva' then sc.ft_max else sc.ftz_max end as ft_score_max,
sc.n_mes_frz as n_cod_mes_freeze_score, sc.mes_frz as cod_mes_freeze_score
from meses m
left join ma3 a on a.cm = m.cm
left join tcal t on t.cm = m.cm
cross join mi
cross join sc
order by 1
