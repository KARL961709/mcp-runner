-- 01 control de disc_model_owner.t_mst_bcrp_rsk: estructura del origen, mto_cobre_ica_tm_f = ipc real hasta 202609 y proyeccion despues, porc_ipc vacio
with wrk_cop as (
  select cast(cod_mes as varchar) as cod_mes, mto_cobre_ica_tm_f as campo, porc_ipc, mto_idx_precios_ipc_hc3r as idx
  from disc_model_owner.t_mst_bcrp_rsk
),
wrk_ori as (
  select cast(cod_mes as varchar) as cod_mes, porc_ipc
  from e_perm_aws.t_mst_bcrp_rsk
  where porc_ipc is not null
),
wrk_12m as (
  select a.cod_mes, (exp(sum(ln(1.0 + b.campo / 100.0))) - 1.0) * 100.0 as v12, count(b.campo) as n12
  from wrk_cop a
  inner join wrk_cop b
    on b.cod_mes between date_format(date_add('month', -11, date_parse(a.cod_mes, '%Y%m')), '%Y%m') and a.cod_mes
  group by 1
),
wrk_col as (
  select table_schema, column_name, ordinal_position, data_type
  from information_schema.columns
  where table_name = 't_mst_bcrp_rsk' and table_schema in ('e_perm_aws', 'disc_model_owner')
)
select
  (select count(*) from wrk_col where table_schema = 'e_perm_aws') as n_columnas_origen,
  (select count(*) from wrk_col where table_schema = 'disc_model_owner') as n_columnas_copia,
  (select count(*) from wrk_col o left join wrk_col c on c.table_schema = 'disc_model_owner' and c.column_name = o.column_name
   where o.table_schema = 'e_perm_aws' and (c.column_name is null or c.ordinal_position <> o.ordinal_position or c.data_type <> o.data_type)) as n_columnas_distintas,
  (select count(*) from wrk_cop) as n_filas_copia,
  (select count(*) - count(distinct cod_mes) from wrk_cop) as n_meses_repetidos,
  (select count(*) from wrk_ori) as n_meses_origen_con_porc_ipc,
  (select count(*) from wrk_ori o left join wrk_cop c on c.cod_mes = o.cod_mes where c.cod_mes is null) as n_meses_faltantes,
  (select count(*) from wrk_ori o inner join wrk_cop c on c.cod_mes = o.cod_mes where c.campo is null or c.campo <> o.porc_ipc) as n_dif_campo,
  (select date_diff('month', date_parse(min(cod_mes), '%Y%m'), date_parse(max(cod_mes), '%Y%m')) + 1 - count(campo) from wrk_cop) as n_huecos,
  (select min(cod_mes) from wrk_cop where campo is not null) as primer_mes,
  (select max(cod_mes) from wrk_cop where campo is not null and cod_mes <= '202609') as ult_mes_real,
  (select count(campo) from wrk_cop where cod_mes > '202609') as n_meses_proyeccion,
  (select min(cod_mes) from wrk_cop where cod_mes > '202609' and campo is not null) as primer_mes_proyeccion,
  (select max(cod_mes) from wrk_cop where cod_mes > '202609' and campo is not null) as ult_mes_proyeccion,
  (select count(porc_ipc) + count(idx) from wrk_cop) as n_porc_ipc_o_indice_en_copia,
  (select avg(v12) from wrk_12m where cod_mes between '202607' and '202609' and n12 = 12) as ma3_202609,
  4.350538851561077E0 as ma3_cuadro40
