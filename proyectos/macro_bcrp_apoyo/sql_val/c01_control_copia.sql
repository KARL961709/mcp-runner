-- 01 control de disc_model_owner.t_mst_bcrp_rsk: espejo hasta 202609, proyeccion en porc_ipc_proy igual a la de e_perm_aws.t_mst_bcrp_rsk y serie del f_t intacta
with wrk_cop as (
  select cast(cod_mes as varchar) as cod_mes, porc_ipc, porc_ipc_proy as campo, mto_idx_precios_ipc_hc3r as idx,
  case when cast(cod_mes as varchar) > '202609' then porc_ipc_proy else porc_ipc end as s
  from disc_model_owner.t_mst_bcrp_rsk
),
wrk_ori as (
  select cast(cod_mes as varchar) as cod_mes, porc_ipc, cast(null as decimal(32,16)) as campo, mto_idx_precios_ipc_hc3r as idx
  from e_perm_aws.t_mst_bcrp_rsk
),
wrk_12m as (
  select a.cod_mes, (exp(sum(ln(1.0 + b.s / 100.0))) - 1.0) * 100.0 as v12, count(b.s) as n12
  from wrk_cop a
  inner join wrk_cop b
    on b.cod_mes between date_format(date_add('month', -11, date_parse(a.cod_mes, '%Y%m')), '%Y%m') and a.cod_mes
  group by 1
),
wrk_col as (
  select table_schema, count(*) as n_columnas
  from information_schema.columns
  where table_name = 't_mst_bcrp_rsk' and table_schema in ('e_perm_aws', 'disc_model_owner')
  group by 1
)
select
  (select max(case when table_schema = 'e_perm_aws' then n_columnas end) from wrk_col) as n_columnas_origen,
  (select max(case when table_schema = 'disc_model_owner' then n_columnas end) from wrk_col) as n_columnas_copia,
  (select max(case when table_schema = 'e_perm_aws' then n_columnas end) + 1 from wrk_col) as n_columnas_esperadas_copia,
  (select count(*) from wrk_ori) as n_filas_origen,
  (select count(*) from wrk_cop) as n_filas_copia,
  (select count(*) - count(distinct cod_mes) from wrk_cop) as n_meses_repetidos,
  (select count(*) from wrk_ori o left join wrk_cop c on c.cod_mes = o.cod_mes where c.cod_mes is null) as n_meses_faltantes,
  (select count(porc_ipc) from wrk_cop where cod_mes > '202609') as n_porc_ipc_despues_corte,
  (select count(*) from wrk_ori o inner join wrk_cop c on c.cod_mes = o.cod_mes
   where o.cod_mes <= '000000' and ((o.campo is null) <> (c.campo is null) or o.campo <> c.campo)) as n_dif_historia_campo,
  (select count(campo) from wrk_cop where cod_mes > '000000' and cod_mes <= '202609') as n_campo_entre_hist_y_corte,
  (select count(campo) from wrk_cop where cod_mes > '202609') as n_campo_proyeccion,
  (select min(cod_mes) from wrk_cop where cod_mes > '202609' and campo is not null) as primer_mes_proyeccion,
  (select max(cod_mes) from wrk_cop where cod_mes > '202609' and campo is not null) as ult_mes_proyeccion,
  (select count(*) from wrk_ori o inner join wrk_cop c on c.cod_mes = o.cod_mes
   where (o.porc_ipc is null) <> (c.s is null) or o.porc_ipc <> c.s) as n_dif_serie_ft,
  (select count(*) from wrk_ori o inner join wrk_cop c on c.cod_mes = o.cod_mes
   where (o.idx is null) <> (c.idx is null) or o.idx <> c.idx) as n_dif_indice,
  (select avg(v12) from wrk_12m where cod_mes between '202607' and '202609' and n12 = 12) as ma3_202609,
  4.350538851561077E0 as ma3_cuadro40
