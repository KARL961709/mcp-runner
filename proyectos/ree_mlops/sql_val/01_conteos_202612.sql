-- === 01. REE 202612: FILAS Y LLAVE UNICA EN DS, T_CAL, ENTRADA DEL JOB Y SCORE, Y CRUCE DEL SCORE CON LA T_CAL ===
with ds as (
  select concat(trim(cast(cod_tip_doc as varchar)), '|', trim(cast(key_value as varchar))) as llave, concat(trim(cast(cod_tip_doc as varchar)), '|', trim(cast(key_value as varchar)), '|', coalesce(trim(cast(cod_cli as varchar)), '')) as llave3
  from disc_model_owner.ds_cppibkren_rsk
  where cast(p_codmes as varchar) = '202612'
),
tc as (
  select concat(trim(cast(cod_tip_doc as varchar)), '|', trim(cast(key_value as varchar))) as llave, concat(trim(cast(cod_tip_doc as varchar)), '|', trim(cast(key_value as varchar)), '|', coalesce(trim(cast(cod_cli as varchar)), '')) as llave3
  from disc_model_owner.t_cal_cppibkren_rsk
  where cast(p_codmes as varchar) = '202612'
),
mi as (
  select concat(trim(cast(cod_tip_doc as varchar)), '|', trim(cast(key_value as varchar))) as llave, concat(trim(cast(cod_tip_doc as varchar)), '|', trim(cast(key_value as varchar)), '|', coalesce(trim(cast(cod_cli as varchar)), '')) as llave3
  from disc_model_owner.model_input_cppibkren_rsk
  where cast(cod_mes as varchar) = '202612'
),
sc as (
  select concat(trim(cast(cod_tip_doc as varchar)), '|', trim(cast(key_value as varchar))) as llave, concat(trim(cast(cod_tip_doc as varchar)), '|', trim(cast(key_value as varchar)), '|', coalesce(trim(cast(cod_cli as varchar)), '')) as llave3
  from disc_model_owner.scr_cppibkren_rsk
  where p_codmes = '202612'
),
cruce as (
  select count(*) as n_score, count(t.llave) as n_con_tcal
  from sc
  left join (select distinct llave from tc) t on t.llave = sc.llave
)
select '1 ds' as tabla, count(*) as n_filas, count(distinct llave3) as n_llave_completa, count(distinct llave) as n_tipdoc_keyvalue, cast(null as bigint) as n_score_con_tcal from ds
union all
select '2 t_cal', count(*), count(distinct llave3), count(distinct llave), cast(null as bigint) from tc
union all
select '3 entrada del job', count(*), count(distinct llave3), count(distinct llave), cast(null as bigint) from mi
union all
select '4 score', count(*), count(distinct llave3), count(distinct llave), (select n_con_tcal from cruce) from sc
order by 1
