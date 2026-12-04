-- === 05. REE 202612: PD DEL SCORE CONTRA LA CADENA V2-MEJOR (CUADRO 40) RECALCULADA EN SQL, POR CELDA Y LIMPIEZA ===
with s as (
  select concat(trim(cast(cod_tip_doc as varchar)), '|', trim(cast(key_value as varchar))) as llave,
  try_cast(prob_modelo as double) as p,
  try_cast(prob_modelo_cal as double) as pv,
  try_cast(prob_modelo_cal_smacro as double) as ps,
  try_cast(prob_modelo_cal_freeze as double) as pz,
  try_cast(fct_macro as double) as ftv,
  try_cast(fct_macro_freeze as double) as ftz
  from disc_model_owner.scr_cppibkren_rsk
  where p_codmes = '202612'
),
t as (
  select concat(trim(cast(cod_tip_doc as varchar)), '|', trim(cast(key_value as varchar))) as llave, var_driver_01, flg_clean_01, cast(var_macro_01 as double) as x
  from disc_model_owner.t_cal_cppibkren_rsk
  where cast(p_codmes as varchar) = '202612'
),
b as (
  select s.p, s.pv, s.ps, s.pz, s.ftv, s.ftz, t.var_driver_01, t.flg_clean_01,
  greatest(1e-9, least(1.0 - 1e-9, s.p)) as pr,
  case when t.var_driver_01 = 'DEP' then 0.018522899947145392 else 0.08724948250477216 end as dl,
  case when t.var_driver_01 = 'DEP' then sqrt(1.0 - 0.07986842812107112) else sqrt(1.0 - 0.070353861331742) end as sq,
  greatest(-0.0303843813162465, 0.0538554432 * (t.x - 2.102263845185468)) as ftv_esp
  from s
  left join t on t.llave = s.llave
),
c as (
  select b.*,
  greatest(1e-12, least(1.0 - 1e-12, 1.0 / (1.0 + exp(-(0.801034007594842 * ln(pr / (1.0 - pr)) - 2.1828446667249475))))) as pcal
  from b
),
d as (
  select c.*,
  greatest(0.0005, least(0.9999, normal_cdf(0.0, 1.0, (inverse_normal_cdf(0.0, 1.0, pcal) + dl + ftv_esp) / sq))) as pv_esp,
  greatest(0.0005, least(0.9999, normal_cdf(0.0, 1.0, (inverse_normal_cdf(0.0, 1.0, pcal) + dl) / sq))) as ps_esp,
  greatest(0.0005, least(0.9999, normal_cdf(0.0, 1.0, (inverse_normal_cdf(0.0, 1.0, pcal) + dl + ftz) / sq))) as pz_esp
  from c
)
select coalesce(var_driver_01, 'SIN CRUCE CON T_CAL') as celda, flg_clean_01 as limpieza,
count(*) as n,
avg(p) as pd_cruda, avg(pv) as pd_viva, avg(ps) as pd_smacro, avg(pz) as pd_freeze,
max(abs(ftv - ftv_esp)) as dif_max_ft_viva,
max(abs(pv - pv_esp)) as dif_max_pd_viva,
max(abs(ps - ps_esp)) as dif_max_pd_smacro,
max(abs(pz - pz_esp)) as dif_max_pd_freeze,
sum(case when abs(pv - pv_esp) > 1e-9 or abs(ps - ps_esp) > 1e-9 or abs(pz - pz_esp) > 1e-9 then 1 else 0 end) as n_dif_mayor_1e9
from d
group by 1, 2
order by 1, 2
