-- === 04. REE 202612: SCORE (NULOS, PISO Y TECHO, PUNTUACIONES, VERSION, MES Y EXTRAS VACIOS) ===
with s as (
  select
  try_cast(prob_modelo as double) as p,
  try_cast(prob_modelo_cal as double) as pv,
  try_cast(prob_modelo_cal_smacro as double) as ps,
  try_cast(prob_modelo_cal_freeze as double) as pz,
  try_cast(puntuacion as double) as sp,
  try_cast(puntuacion_cal as double) as sv,
  try_cast(puntuacion_cal_smacro as double) as ss,
  try_cast(puntuacion_cal_freeze as double) as sz,
  cod_version_modelo, cod_mes,
  coalesce(extra_01, '') || coalesce(extra_02, '') || coalesce(extra_03, '') || coalesce(extra_04, '') || coalesce(extra_05, '') as extras
  from disc_model_owner.scr_cppibkren_rsk
  where p_codmes = '202612'
)
select
count(*) as n_filas,
sum(case when p is null then 1 else 0 end) as n_pd_cruda_nula,
sum(case when pv is null then 1 else 0 end) as n_pd_viva_nula,
sum(case when ps is null then 1 else 0 end) as n_pd_smacro_nula,
sum(case when pz is null then 1 else 0 end) as n_pd_freeze_nula,
sum(case when pv < 0.0005 or pv > 0.9999 or ps < 0.0005 or ps > 0.9999 or pz < 0.0005 or pz > 0.9999 then 1 else 0 end) as n_fuera_piso_techo,
min(pv) as pd_viva_min, max(pv) as pd_viva_max,
min(pz) as pd_freeze_min, max(pz) as pd_freeze_max,
avg(p) as pd_cruda_media, avg(pv) as pd_viva_media, avg(ps) as pd_smacro_media, avg(pz) as pd_freeze_media,
sum(case when pz <= ps then 1 else 0 end) as n_freeze_no_sobre_smacro,
sum(case when sp <> round((1.0 - p) * 1000.0) then 1 else 0 end) as n_punt_cruda_distinta,
sum(case when sv <> round((1.0 - pv) * 1000.0) then 1 else 0 end) as n_punt_viva_distinta,
sum(case when ss <> round((1.0 - ps) * 1000.0) then 1 else 0 end) as n_punt_smacro_distinta,
sum(case when sz <> round((1.0 - pz) * 1000.0) then 1 else 0 end) as n_punt_freeze_distinta,
count(distinct cod_version_modelo) as n_versiones, max(cod_version_modelo) as version,
count(distinct cod_mes) as n_cod_mes, max(cod_mes) as cod_mes,
sum(case when extras <> '' then 1 else 0 end) as n_extras_llenos
from s
