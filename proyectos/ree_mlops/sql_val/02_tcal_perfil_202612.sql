-- === 02. REE 202612: T_CAL (MACRO DEL MES, CELDAS, LIMPIEZA Y CAMPOS LIBRES NULOS) ===
select
count(*) as n_filas,
count(distinct var_macro_01) as n_valores_macro,
min(var_macro_01) as var_macro_01_min,
max(var_macro_01) as var_macro_01_max,
sum(case when var_driver_01 = 'DEP' then 1 else 0 end) as n_dep,
sum(case when var_driver_01 = 'NO DEP' then 1 else 0 end) as n_nodep,
sum(case when var_driver_01 is null or var_driver_01 not in ('DEP', 'NO DEP') then 1 else 0 end) as n_celda_otra,
sum(case when flg_clean_01 = '0' then 1 else 0 end) as n_dirty,
sum(case when flg_clean_01 = '1' then 1 else 0 end) as n_clean,
sum(case when flg_clean_01 is null or flg_clean_01 not in ('0', '1') then 1 else 0 end) as n_limpieza_otra,
count(var_macro_02) + count(var_macro_03) + count(var_macro_04) + count(var_macro_05) + count(var_macro_06) + count(var_macro_07) + count(var_macro_08) + count(var_macro_09) + count(var_macro_10) + count(var_macro_11) + count(var_macro_12) as n_macro_libres_llenos,
count(var_driver_02) + count(var_driver_03) + count(var_driver_04) + count(var_driver_05) + count(var_driver_06) + count(var_driver_07) + count(var_driver_08) + count(var_driver_09) + count(var_driver_10) + count(var_driver_11) + count(var_driver_12) as n_driver_libres_llenos,
count(flg_clean_02) + count(flg_clean_03) + count(flg_clean_04) as n_limpieza_libres_llenos,
cast(min(ts_carga) as varchar) as ts_carga_min,
cast(max(ts_carga) as varchar) as ts_carga_max
from disc_model_owner.t_cal_cppibkren_rsk
where cast(p_codmes as varchar) = '202612'
