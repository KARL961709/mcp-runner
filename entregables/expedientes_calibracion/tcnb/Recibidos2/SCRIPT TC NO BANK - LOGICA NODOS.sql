
--###################################################################################################
-- Titulo: ANALISIS NODOS DE OFERTA TC NO BANK
-- 
-- Partes: 
--         1. CONSTRUCCION POBLACION ALTAS TC NO BANK - RD
--         2. CONSTRUCCION VARIABLES PARA NODOS (LINEA 3000)


--###################################################################################################





--###################################################################################################
-----------------------------------------------------------------------------------------------------------------------------
----------- 1. RECONTRUCCION UNIVERSO ALTAS TC NO BANK - LOGICA MALOS, BUENOS , RD
-----------------------------------------------------------------------------------------------------------------------------
--###################################################################################################

-----------------------------------------------------------------------------------------------------------------------------
----------- VENTAS TC IBK ------------------------------------------------------------
-----------------------------------------------------------------------------------------------------------------------------


--EJECUTAR EN ORACLE PLSQL
DROP TABLE T_EDC_SD_COSECHAS_TCn PURGE;
CREATE TABLE T_EDC_SD_COSECHAS_TCn COMPRESS AS
WITH TEMP_0 AS (
SELECT CODMES, TO_CHAR(ADD_MONTHS(TO_DATE(CODMES,'YYYYMM'),-1),'YYYYMM') CODMES_M1,                               
producto,                                
sub_producto,                           
sub_producto_pp,  
a.tipdoc,    
--trim(a.coddoc)coddoc,
--cif_key,  
--c.codclientesbs codsbs,
key_value,                           
pilotos, 
tipo_estrategia, 
grupo_estrategia,
marca_banc_,
flg_gl,                           
exposicion,                     
--flg_swap,                      
--flg_cima,                    
flg_mora,                  
unicos,                        
marca_pd60_3,                  
marca_pd60_6,
marca_pd60_9,
marca_pd60_12, 
n_0_m6,
n_0_m12,
flg_malo30_3m_vc,
flg_malo60_6m_vc,
flg_malo60_9m_vc, 
flg_malo60_12m_vc,
cns_realizado_m6,
cns_realizado_m12,
gasto_12,            
saldo_prom_12,           
row_number() over (partition by codmes, sub_producto, a.coddoc, a.tipdoc order by exposicion) orden
FROM T_EDC_AR_MAE_DATALAB_VIA A
LEFT JOIN T_EDC_MO_ENCRIP_NRO_DOC B ON TRIM(A.CODDOC) = TRIM(B.NRO_DOC)
LEFT JOIN (select coddoc, tipdoc, codclientesbs from BDS.LCL_MAEPERSONA) C ON TRIM(A.CODDOC) = TRIM(C.CODDOC) AND A.TIPDOC = C.TIPDOC
WHERE A.SUB_PRODUCTO IN ('ALTAS') AND
A.CODMES >= 202301
) SELECT * FROM TEMP_0 WHERE ORDEN = 1

select * from T_EDC_AR_MAE_DATALAB_VIA;


--Validacion duplicidad
select codmes, coddoc, tipdoc, count(*)
from T_EDC_SD_COSECHAS_TCn
group by codmes, coddoc, tipdoc
having count(*)>1


--EXPORTACION A AWS
--EJECUTAR EN DBEAVER
CREATE TABLE aws_dlab_rsk_bp.datalab_risk_people_banking.t_edc_sd_vtaibktc_analisis_nb as
SELECT *
FROM oracle_exadata_dwhcyg.dwhcyg.T_EDC_SD_COSECHAS_TCn



-----------------------------------------------------------------------------------------------------------------------------
----------- VENTAS TC NO IBK ------------------------------------------------------------
-----------------------------------------------------------------------------------------------------------------------------

--EJECUTAR EN REDSHIFT
drop table datalab_risk_people_banking.bi.t_edc_sd_vtanoibktc_analisis_nb;
create table datalab_risk_people_banking.bi.t_edc_sd_vtanoibktc_analisis_nb as 
with temp_0 as (
select codmes, codempresa, codsbs, monto linea
--select *
from datalab_replication_pm_shared.process.t_rsk_rcc_tc_desembolsos a 
where 
codempresa not in ('00002') and
codmes >= '202301'
),
temp_1 as (
select a.*, 

case when b.codsbs is not null then b.key_value
     when c.codsbs is not null then c.key_value
end key_value,
case when b.codsbs is not null then b.tipdoc
     when c.codsbs is not null then c.tipdoc
end tipdoc

from temp_0 a
left join awsdatacatalog.datalab_risk_people_banking.t_edc_sd_mae_rcc b on a.codsbs = b.codsbs and b.tippersona = '1'
left join awsdatacatalog.datalab_risk_people_banking.t_edc_sd_mae_rcc_v2 c on a.codsbs = c.codsbs and c.tippersona = '1'
),
temp_2 as (
select distinct a.*, cast(cast(tipdoc as int)as varchar(10))||'-'||key_value subject_id

from temp_1 a
) select * from temp_2 

--Validacion duplicidad
select codmes, codempresa, key_value, tipdoc, count(*)
from datalab_risk_people_banking.bi.t_edc_sd_vtanoibktc_analisis_nb where key_value is not null 
group by codmes, codempresa, key_value, tipdoc
having count(*) > 1



-----------------------------------------------------------------------------------------------------------------------------
----------- CONSOLIDADO VENTAS TC IBK + NO IBK ------------------------------------------------------------
-----------------------------------------------------------------------------------------------------------------------------

--EJECUTAR EN REDSHIFT
drop table datalab_risk_people_banking.bi.t_edc_sd_vtatc_analisis_nb;
create table datalab_risk_people_banking.bi.t_edc_sd_vtatc_analisis_nb as
select codmes, '00002' codempresa, key_value, codsbs, cast(tipdoc as int)tipdoc, exposicion linea, sub_producto, pilotos, grupo_estrategia, n_0_m6, n_0_m12, marca_pd60_6, marca_pd60_12 from awsdatacatalog.datalab_risk_people_banking.t_edc_sd_vtaibktc_analisis_nb where key_value is not null
union all
select codmes, codempresa, key_value, codsbs, cast(tipdoc as int)tipdoc, linea, 'ALTAS' sub_producto, '' pilotos, '' grupo_estrategia,0 n_0_m6,0 n_0_m12,0 marca_pd60_6,0 marca_pd60_12 from datalab_risk_people_banking.bi.t_edc_sd_vtanoibktc_analisis_nb where key_value is not null



--Validacion duplicidad
select codmes, codempresa, key_value, tipdoc, count(*)
from datalab_risk_people_banking.bi.t_edc_sd_vtatc_analisis_nb
group by codmes, codempresa, key_value, tipdoc
having count(*) > 1


--EJECUTAR EN REDSHIFT
-- d_perm_aws.t_b39004_scr_mvpnbank_rsk_ds_scr_cal ------> TABLA DE SCORE VC NO BANK V2
drop table datalab_risk_people_banking.bi.t_edc_sd_vtatc_analisis_nb_;
create table datalab_risk_people_banking.bi.t_edc_sd_vtatc_analisis_nb_ as
select distinct a.*,

case when e.key_value is not null then 1 else 0 end flg_banc_s1,
case when f.key_value is not null then 0 else 1 end flg_banc_s2

from datalab_risk_people_banking.bi.t_edc_sd_vtatc_analisis_nb a
left join ( select * from awsdatacatalog.e_perm_aws.t_rsk_maestro_score c where cod_modelo = 30) e on a.codmes = e.periodo and a.key_value = e.key_value and a.tipdoc = e.tipdoc
left join ( select * from awsdatacatalog.d_perm_aws.t_b39004_scr_mvpnbank_rsk_ds_scr_cal ) f on a.codmes = f.codmes and a.key_value = f.key_value and a.tipdoc = f.cod_tip_doc



--Validacion duplicidad
select codmes, codempresa, key_value, tipdoc, count(*)
from datalab_risk_people_banking.bi.t_edc_sd_vtatc_analisis_nb_
group by codmes, codempresa, key_value, tipdoc
having count(*) > 1


----------------------------------------------DESDE AQUI------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------------------------


--EJECUTAR EN REDSHIFT
--Filtro altas no bank segun modelo VC NO BANK V2
drop table datalab_risk_people_banking.bi.T_EDC_SD_univ_altas_tc_nobank
create table datalab_risk_people_banking.bi.T_EDC_SD_univ_altas_tc_nobank as
SELECT codmes, tipdoc tip_doc, key_value, codsbs, codempresa, linea as linea_alta
FROM datalab_risk_people_banking.bi.t_edc_sd_vtatc_analisis_nb_ 
WHERE tipdoc='1' and flg_banc_s2 = 0

--EJECUTAR EN REDSHIFT
--EXPORTACION A ATHENA AWS
UNLOAD ('
select
codmes, 
cast(tip_doc as int)tip_doc,
key_value,
codsbs,
codempresa,
cast(linea_alta as int)linea_alta

from datalab_risk_people_banking.bi.T_EDC_SD_univ_altas_tc_nobank')
TO 's3://interbank-datalake-us-east-1-679427390819-datalab/datalab_risk_people_banking/T_EDC_SD_univ_altas_tc_nobank/'
IAM_ROLE 'arn:aws:iam::679427390819:role/ibk-redshiaft-iam-idp-Role'
PARQUET
PARTITION BY (codmes);



--EJECUTAR EN ATHENA AWS
CREATE EXTERNAL TABLE datalab_risk_people_banking.T_EDC_SD_univ_altas_tc_nobank (
tip_doc int,
key_value string,
codsbs string,
codempresa string,
linea_alta int

)
PARTITIONED BY ( 
  codmes string
)
STORED AS PARQUET
LOCATION
  's3://interbank-datalake-us-east-1-679427390819-datalab/datalab_risk_people_banking/T_EDC_SD_univ_altas_tc_nobank/'
TBLPROPERTIES ("parquet.compress"="SNAPPY");

MSCK REPAIR TABLE datalab_risk_people_banking.T_EDC_SD_univ_altas_tc_nobank_; 

select * from datalab_risk_people_banking.T_EDC_SD_univ_altas_tc_nobank_ limit 10




--Ejecutado en ATHENA AWS
create table datalab_risk_people_banking.T_EDC_SD_univ_altas_tc_nobank as
select
codmes,
cast(tip_doc as varchar(10))tip_doc,
key_value,
codsbs,
codempresa,
linea_alta
from datalab_risk_people_banking.T_EDC_SD_univ_altas_tc_nobank_



drop table T_EDC_SD_tmp_t_mst_ctarcc_rsk
create table T_EDC_SD_tmp_t_mst_ctarcc_rsk as
with ranked as (
    select 
        tip_doc,
        key_value,
        sbs_value,
        fch_creacion,
        row_number() over (partition by tip_doc, key_value order by fch_creacion desc) as rn
    from e_perm_aws.t_mst_ctarcc_rsk
)
select tip_doc, key_value, sbs_value
from ranked
where rn = 1;


-- agregamos sbs_value
drop table T_EDC_SD_tmp_altas_tc_rcc
create table T_EDC_SD_tmp_altas_tc_rcc as
select a.*, b.sbs_value
from T_EDC_SD_univ_altas_tc_nobank a -- <-- universo alta NoBank
left join T_EDC_SD_tmp_t_mst_ctarcc_rsk b
    on a.tip_doc=b.tip_doc and a.key_value=b.key_value
    

--VALIDACION DUPLICIDAD
select codmes, key_value, codempresa, tip_doc, count(*) as n
from T_EDC_SD_tmp_altas_tc_rcc
group by codmes, key_value, codempresa, tip_doc
having count(*) > 1


--------------------------------------------------------------------------------------------------------------------------

-----------------------------
-- TABLA RCC | D.MORA 
-----------------------------

drop table T_EDC_SD_tmp_rcc_dm
create table T_EDC_SD_tmp_rcc_dm as
select a.codmes ,a.key_value ,a.tip_doc ,a.cod_instit_financiera
,max(case when ( ( substr(cod_cuenta_rcc,4,7) = '1030201' or substr(cod_cuenta_rcc,4,7) = '5030201' or substr(cod_cuenta_rcc,4,7) = '6030201' or
    substr(cod_cuenta_rcc,4,7) = '1030202' or substr(cod_cuenta_rcc,4,7) = '5030202' or substr(cod_cuenta_rcc,4,7) = '6030202' or substr(cod_cuenta_rcc,4,7) = '1030209' or
    substr(cod_cuenta_rcc,4,7) = '5030209' or substr(cod_cuenta_rcc,4,7) = '6030209' or substr(cod_cuenta_rcc,4,5) = '10304' or substr(cod_cuenta_rcc,4,5) = '40304' or
    substr(cod_cuenta_rcc,4,5) = '50304' or substr(cod_cuenta_rcc,4,5) = '60304' or substr(cod_cuenta_rcc,4,5) = '40302' or substr(cod_cuenta_rcc,4,7) = '5031902' or
    substr(cod_cuenta_rcc,4,7) = '6030209' or substr(cod_cuenta_rcc,4,7) = '1030203' or substr(cod_cuenta_rcc,4,7) = '5030203' or substr(cod_cuenta_rcc,4,7) = '6030203' or
    substr(cod_cuenta_rcc,4,7) = '1030613' or substr(cod_cuenta_rcc,4,7) = '4030613' or substr(cod_cuenta_rcc,4,7) = '5030613' or substr(cod_cuenta_rcc,4,7) = '6030613' or
    substr(cod_cuenta_rcc,4,5) = '10308' or substr(cod_cuenta_rcc,4,5) = '40308' or substr(cod_cuenta_rcc,4,5) = '50308' or substr(cod_cuenta_rcc,4,5) = '60308' or
    substr(cod_cuenta_rcc,4,7) = '5031908' or substr(cod_cuenta_rcc,4,7) = '6031908' or substr(cod_cuenta_rcc,4,7) = '5031998' or substr(cod_cuenta_rcc,4,7) = '6031998' )
    and a.tipo_credito in ('11','12')
    and substr(cod_cuenta_rcc,1,2) = '14'
    )
    or ( substr(cod_cuenta_rcc,1,2) = '81' and substr(cod_cuenta_rcc,4,3)='923') then a.condicion 
    else null end) as dm_tc
, sum(case when ( ( substr(cod_cuenta_rcc,4,7) = '1030201' or substr(cod_cuenta_rcc,4,7) = '5030201' or substr(cod_cuenta_rcc,4,7) = '6030201' or
    substr(cod_cuenta_rcc,4,7) = '1030202' or substr(cod_cuenta_rcc,4,7) = '5030202' or substr(cod_cuenta_rcc,4,7) = '6030202' or substr(cod_cuenta_rcc,4,7) = '1030209' or
    substr(cod_cuenta_rcc,4,7) = '5030209' or substr(cod_cuenta_rcc,4,7) = '6030209' or substr(cod_cuenta_rcc,4,5) = '10304' or substr(cod_cuenta_rcc,4,5) = '40304' or
    substr(cod_cuenta_rcc,4,5) = '50304' or substr(cod_cuenta_rcc,4,5) = '60304' or substr(cod_cuenta_rcc,4,5) = '40302' or substr(cod_cuenta_rcc,4,7) = '5031902' or
    substr(cod_cuenta_rcc,4,7) = '6030209' or substr(cod_cuenta_rcc,4,7) = '1030203' or substr(cod_cuenta_rcc,4,7) = '5030203' or substr(cod_cuenta_rcc,4,7) = '6030203' or
    substr(cod_cuenta_rcc,4,7) = '1030613' or substr(cod_cuenta_rcc,4,7) = '4030613' or substr(cod_cuenta_rcc,4,7) = '5030613' or substr(cod_cuenta_rcc,4,7) = '6030613' or
    substr(cod_cuenta_rcc,4,5) = '10308' or substr(cod_cuenta_rcc,4,5) = '40308' or substr(cod_cuenta_rcc,4,5) = '50308' or substr(cod_cuenta_rcc,4,5) = '60308' or
    substr(cod_cuenta_rcc,4,7) = '5031908' or substr(cod_cuenta_rcc,4,7) = '6031908' or substr(cod_cuenta_rcc,4,7) = '5031998' or substr(cod_cuenta_rcc,4,7) = '6031998' )
    and a.tipo_credito in ('11','12')
    and substr(cod_cuenta_rcc,1,2) = '14'
    )
    or ( substr(cod_cuenta_rcc,1,2) = '81' and substr(cod_cuenta_rcc,4,3)='923') then a.saldo 
    else null 
    end) as saldo_tc, 
    a.codmes as p_codmes
from e_perm_aws.t_fact_report_rcc_rsk a
inner join T_EDC_SD_tmp_altas_tc_rcc c
    on a.tip_doc=c.tip_doc and a.key_value=c.key_value 
group by a.codmes, a.key_value, a.tip_doc, a.cod_instit_financiera


-- Agregamos DM
drop table T_EDC_SD_tmp_rcc_dm_hist;
create table T_EDC_SD_tmp_rcc_dm_hist as
select a.codmes ,a.key_value ,a.tip_doc ,a.codempresa as cod_instit_financiera,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+0' month,'%Y%m')) =  b.codmes then dm_tc else null end) as dm_tc_0m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) =  b.codmes then dm_tc else null end) as dm_tc_1m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+2' month,'%Y%m')) =  b.codmes then dm_tc else null end) as dm_tc_2m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+3' month,'%Y%m')) =  b.codmes then dm_tc else null end) as dm_tc_3m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+4' month,'%Y%m')) =  b.codmes then dm_tc else null end) as dm_tc_4m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+5' month,'%Y%m')) =  b.codmes then dm_tc else null end) as dm_tc_5m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+6' month,'%Y%m')) =  b.codmes then dm_tc else null end) as dm_tc_6m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+7' month,'%Y%m')) =  b.codmes then dm_tc else null end) as dm_tc_7m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+8' month,'%Y%m')) =  b.codmes then dm_tc else null end) as dm_tc_8m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+9' month,'%Y%m')) =  b.codmes then dm_tc else null end) as dm_tc_9m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+10' month,'%Y%m')) = b.codmes then dm_tc else null end) as dm_tc_10m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+11' month,'%Y%m')) = b.codmes then dm_tc else null end) as dm_tc_11m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+12' month,'%Y%m')) = b.codmes then dm_tc else null end) as dm_tc_12m,

    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
    then dm_tc else null end)as max_dm_tc_1m,

    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+2' month,'%Y%m'))
    then dm_tc else null end)as max_dm_tc_2m,
    
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+3' month,'%Y%m'))
    then dm_tc else null end)as max_dm_tc_3m,
    
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+4' month,'%Y%m'))
    then dm_tc else null end) as max_dm_tc_4m,

    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+5' month,'%Y%m'))
    then dm_tc else null end) as max_dm_tc_5m,
    
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+6' month,'%Y%m'))
    then dm_tc else null end) as max_dm_tc_6m,

    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+7' month,'%Y%m'))
    then dm_tc else null end) as max_dm_tc_7m,

    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+8' month,'%Y%m'))
    then dm_tc else null end) as max_dm_tc_8m,
    
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+9' month,'%Y%m'))
    then dm_tc else null end) as max_dm_tc_9m,

    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+10' month,'%Y%m'))
    then dm_tc else null end) as max_dm_tc_10m,

    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+11' month,'%Y%m'))
    then dm_tc else null end) as max_dm_tc_11m,

    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+12' month,'%Y%m'))
    then dm_tc else null end) as max_dm_tc_12m,
    
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+0' month,'%Y%m')) = b.codmes  then saldo_tc else null end) as saldo_tc_0m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) = b.codmes  then saldo_tc else null end) as saldo_tc_1m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+2' month,'%Y%m')) = b.codmes  then saldo_tc else null end) as saldo_tc_2m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+3' month,'%Y%m')) = b.codmes  then saldo_tc else null end) as saldo_tc_3m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+4' month,'%Y%m')) = b.codmes  then saldo_tc else null end) as saldo_tc_4m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+5' month,'%Y%m')) = b.codmes  then saldo_tc else null end) as saldo_tc_5m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+6' month,'%Y%m')) = b.codmes  then saldo_tc else null end) as saldo_tc_6m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+7' month,'%Y%m')) = b.codmes  then saldo_tc else null end) as saldo_tc_7m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+8' month,'%Y%m')) = b.codmes  then saldo_tc else null end) as saldo_tc_8m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+9' month,'%Y%m')) = b.codmes  then saldo_tc else null end) as saldo_tc_9m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+10' month,'%Y%m')) = b.codmes then saldo_tc else null end) as saldo_tc_10m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+11' month,'%Y%m')) = b.codmes then saldo_tc else null end) as saldo_tc_11m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+12' month,'%Y%m')) = b.codmes then saldo_tc else null end) as saldo_tc_12m

from T_EDC_SD_tmp_altas_tc_rcc a
left join T_EDC_SD_tmp_rcc_dm b
    on a.key_value=b.key_value and a.tip_doc=b.tip_doc and cast(rtrim(ltrim(a.codempresa)) as int) = cast(rtrim(ltrim(b.cod_instit_financiera)) as int)
group by a.codmes, a.key_value, a.tip_doc, a.codempresa -- cod_instit_financiera

--------------------------------------------------------------------------------------------------------------------------


-- control duplicados 
select codmes, key_value, cod_instit_financiera, count(*) as n
from T_EDC_SD_tmp_rcc_dm_hist where tip_doc='1'
group by codmes, key_value, cod_instit_financiera
having count(*) > 1
--------------------------------------------------------------------------------------------------------------------------

-- PRE TARGET | INDETERMINADOS + INSUFICIENTES
----------------------------------------------------

drop table T_EDC_SD_tmp_pretarget_entidad
create table T_EDC_SD_tmp_pretarget_entidad as
select
    a.*
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end) + (case when saldo_tc_3m is null then 1 else 0 end) +
        (case when saldo_tc_4m is null then 1 else 0 end) + (case when saldo_tc_5m is null then 1 else 0 end) + (case when saldo_tc_6m is null then 1 else 0 end) +
        (case when saldo_tc_7m is null then 1 else 0 end) + (case when saldo_tc_8m is null then 1 else 0 end) + (case when saldo_tc_9m is null then 1 else 0 end) +
        (case when saldo_tc_10m is null then 1 else 0 end) + (case when saldo_tc_11m is null then 1 else 0 end) + (case when saldo_tc_12m is null then 1 else 0 end)),0)
        as missing_12
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end) + (case when saldo_tc_3m is null then 1 else 0 end) +
        (case when saldo_tc_4m is null then 1 else 0 end) + (case when saldo_tc_5m is null then 1 else 0 end) + (case when saldo_tc_6m is null then 1 else 0 end) +
        (case when saldo_tc_7m is null then 1 else 0 end) + (case when saldo_tc_8m is null then 1 else 0 end) + (case when saldo_tc_9m is null then 1 else 0 end) +
        (case when saldo_tc_10m is null then 1 else 0 end) + (case when saldo_tc_11m is null then 1 else 0 end)),0)
        as missing_11
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end) + (case when saldo_tc_3m is null then 1 else 0 end) +
        (case when saldo_tc_4m is null then 1 else 0 end) + (case when saldo_tc_5m is null then 1 else 0 end) + (case when saldo_tc_6m is null then 1 else 0 end) +
        (case when saldo_tc_7m is null then 1 else 0 end) + (case when saldo_tc_8m is null then 1 else 0 end) + (case when saldo_tc_9m is null then 1 else 0 end) +
        (case when saldo_tc_10m is null then 1 else 0 end)),0)
        as missing_10  
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end) + (case when saldo_tc_3m is null then 1 else 0 end) +
        (case when saldo_tc_4m is null then 1 else 0 end) + (case when saldo_tc_5m is null then 1 else 0 end) + (case when saldo_tc_6m is null then 1 else 0 end) +
        (case when saldo_tc_7m is null then 1 else 0 end) + (case when saldo_tc_8m is null then 1 else 0 end) + (case when saldo_tc_9m is null then 1 else 0 end)),0)
        as missing_9
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end) + (case when saldo_tc_3m is null then 1 else 0 end) +
        (case when saldo_tc_4m is null then 1 else 0 end) + (case when saldo_tc_5m is null then 1 else 0 end) + (case when saldo_tc_6m is null then 1 else 0 end) +
        (case when saldo_tc_7m is null then 1 else 0 end) + (case when saldo_tc_8m is null then 1 else 0 end)),0)
        as missing_8
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end) + (case when saldo_tc_3m is null then 1 else 0 end) +
        (case when saldo_tc_4m is null then 1 else 0 end) + (case when saldo_tc_5m is null then 1 else 0 end) + (case when saldo_tc_6m is null then 1 else 0 end) +
        (case when saldo_tc_7m is null then 1 else 0 end)),0)
        as missing_7
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end) + (case when saldo_tc_3m is null then 1 else 0 end) +
        (case when saldo_tc_4m is null then 1 else 0 end) + (case when saldo_tc_5m is null then 1 else 0 end) + (case when saldo_tc_6m is null then 1 else 0 end)),0)
        as missing_6
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end) + (case when saldo_tc_3m is null then 1 else 0 end) +
        (case when saldo_tc_4m is null then 1 else 0 end) + (case when saldo_tc_5m is null then 1 else 0 end)),0)
        as missing_5
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end) + (case when saldo_tc_3m is null then 1 else 0 end) +
        (case when saldo_tc_4m is null then 1 else 0 end)),0)
        as missing_4
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end) + (case when saldo_tc_3m is null then 1 else 0 end)),0)
        as missing_3
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end) + (case when saldo_tc_2m is null then 1 else 0 end)),0)
        as missing_2
    ,coalesce((
        (case when saldo_tc_1m is null then 1 else 0 end)),0)
        as missing_1
    
    -- D.Mora Maximos
    ,case when max_dm_tc_12m > 60 then 1 else 0 end as tm60_12
    ,case when max_dm_tc_11m > 60 then 1 else 0 end as tm60_11
    ,case when max_dm_tc_10m > 60 then 1 else 0 end as tm60_10
    ,case when max_dm_tc_9m > 60 then 1 else 0 end as tm60_9
    ,case when max_dm_tc_8m > 60 then 1 else 0 end as tm60_8
    ,case when max_dm_tc_7m > 60 then 1 else 0 end as tm60_7
    ,case when max_dm_tc_6m > 60 then 1 else 0 end as tm60_6
    ,case when max_dm_tc_5m > 60 then 1 else 0 end as tm60_5
    ,case when max_dm_tc_4m > 60 then 1 else 0 end as tm60_4
    ,case when max_dm_tc_3m > 60 then 1 else 0 end as tm60_3
    ,case when max_dm_tc_2m > 60 then 1 else 0 end as tm60_2
    ,case when max_dm_tc_1m > 60 then 1 else 0 end as tm60_1
    
    -- Indeterminados
    ,case when max_dm_tc_12m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_12
    ,case when max_dm_tc_11m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_11
    ,case when max_dm_tc_10m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_10
    ,case when max_dm_tc_9m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_9
    ,case when max_dm_tc_8m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_8
    ,case when max_dm_tc_7m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_7
    ,case when max_dm_tc_6m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_6
    ,case when max_dm_tc_5m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_5
    ,case when max_dm_tc_4m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_4
    ,case when max_dm_tc_3m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_3
    ,case when max_dm_tc_2m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_2
    ,case when max_dm_tc_1m between 9 and 60 then 1 else 0 end as cc_indeterminado_60_1

from T_EDC_SD_tmp_rcc_dm_hist a



---> CRITERIOS: Uncashed, Insuficiente, Indeterminado
-- Creamos Target Categórico + Target (Tasa Malos)
drop table T_EDC_SD_tmp_target_entidad
create table T_EDC_SD_tmp_target_entidad as
select a.*,

case when missing_12 = 12 then '1.UNCASHED'
     when tm60_12 = 1 then '2.MALO'
     when missing_12 > 6 then '3.INSUFICIENTE' 
     when cc_indeterminado_60_12 = 1 then '4.INDETERMINADO' 
     else '5.BUENO' 
     end as cc_default_desc_60_12,

case when missing_11 = 11 then '1.UNCASHED'
     when tm60_11 = 1 then '2.MALO'
     when missing_11 > 6 then '3.INSUFICIENTE' 
     when cc_indeterminado_60_11 = 1 then '4.INDETERMINADO' 
     else '5.BUENO' 
     end as cc_default_desc_60_11,

case when missing_10 = 10 then '1.UNCASHED'
     when tm60_10 = 1 then '2.MALO'
     when missing_10 > 5 then '3.INSUFICIENTE' 
     when cc_indeterminado_60_10 = 1 then '4.INDETERMINADO' 
     else '5.BUENO' 
     end as cc_default_desc_60_10,
     
case when missing_9 = 9 then '1.UNCASHED'
      when tm60_9 = 1 then '2.MALO'
      when missing_9 > 5 then '3.INSUFICIENTE' 
      when cc_indeterminado_60_9 = 1 then '4.INDETERMINADO' 
      else '5.BUENO' 
      end as cc_default_desc_60_9,

case when missing_8 = 8 then '1.UNCASHED'
      when tm60_8 = 1 then '2.MALO'
      when missing_8 > 4 then '3.INSUFICIENTE' 
      when cc_indeterminado_60_8 = 1 then '4.INDETERMINADO' 
      else '5.BUENO' 
      end as cc_default_desc_60_8,
      
case when missing_7 = 7 then '1.UNCASHED'
      when tm60_7 = 1 then '2.MALO'
      when missing_7 > 4 then '3.INSUFICIENTE' 
      when cc_indeterminado_60_7 = 1 then '4.INDETERMINADO' 
      else '5.BUENO' 
      end as cc_default_desc_60_7,

case when missing_6 = 6 then '1.UNCASHED'
    when tm60_6 = 1 then '2.MALO'
    when missing_6 > 3 then '3.INSUFICIENTE' 
    when cc_indeterminado_60_6 = 1 then '4.INDETERMINADO' 
    else '5.BUENO' 
    end as cc_default_desc_60_6,
  
case when missing_5 = 5 then '1.UNCASHED'
    when tm60_5 = 1 then '2.MALO'
    when missing_5 > 3 then '3.INSUFICIENTE' 
    when cc_indeterminado_60_5 = 1 then '4.INDETERMINADO' 
    else '5.BUENO' 
    end as cc_default_desc_60_5,

case when missing_4 = 4 then '1.UNCASHED'
    when tm60_4 = 1 then '2.MALO'
    when missing_4 > 2 then '3.INSUFICIENTE' 
    when cc_indeterminado_60_4 = 1 then '4.INDETERMINADO' 
    else '5.BUENO' 
    end as cc_default_desc_60_4,

case when missing_3 = 3 then '1.UNCASHED'
    when tm60_3 = 1 then '2.MALO'
    when missing_3 > 1 then '3.INSUFICIENTE' 
    when cc_indeterminado_60_3 = 1 then '4.INDETERMINADO' 
    else '5.BUENO' 
    end as cc_default_desc_60_3,

case when missing_2 = 2 then '1.UNCASHED'
    when tm60_2 = 1 then '2.MALO'
    when missing_2 > 1 then '3.INSUFICIENTE' 
    when cc_indeterminado_60_2 = 1 then '4.INDETERMINADO' 
    else '5.BUENO' 
    end as cc_default_desc_60_2,

case when missing_1 = 1 then '1.UNCASHED'
    when tm60_1 = 1 then '2.MALO'
    when missing_1 > 1 then '3.INSUFICIENTE' 
    when cc_indeterminado_60_1 = 1 then '4.INDETERMINADO' 
    else '5.BUENO' 
    end as cc_default_desc_60_1,
    
-- FLGs
case when missing_12 = 12 then -1
      when tm60_12 = 1 then 1
      when missing_12 > 6 then -1 
      when cc_indeterminado_60_12 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_12,

case when missing_11 = 11 then -1
      when tm60_11 = 1 then 1
      when missing_11 > 6 then -1 
      when cc_indeterminado_60_11 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_11,
      
case when missing_10 = 10 then -1
      when tm60_10 = 1 then 1
      when missing_10 > 6 then -1 
      when cc_indeterminado_60_10 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_10,
      
case when missing_9 = 9 then -1
      when tm60_9 = 1 then 1
      when missing_9 > 6 then -1 
      when cc_indeterminado_60_9 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_9,   

case when missing_8 = 8 then -1
      when tm60_8 = 1 then 1
      when missing_8 > 6 then -1 
      when cc_indeterminado_60_8 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_8, 
     
case when missing_7 = 7 then -1
      when tm60_7 = 1 then 1
      when missing_7 > 6 then -1 
      when cc_indeterminado_60_7 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_7, 

case when missing_6 = 6 then -1
      when tm60_6 = 1 then 1
      when missing_6 > 6 then -1 
      when cc_indeterminado_60_6 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_6, 
     
case when missing_5 = 5 then -1
      when tm60_5 = 1 then 1
      when missing_5 > 3 then -1 
      when cc_indeterminado_60_5 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_5, 
     
case when missing_4 = 4 then -1
      when tm60_4 = 1 then 1
      when missing_4 > 3 then -1 
      when cc_indeterminado_60_4 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_4, 
     
case when missing_3 = 3 then -1
      when tm60_3 = 1 then 1
      when missing_3 > 3 then -1 
      when cc_indeterminado_60_3 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_3, 
     
case when missing_2 = 2 then -1
      when tm60_2 = 1 then 1
      when missing_2 > 1 then -1 
      when cc_indeterminado_60_2 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_2, 
     
case when missing_1 = 1 then -1
      when tm60_1 = 1 then 1
      when missing_1 > 1 then -1 
      when cc_indeterminado_60_1 = 1 then -1
      else 0 
     end as flg_cc_default_desc_60_1,

    -- Tasas de malos
    CASE WHEN tm60_12 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_12,
    CASE WHEN tm60_11 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_11,
    CASE WHEN tm60_10 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_10,
    CASE WHEN tm60_9 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_9,
    CASE WHEN tm60_8 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_8,
    CASE WHEN tm60_7 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_7,
    CASE WHEN tm60_6 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_6,
    CASE WHEN tm60_5 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_5,
    CASE WHEN tm60_4 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_4,
    CASE WHEN tm60_3 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_3,
    CASE WHEN tm60_2 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_2,
    CASE WHEN tm60_1 = 1 THEN 1 ELSE 0 END AS flg_cc_default_60_1

from T_EDC_SD_tmp_pretarget_entidad a

--------------------------------------------------------------------------------------------------------------------------

-- control duplicados 
select codmes, key_value, cod_instit_financiera, count(*) as n
from T_EDC_SD_tmp_target_entidad where tip_doc='1'
group by codmes, key_value, cod_instit_financiera
having count(*) > 1

-----------------------------------------------
-- UNIFICAMOS ESCALERA DEFAULTS ---------------
-----------------------------------------------

--DEF12 : 
drop table T_EDC_SD_tmp_target_entidad_
create table T_EDC_SD_tmp_target_entidad_ as
    select *,
    case 
        when cast(codmes as int) <= 202504 THEN cc_default_desc_60_12
        when cast(codmes as int) = 202505 THEN cc_default_desc_60_11
        when cast(codmes as int) = 202506 THEN cc_default_desc_60_10
        when cast(codmes as int) = 202507 THEN cc_default_desc_60_9
        when cast(codmes as int) = 202508 THEN cc_default_desc_60_8
        when cast(codmes as int) = 202509 THEN cc_default_desc_60_7
        when cast(codmes as int) = 202510 THEN cc_default_desc_60_6
        when cast(codmes as int) = 202511 THEN cc_default_desc_60_5
        when cast(codmes as int) = 202512 THEN cc_default_desc_60_4
        when cast(codmes as int) = 202601 THEN cc_default_desc_60_3
        when cast(codmes as int) = 202602 THEN cc_default_desc_60_2
        when cast(codmes as int) >= 202603 THEN cc_default_desc_60_1
    END AS TIPO_CLIENTE
FROM T_EDC_SD_tmp_target_entidad where tip_doc='1'


-- control duplicados 
select codmes, key_value, cod_instit_financiera, count(*) as n
from T_EDC_SD_tmp_target_entidad_ where tip_doc='1'
group by codmes, key_value, cod_instit_financiera
having count(*) > 1
--------------------------------------------------------------------------------------------------------------------------
---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

-- RCC: cpp, saldos: castigo, ref, jud, bank 
--------------------------------------------------

drop table T_EDC_SD_tmp_rcc_flg
create table T_EDC_SD_tmp_rcc_flg as
    select a.codmes, a.tip_doc, a.key_value,
    max(case when a.cod_clasificacion_deudor in ('2','3','4') then 1 else 0 end) as flg_mayor_cpp,
    sum(case when substr(a.cod_cuenta_rcc, 1, 2) = '81' and substr(a.cod_cuenta_rcc, 4, 3) in ('302', '925') then  a.saldo else null end) as monto_cast,
    sum(case when ((substr(a.cod_cuenta_rcc,1,2) in ('14') and substr(a.cod_cuenta_rcc,4,1) in ('4')) or 
            (substr(a.cod_cuenta_rcc, 1, 2) || '0' || substr(a.cod_cuenta_rcc, 4, 1) in ('1405', '1406') and substr(a.cod_cuenta_rcc, 7, 2) in ('19')))
            and a.cod_clasificacion_deudor <> '8' then  a.saldo else null end ) as sld_ref,
    sum(case when ((substr(a.cod_cuenta_rcc,1,2) in ('14') and substr(a.cod_cuenta_rcc,4,1) in ('3')) 
        or (substr(a.cod_cuenta_rcc, 1, 2) || '0' || substr(a.cod_cuenta_rcc, 4, 1) in ('1405', '1406') 
        and substr(a.cod_cuenta_rcc, 7, 2) in ('22'))) and a.cod_clasificacion_deudor <> '8'
        then  a.saldo else null end) as sld_ree,
    sum(case when substr(a.cod_cuenta_rcc,1,2) in ('14') and substr(a.cod_cuenta_rcc,4,1) in ('6')
        and a.cod_clasificacion_deudor <> '8'
        then  a.saldo else null end) as sld_jud,
    sum(case when (((substr(a.cod_cuenta_rcc, 1, 2) = '81' and substr(a.cod_cuenta_rcc, 4, 3) in ('923')) or 
                    (substr(a.cod_cuenta_rcc, 1, 2) || '0' || substr(a.cod_cuenta_rcc, 4, 3) like ('720506')) or
                    (substr(a.cod_cuenta_rcc, 1, 2) = '14' and substr(a.cod_cuenta_rcc, 4, 1) in ('1', '3', '4', '5', '6')) or 
                    (substr(a.cod_cuenta_rcc, 1, 2) = '81' and substr(a.cod_cuenta_rcc, 4, 3) in ('302', '925'))) 
        and a.tipo_credito in ('11','12','13')) 
            or
            ( (     (substr(a.cod_cuenta_rcc, 1, 2) = '81' and substr(a.cod_cuenta_rcc, 4, 3) in ('302', '925'))
                ) 
                and a.tipo_credito in ('99')
            )
        then a.saldo else null end) as sld_bank,
    max(case when substr(a.cod_cuenta_rcc,1,2) in ('14') 
        and substr(a.cod_cuenta_rcc,4,1) in ('1','3','4','5','6') 
        and a.cod_clasificacion_deudor <> '8'
        then  a.condicion 
        else null end) as dm_sf,
    max(case when substr(a.cod_cuenta_rcc,1,2) in ('14') 
        and substr(a.cod_cuenta_rcc,4,1) in ('1','3','4','5','6') 
        and a.cod_clasificacion_deudor <> '8' and a.cod_instit_financiera='00002'
        then a.condicion 
        else null end) as dm_ibk,
    a.codmes as p_codmes
from e_perm_aws.t_fact_report_rcc_rsk a
inner join T_EDC_SD_tmp_altas_tc_rcc c
    on a.tip_doc=c.tip_doc and a.key_value=c.key_value
group by a.codmes, a.tip_doc, a.key_value

---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

-------------------------------------------
drop table T_EDC_SD_tmp_rcc_flg_hist
create table T_EDC_SD_tmp_rcc_flg_hist as
    select a.codmes, a.tip_doc, a.key_value, a.codempresa as cod_instit_financiera,
    
    max( case when b.codmes= (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-2' month,'%Y%m'))
        and b.flg_mayor_cpp = 1
        then 1 else 0 end) as flg_mayor_cpp_u1m,
    -- Castigo Ult.meses 
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-25' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-2' month,'%Y%m')) then monto_cast 
        else null end) as cast_u24m,
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-13' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-2' month,'%Y%m'))
        then monto_cast else null end) as cast_u12m,
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-7' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-2' month,'%Y%m'))
        then monto_cast else null end) as cast_u6m,

    -- Castigo | 0m --> 12m
    --------------------------------------- 

    -- CASTING 0 meses
    sum(case when date_format(date_add('month', 0, date_parse(a.codmes,'%Y%m')), '%Y%m') = b.codmes
        then monto_cast else null end) as cast_0m,
    
    -- CASTING acumulado de 1 a N meses
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_1m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_2m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 3, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_3m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 4, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_4m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 5, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_5m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 6, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_6m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 7, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_7m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 8, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_8m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 9, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_9m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 10, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_10m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 11, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_11m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 12, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then monto_cast else null end) as cast_12m,

    -- Refinanciado | 0m --> 12m
    ---------------------------------------
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-7' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-2' month,'%Y%m'))
    then sld_ref else null end) as sld_ref_u6m,
    ---------------------------------------
    -- sld_ref para 0 meses exactos
    sum(case when date_format(date_add('month', 0, date_parse(a.codmes, '%Y%m')), '%Y%m') = b.codmes
        then sld_ref else null end) as sld_ref_0m,
    
    -- Acumulado desde 1 hasta N meses
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_1m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_2m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 3, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_3m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 4, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_4m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 5, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_5m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 6, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_6m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 7, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_7m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 8, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_8m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 9, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_9m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 10, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_10m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 11, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_11m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 12, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ref else null end) as sld_ref_12m,

    -- Reestructurado | 0m --> 12m
    ---------------------------------------
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-7' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-2' month,'%Y%m')) 
    then sld_ree else null end) as sld_ree_u6m,                   
    ---------------------------------------
    
    -- sld_ree para el mismo mes
    sum(case when date_format(date_add('month', 0, date_parse(a.codmes, '%Y%m')), '%Y%m') = b.codmes
        then sld_ree else null end) as sld_ree_0m,
    
    -- sld_ree acumulado desde codmes +1 hasta codmes +1
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_1m,
    
    -- sld_ree acumulado desde codmes +1 hasta codmes +2
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_2m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 3, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_3m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 4, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_4m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 5, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_5m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 6, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_6m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 7, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_7m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 8, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_8m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 9, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_9m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 10, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_10m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 11, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_11m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 12, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_ree else null end) as sld_ree_12m,


    -- Judicial | 0m --> 12m
    ---------------------------------------
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-25' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-2' month,'%Y%m')) 
    then sld_jud else null end) as sld_jud_u24m,
    
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-13' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-2' month,'%Y%m')) 
    then sld_jud else null end) as sld_jud_u12m,
    
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-7' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-2' month,'%Y%m')) 
    then sld_jud else null end) as sld_jud_u6m,
    ---------------------------------------
    
    sum(case when date_format(date_add('month', 0, date_parse(a.codmes, '%Y%m')), '%Y%m') = b.codmes
        then sld_jud else null end) as sld_jud_0m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_1m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_2m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 3, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_3m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 4, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_4m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 5, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_5m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 6, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_6m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 7, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_7m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 8, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_8m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 9, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_9m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 10, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_10m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 11, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_11m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', 1, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', 12, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_jud else null end) as sld_jud_12m,


    -- Bancarizado | 0m --> 12m
    ---------------------------------------
    
    sum(case when b.codmes between 
        date_format(date_add('month', -3, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u1m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -4, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u2m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -5, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u3m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -6, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u4m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -7, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u5m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -8, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u6m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -9, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u7m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -10, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u8m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -11, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u9m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -12, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u10m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -13, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u11m,
    
    sum(case when b.codmes between 
        date_format(date_add('month', -14, date_parse(a.codmes, '%Y%m')), '%Y%m') and 
        date_format(date_add('month', -2, date_parse(a.codmes, '%Y%m')), '%Y%m')
    then sld_bank else null end) as sld_bank_u12m,

    -- Complemento | 0m --> 12m
    ---------------------------------------
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-13' month,'%Y%m')) 
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-11' month,'%Y%m')) 
        then 1 else 0 end) as complement_11_13,
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-13' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-8' month,'%Y%m'))
        then 1 else 0 end) as complement_8_13,
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-13' month,'%Y%m'))
        and (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-5' month,'%Y%m'))
        then 1 else 0 end) as complement_5_13,
        
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+0' month,'%Y%m')) = b.codmes then dm_sf else null end) as dm_sf_0m, 
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+0' month,'%Y%m')) = b.codmes then dm_ibk else null end) as dm_ibk_0m, 
    a.codmes as p_codmes

from T_EDC_SD_tmp_altas_tc_rcc a
left join T_EDC_SD_tmp_rcc_flg b
    on a.tip_doc=b.tip_doc and a.key_value = b.key_value
group by a.codmes, a.key_value, a.tip_doc, a.codempresa

---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Creacion Tablas Filtros
---------------------------------

-- a. Garantia Hipotecaria
drop table T_EDC_SD_tmp_garantia
create table T_EDC_SD_tmp_garantia as
select a.codmes, a.tip_doc, a.key_value,
    max(case when b.cons_salgarhip > 0
        then 1 else 0 end) as flg_garant_hip, 
    max(case when b.cons_salprestnorevconv>0 or b.cons_salprestrevconv>0 or b.cons_salpresconvob>0
        then 1 else 0 end) as flg_convenio
from T_EDC_SD_tmp_altas_tc_rcc a
inner join e_perm_aws.t_consolidado_rsk b
    on a.sbs_value=b.sbs_value and a.codmes = b.p_codmes
where a.sbs_value is not null
group by a.codmes, a.tip_doc, a.key_value

-- b. Fraude
drop table T_EDC_SD_tmp_fraude
create table T_EDC_SD_tmp_fraude as
select 
distinct a.tip_doc, a.key_value
from (select tip_doc, key_value,
rank() over (partition by tip_doc, key_value  order by id_tabla desc) as my_rank
from e_perm_aws.t_mst_fraude_rsk a
) a
inner join T_EDC_SD_tmp_altas_tc_rcc b -- tmp_altastc_rcc_distinct b
    on a.tip_doc=b.tip_doc  and a.key_value=b.key_value
where a.my_rank=1

-- c. Edad 
drop table T_EDC_SD_tmp_edad
create table T_EDC_SD_tmp_edad as
select distinct
    a.tip_doc, a.key_value,
    year(cast(a.fec_nacimiento as date))*100+month(cast(a.fec_nacimiento as date)) periodo_nac 
from e_perm_aws.t_mst_reniec_rsk a
inner join T_EDC_SD_tmp_altas_tc_rcc b --tmp_altastc_rcc_distinct b
    on a.tip_doc=b.tip_doc  and a.key_value=b.key_value

-- d1. Swap IBK
drop table T_EDC_SD_tmp_swap_ibk
create table T_EDC_SD_tmp_swap_ibk as
select distinct cast(a.periodo as varchar) as codmes,
    b.tip_doc,
    b.key_value,
    '00002' as cod_instit_financiera,
    1 as flg_swap
from e_perm_aws.t_cob_facilidades_ejecutadas a
left join e_perm_aws.t_mst_ctaibk_rsk b
    on a.codunicocli=b.cod_cuc
    where a.estado_facilidad = 'EJECUTADO' and a.facilidad = 'SWAP'

-- d2. Swap Inferido 
drop table T_EDC_MD_tmp_swap_inferido
create table T_EDC_MD_tmp_swap_inferido as
select distinct codmes,
    a.tip_doc ,
    a.key_value ,
    a.codempresa as cod_instit_financiera,
    1 as flg_swap
from e_perm_aws.T_GDP_RCC_PPE a -- YA NO EXISTE LA TABLA, USARE LA QUE CREO MAU
where subproducto = 'SWAP'

-- d3. Consolidado Swap (Inferido + IBK)
drop table T_EDC_SD_tmp_swap_hist
create table T_EDC_SD_tmp_swap_hist as
select
    codmes, tip_doc, key_value, flg_swap
from T_EDC_SD_tmp_swap_ibk
    where cast(codmes as int) >= 202301
union
select
    codmes, tip_doc, key_value, flg_swap
from T_EDC_MD_tmp_swap_inferido
    where cast(codmes as int) between 202201 and 202212
union all
select
    codmes, tip_doc, key_value, flg_swap
from T_EDC_MD_tmp_swap_inferido
    where cast(codmes as int) >= 202301
    and cod_instit_financiera <> '00002'

-- d4. Swap consol agrupado
drop table T_EDC_SD_tmp_flg_swap_hist
create table T_EDC_SD_tmp_flg_swap_hist as
select
    codmes, tip_doc, key_value, max(flg_swap) as flg_swap
from T_EDC_SD_tmp_swap_hist
group by codmes, key_value, tip_doc

-- d5. Tabla univ | agregamos swaps 01m -> 12m
drop table T_EDC_SD_tmp_swap
create table T_EDC_SD_tmp_swap as
select
    a.codmes, a.key_value, a.tip_doc,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+12' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_12m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+11' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_11m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+10' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_10m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+9' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_9m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+8' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_8m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+7' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_7m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+6' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_6m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+5' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_5m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+4' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_4m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+3' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_3m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+2' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_2m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_1m,
    
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-12' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-1' month,'%Y%m'))
        then flg_swap else 0 end) as flg_swap_u12m
from T_EDC_SD_tmp_altas_tc_rcc a -- tmp_altastc_rcc_distinct a
inner join T_EDC_SD_tmp_flg_swap_hist b
    on a.tip_doc=b.tip_doc and a.key_value = b.key_value
group by a.codmes, a.key_value, a.tip_doc

-- control duplicados 
select codmes, tip_doc, key_value, count(*) as n
from T_EDC_SD_tmp_swap -- where tip_doc='1'
group by codmes, tip_doc, key_value
having count(*) > 1

---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Creacion Targets Finales 

---> a. Acotamos Universo con variables finales
drop table T_EDC_SD_tmp_altastc_po1
create table T_EDC_SD_tmp_altastc_po1 as
select
    a.codmes, a.tip_doc, a.key_value, a.codempresa as cod_instit_financiera, a.linea_alta,
    case
        when c.periodo_nac is not null
        then cast((cast(a.codmes as int)/100*12+cast(a.codmes as int)%100 - (cast(c.periodo_nac/100 as int)*12+c.periodo_nac%100))*1.0/12 as int) 
        else null
    end as edad, 
    
    -- D. Mora
    b.dm_tc_0m, b.dm_tc_1m, b.dm_tc_2m, b.dm_tc_3m, b.dm_tc_4m, b.dm_tc_5m, b.dm_tc_6m,
    b.dm_tc_7m, b.dm_tc_8m, b.dm_tc_9m, b.dm_tc_10m, b.dm_tc_11m, b.dm_tc_12m,
    -- Max D.Mora
    b.max_dm_tc_1m, b.max_dm_tc_2m, b.max_dm_tc_3m,
    b.max_dm_tc_4m, b.max_dm_tc_5m, b.max_dm_tc_6m,
    b.max_dm_tc_7m, b.max_dm_tc_8m, b.max_dm_tc_9m,
    b.max_dm_tc_10m, b.max_dm_tc_11m, b.max_dm_tc_12m,
    -- Marcas Default | Categórico & Binario
    b.cc_default_desc_60_12, b.flg_cc_default_60_12, -- b.flg_cc_default_desc_60_12,
    b.cc_default_desc_60_11, b.flg_cc_default_60_11, -- b.flg_cc_default_desc_60_11,
    b.cc_default_desc_60_10, b.flg_cc_default_60_10, -- b.flg_cc_default_desc_60_10,
    b.cc_default_desc_60_9, b.flg_cc_default_60_9, -- b.flg_cc_default_desc_60_9,
    b.cc_default_desc_60_8, b.flg_cc_default_60_8, -- b.flg_cc_default_desc_60_8,
    b.cc_default_desc_60_7, b.flg_cc_default_60_7, -- b.flg_cc_default_desc_60_7,
    b.cc_default_desc_60_6, b.flg_cc_default_60_6, -- b.flg_cc_default_desc_60_6,
    b.cc_default_desc_60_5, b.flg_cc_default_60_5, -- b.flg_cc_default_desc_60_5,
    b.cc_default_desc_60_4, b.flg_cc_default_60_4, -- b.flg_cc_default_desc_60_4,
    b.cc_default_desc_60_3, b.flg_cc_default_60_3, -- b.flg_cc_default_desc_60_3,
    b.cc_default_desc_60_2, b.flg_cc_default_60_2, -- b.flg_cc_default_desc_60_3,
    b.cc_default_desc_60_1, b.flg_cc_default_60_1, -- b.flg_cc_default_desc_60_1,

    b.TIPO_CLIENTE
    
from T_EDC_SD_tmp_altas_tc_rcc a
left join T_EDC_SD_tmp_target_entidad_ b
    on a.key_value=b.key_value and a.tip_doc=b.tip_doc and a.codempresa = b.cod_instit_financiera and a.codmes = b.codmes
left join T_EDC_SD_tmp_edad c
    on a.tip_doc = c.tip_doc and a.key_value = c.key_value

--------------------------------------------------------------------------------------------------------------------------

-- control duplicados 
select codmes, key_value, cod_instit_financiera, count(*) as n
from T_EDC_SD_tmp_altastc_po1 where tip_doc='1'
group by codmes, key_value, cod_instit_financiera
having count(*) > 1

--------------------------------------------------------------------------------------------------------------------------

---> b. Agregamos Flgs + Construccion Target binomial finale
drop table T_EDC_SD_tmp_altastc_po2_pre

create table T_EDC_SD_tmp_altastc_po2_pre as
select
    a.codmes, a.tip_doc, a.key_value, a.cod_instit_financiera, a.linea_alta ,a.edad,
    case when a.edad between 21 and 75 then 1 else 0 end as flg_edad,
    
    -- D.Mora
    a.dm_tc_0m, 
    case when a.dm_tc_0m>0 then 1 else 0 end as flg_malos_origen,
    a.dm_tc_1m, a.dm_tc_2m, a.dm_tc_3m, a.dm_tc_4m, a.dm_tc_5m, a.dm_tc_6m,
    a.dm_tc_7m, a.dm_tc_8m, a.dm_tc_9m, a.dm_tc_10m, a.dm_tc_11m, a.dm_tc_12m,
    -- Max. D.Mora
    -- Max D.Mora
    a.max_dm_tc_1m, a.max_dm_tc_2m, a.max_dm_tc_3m,
    a.max_dm_tc_4m, a.max_dm_tc_5m, a.max_dm_tc_6m,
    a.max_dm_tc_7m, a.max_dm_tc_8m, a.max_dm_tc_9m,
    a.max_dm_tc_10m, a.max_dm_tc_11m, a.max_dm_tc_12m,
    -- Marcas Default | Categórico & Binario
    a.cc_default_desc_60_12, a.flg_cc_default_60_12, -- b.flg_cc_default_desc_60_12,
    a.cc_default_desc_60_11, a.flg_cc_default_60_11, -- b.flg_cc_default_desc_60_11,
    a.cc_default_desc_60_10, a.flg_cc_default_60_10, -- b.flg_cc_default_desc_60_10,
    a.cc_default_desc_60_9, a.flg_cc_default_60_9, -- b.flg_cc_default_desc_60_9,
    a.cc_default_desc_60_8, a.flg_cc_default_60_8, -- b.flg_cc_default_desc_60_8,
    a.cc_default_desc_60_7, a.flg_cc_default_60_7, -- b.flg_cc_default_desc_60_7,
    a.cc_default_desc_60_6, a.flg_cc_default_60_6, -- b.flg_cc_default_desc_60_6,
    a.cc_default_desc_60_5, a.flg_cc_default_60_5, -- b.flg_cc_default_desc_60_5,
    a.cc_default_desc_60_4, a.flg_cc_default_60_4, -- b.flg_cc_default_desc_60_4,
    a.cc_default_desc_60_3, a.flg_cc_default_60_3, -- b.flg_cc_default_desc_60_3,
    a.cc_default_desc_60_2, a.flg_cc_default_60_2, -- b.flg_cc_default_desc_60_3,
    a.cc_default_desc_60_1, a.flg_cc_default_60_1, -- b.flg_cc_default_desc_60_1,

    a.TIPO_CLIENTE,
    
    -- Creamos Flgs Castigo | Refinan | Reest | Judic | Bancar
    
    ---> Castigo
    case when b.cast_u12m>0 then 1 else 0 end flg_cast_u12m,
    case when b.cast_u24m>0 then 1 else 0 end flg_cast_u24m,
    
    case when b.cast_0m > 0 then 1 else 0 end as flg_cast_0m,
    case when b.cast_1m > 0 then 1 else 0 end as flg_cast_1m,
    case when b.cast_2m > 0 then 1 else 0 end as flg_cast_2m,
    case when b.cast_3m > 0 then 1 else 0 end as flg_cast_3m,
    case when b.cast_4m > 0 then 1 else 0 end as flg_cast_4m,
    case when b.cast_5m > 0 then 1 else 0 end as flg_cast_5m,
    case when b.cast_6m > 0 then 1 else 0 end as flg_cast_6m,
    case when b.cast_7m > 0 then 1 else 0 end as flg_cast_7m,
    case when b.cast_8m > 0 then 1 else 0 end as flg_cast_8m,
    case when b.cast_9m > 0 then 1 else 0 end as flg_cast_9m,
    case when b.cast_10m > 0 then 1 else 0 end as flg_cast_10m,
    case when b.cast_11m > 0 then 1 else 0 end as flg_cast_11m,
    case when b.cast_12m > 0 then 1 else 0 end as flg_cast_12m,

    ---> Refinanciado
    case when b.sld_ref_u6m>0 then 1 else 0 end flg_sld_ref_u6m,
    
    case when b.sld_ref_0m > 0 then 1 else 0 end as flg_sld_ref_0m,
    case when b.sld_ref_1m > 0 then 1 else 0 end as flg_sld_ref_1m,
    case when b.sld_ref_2m > 0 then 1 else 0 end as flg_sld_ref_2m,
    case when b.sld_ref_3m > 0 then 1 else 0 end as flg_sld_ref_3m,
    case when b.sld_ref_4m > 0 then 1 else 0 end as flg_sld_ref_4m,
    case when b.sld_ref_5m > 0 then 1 else 0 end as flg_sld_ref_5m,
    case when b.sld_ref_6m > 0 then 1 else 0 end as flg_sld_ref_6m,
    case when b.sld_ref_7m > 0 then 1 else 0 end as flg_sld_ref_7m,
    case when b.sld_ref_8m > 0 then 1 else 0 end as flg_sld_ref_8m,
    case when b.sld_ref_9m > 0 then 1 else 0 end as flg_sld_ref_9m,
    case when b.sld_ref_10m > 0 then 1 else 0 end as flg_sld_ref_10m,
    case when b.sld_ref_11m > 0 then 1 else 0 end as flg_sld_ref_11m,
    case when b.sld_ref_12m > 0 then 1 else 0 end as flg_sld_ref_12m,
    
    ---> Reestructurado
    case when b.sld_ree_u6m>0 then 1 else 0 end flg_sld_ree_u6m, 
    
    case when b.sld_ree_0m > 0 then 1 else 0 end as flg_sld_ree_0m,
    case when b.sld_ree_1m > 0 then 1 else 0 end as flg_sld_ree_1m,
    case when b.sld_ree_2m > 0 then 1 else 0 end as flg_sld_ree_2m,
    case when b.sld_ree_3m > 0 then 1 else 0 end as flg_sld_ree_3m,
    case when b.sld_ree_4m > 0 then 1 else 0 end as flg_sld_ree_4m,
    case when b.sld_ree_5m > 0 then 1 else 0 end as flg_sld_ree_5m,
    case when b.sld_ree_6m > 0 then 1 else 0 end as flg_sld_ree_6m,
    case when b.sld_ree_7m > 0 then 1 else 0 end as flg_sld_ree_7m,
    case when b.sld_ree_8m > 0 then 1 else 0 end as flg_sld_ree_8m,
    case when b.sld_ree_9m > 0 then 1 else 0 end as flg_sld_ree_9m,
    case when b.sld_ree_10m > 0 then 1 else 0 end as flg_sld_ree_10m,
    case when b.sld_ree_11m > 0 then 1 else 0 end as flg_sld_ree_11m,
    case when b.sld_ree_12m > 0 then 1 else 0 end as flg_sld_ree_12m,
    
    ---> Judicial
    case when b.sld_jud_u12m>0 then 1 else 0 end flg_sld_jud_u12m,
    case when b.sld_jud_u24m>0 then 1 else 0 end flg_sld_jud_u24m, 
    
    case when b.sld_jud_0m > 0 then 1 else 0 end as flg_sld_jud_0m,
    case when b.sld_jud_1m > 0 then 1 else 0 end as flg_sld_jud_1m,
    case when b.sld_jud_2m > 0 then 1 else 0 end as flg_sld_jud_2m,
    case when b.sld_jud_3m > 0 then 1 else 0 end as flg_sld_jud_3m,
    case when b.sld_jud_4m > 0 then 1 else 0 end as flg_sld_jud_4m,
    case when b.sld_jud_5m > 0 then 1 else 0 end as flg_sld_jud_5m,
    case when b.sld_jud_6m > 0 then 1 else 0 end as flg_sld_jud_6m,
    case when b.sld_jud_7m > 0 then 1 else 0 end as flg_sld_jud_7m,
    case when b.sld_jud_8m > 0 then 1 else 0 end as flg_sld_jud_8m,
    case when b.sld_jud_9m > 0 then 1 else 0 end as flg_sld_jud_9m,
    case when b.sld_jud_10m > 0 then 1 else 0 end as flg_sld_jud_10m,
    case when b.sld_jud_11m > 0 then 1 else 0 end as flg_sld_jud_11m,
    case when b.sld_jud_12m > 0 then 1 else 0 end as flg_sld_jud_12m,

    ---> Bancarizado
    case when b.sld_bank_u3m>0 and b.complement_5_13=0 then 1 else 0 end flg_banc_u3m, 
    case when b.sld_bank_u4m>0 and b.complement_5_13=0 then 1 else 0 end flg_banc_u4m, 
    case when b.sld_bank_u5m>0 and b.complement_5_13=0 then 1 else 0 end flg_banc_u5m, 
    case when b.sld_bank_u6m>0 and b.complement_8_13=0 then 1 else 0 end flg_banc_u6m, 
    case when b.sld_bank_u7m>0 and b.complement_8_13=0 then 1 else 0 end flg_banc_u7m, 
    case when b.sld_bank_u8m>0 and b.complement_8_13=0 then 1 else 0 end flg_banc_u8m, 
    case when b.sld_bank_u9m>0 and b.complement_11_13=0 then 1 else 0 end flg_banc_u9m, 
    case when b.sld_bank_u10m>0 and b.complement_11_13=0 then 1 else 0 end flg_banc_u10m, 
    case when b.sld_bank_u11m>0 and b.complement_11_13=0 then 1 else 0 end flg_banc_u11m, 
    case when b.sld_bank_u12m>0 then 1 else 0 end flg_banc_u12m, 
    
    --> Moras SSFF & IBK
    dm_sf_0m, dm_ibk_0m, 
    
    --> FLGs Fraude, Garantia Hip
    c.flg_garant_hip, c.flg_convenio, 
    case when d.key_value is not null then 1 else 0 end as flg_fraude,
    e.nombre_instit_financiera,
    b.flg_mayor_cpp_u1m,
    
    --> Filtro Flg Entidad
    case
        when nombre_instit_financiera in ('B B V A BANCO CONTINENTAL','BANCO INTERNACIONAL DEL PERÚ','BANCO FALABELLA PERÚ S A','BANCO DE CREDITO DEL PERÚ','SCOTIABANK PERU S A A')
        then 1 else 0
    end as flg_entidades,
    
    --> Rankeo Linea alta
    case 
        when a.linea_alta < 700 then '[-INF,700>'
        when a.linea_alta >= 700 and a.linea_alta < 100000 then '[700- 100k>'
        when a.linea_alta >= 100000 then '[100k,+INF>' 
        else 'sin linea'     
    end as rango_linea_alta,
    
    -- Target Finale 
    -----------------------
    case 
        when b.cast_12m>0 or b.sld_ref_12m>0 or b.sld_ree_12m>0 or b.sld_jud_12m>0 then 1 
        when a.cc_default_desc_60_12='2.MALO' then 1
        when a.cc_default_desc_60_12 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_12='5.BUENO' then 0
    end as target_60_12,
    case 
        when b.cast_11m>0 or b.sld_ref_11m>0 or b.sld_ree_11m>0 or b.sld_jud_11m>0 then 1 
        when a.cc_default_desc_60_11='2.MALO' then 1
        when a.cc_default_desc_60_11 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_11='5.BUENO' then 0
    end as target_60_11,
    case 
        when b.cast_10m>0 or b.sld_ref_10m>0 or b.sld_ree_10m>0 or b.sld_jud_10m>0 then 1 
        when a.cc_default_desc_60_10='2.MALO' then 1
        when a.cc_default_desc_60_10 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_10='5.BUENO' then 0
    end as target_60_10,
    case 
        when b.cast_9m>0 or b.sld_ref_9m>0 or b.sld_ree_9m>0 or b.sld_jud_9m>0 then 1 
        when a.cc_default_desc_60_9='2.MALO' then 1
        when a.cc_default_desc_60_9 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_9='5.BUENO' then 0
    end as target_60_9,
    case 
        when b.cast_8m>0 or b.sld_ref_8m>0 or b.sld_ree_8m>0 or b.sld_jud_8m>0 then 1 
        when a.cc_default_desc_60_8='2.MALO' then 1
        when a.cc_default_desc_60_8 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_8='5.BUENO' then 0
    end as target_60_8,
    case 
        when b.cast_7m>0 or b.sld_ref_7m>0 or b.sld_ree_7m>0 or b.sld_jud_7m>0 then 1 
        when a.cc_default_desc_60_7 ='2.MALO' then 1
        when a.cc_default_desc_60_7 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_7 ='5.BUENO' then 0
    end as target_60_7,
    case 
        when b.cast_6m>0 or b.sld_ref_6m>0 or b.sld_ree_6m>0 or b.sld_jud_6m>0 then 1 
        when a.cc_default_desc_60_6='2.MALO' then 1
        when a.cc_default_desc_60_6 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_6='5.BUENO' then 0
    end as target_60_6,
    case 
        when b.cast_5m>0 or b.sld_ref_5m>0 or b.sld_ree_5m>0 or b.sld_jud_5m>0 then 1 
        when a.cc_default_desc_60_5='2.MALO' then 1
        when a.cc_default_desc_60_5 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_5='5.BUENO' then 0
    end as target_60_5,
    case 
        when b.cast_4m>0 or b.sld_ref_4m>0 or b.sld_ree_4m>0 or b.sld_jud_4m>0 then 1 
        when a.cc_default_desc_60_4='2.MALO' then 1
        when a.cc_default_desc_60_4 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_4='5.BUENO' then 0
    end as target_60_4,
    case 
        when b.cast_3m>0 or b.sld_ref_3m>0 or b.sld_ree_3m>0 or b.sld_jud_3m>0 then 1 
        when a.cc_default_desc_60_3='2.MALO' then 1
        when a.cc_default_desc_60_3 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_3='5.BUENO' then 0
    end as target_60_3,
    case 
        when b.cast_2m>0 or b.sld_ref_2m>0 or b.sld_ree_2m>0 or b.sld_jud_2m>0 then 1 
        when a.cc_default_desc_60_2 ='2.MALO' then 1
        when a.cc_default_desc_60_2 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_2 ='5.BUENO' then 0
    end as target_60_2,
    case 
        when b.cast_1m>0 or b.sld_ref_1m>0 or b.sld_ree_1m>0 or b.sld_jud_1m>0 then 1 
        when a.cc_default_desc_60_1 ='2.MALO' then 1
        when a.cc_default_desc_60_1 in ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') then 0
        when a.cc_default_desc_60_1 ='5.BUENO' then 0
    end as target_60_1,

    coalesce(f.flg_swap_u12m,0) as flg_swap_u12m,
    coalesce(f.flg_swap_1m,0) as flg_swap_1m,
    coalesce(f.flg_swap_2m,0) as flg_swap_2m,
    coalesce(f.flg_swap_3m,0) as flg_swap_3m,
    coalesce(f.flg_swap_4m,0) as flg_swap_4m,
    coalesce(f.flg_swap_5m,0) as flg_swap_5m,
    coalesce(f.flg_swap_6m,0) as flg_swap_6m,
    coalesce(f.flg_swap_7m,0) as flg_swap_7m,
    coalesce(f.flg_swap_8m,0) as flg_swap_8m,
    coalesce(f.flg_swap_9m,0) as flg_swap_9m,
    coalesce(f.flg_swap_10m,0) as flg_swap_10m,
    coalesce(f.flg_swap_11m,0) as flg_swap_11m,
    coalesce(f.flg_swap_12m,0) as flg_swap_12m,

    a.codmes as p_codmes

from T_EDC_SD_tmp_altastc_po1 a

left join T_EDC_SD_tmp_rcc_flg_hist b
    on a.tip_doc=b.tip_doc and a.key_value=b.key_value and a.codmes = b.codmes and a.cod_instit_financiera = b.cod_instit_financiera
left join T_EDC_SD_tmp_garantia c
    on a.tip_doc=c.tip_doc and a.key_value=c.key_value and a.codmes = c.codmes
left join T_EDC_SD_tmp_fraude d
    on a.tip_doc=d.tip_doc and a.key_value=d.key_value
left join e_perm_aws.t_dim_inst_fin_rsk e
    on a.cod_instit_financiera = e.cod_instit_financiera
left join T_EDC_SD_tmp_swap f
    on a.codmes=f.codmes and a.tip_doc=f.tip_doc and a.key_value=f.key_value

--------------------------------------------------------------------------------------------------------------------------


-- control duplicados 
select codmes, key_value, cod_instit_financiera, count(*) as n
from T_EDC_SD_tmp_altastc_po2_pre where tip_doc='1'
group by codmes, key_value, cod_instit_financiera
having count(*) > 1

---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

-- Universo acotado + PRELACION 01m -> 12m
drop table T_EDC_SD_tmp_altastc_po2
create table T_EDC_SD_tmp_altastc_po2  as
select
    a.codmes, a.tip_doc, a.key_value, a.cod_instit_financiera, a.linea_alta, a.edad, flg_edad,
    -- D.Mora
    a.dm_tc_0m, a.flg_malos_origen,
    a.dm_tc_1m, a.dm_tc_2m, a.dm_tc_3m, a.dm_tc_4m, a.dm_tc_5m, a.dm_tc_6m,
    a.dm_tc_7m, a.dm_tc_8m, a.dm_tc_9m, a.dm_tc_10m, a.dm_tc_11m, a.dm_tc_12m,
    -- Max. D.Mora
    a.max_dm_tc_1m, a.max_dm_tc_2m, a.max_dm_tc_3m,
    a.max_dm_tc_4m, a.max_dm_tc_5m, a.max_dm_tc_6m,
    a.max_dm_tc_7m, a.max_dm_tc_8m, a.max_dm_tc_9m,
    a.max_dm_tc_10m, a.max_dm_tc_11m, a.max_dm_tc_12m,
    -- Marcas Default | Categórico & Binario
    a.cc_default_desc_60_12, a.flg_cc_default_60_12, -- b.flg_cc_default_desc_60_12,
    a.cc_default_desc_60_11, a.flg_cc_default_60_11, -- b.flg_cc_default_desc_60_11,
    a.cc_default_desc_60_10, a.flg_cc_default_60_10, -- b.flg_cc_default_desc_60_10,
    a.cc_default_desc_60_9, a.flg_cc_default_60_9, -- b.flg_cc_default_desc_60_9,
    a.cc_default_desc_60_8, a.flg_cc_default_60_8, -- b.flg_cc_default_desc_60_8,
    a.cc_default_desc_60_7, a.flg_cc_default_60_7, -- b.flg_cc_default_desc_60_7,
    a.cc_default_desc_60_6, a.flg_cc_default_60_6, -- b.flg_cc_default_desc_60_6,
    a.cc_default_desc_60_5, a.flg_cc_default_60_5, -- b.flg_cc_default_desc_60_5,
    a.cc_default_desc_60_4, a.flg_cc_default_60_4, -- b.flg_cc_default_desc_60_4,
    a.cc_default_desc_60_3, a.flg_cc_default_60_3, -- b.flg_cc_default_desc_60_3,
    a.cc_default_desc_60_2, a.flg_cc_default_60_2, -- b.flg_cc_default_desc_60_3,
    a.cc_default_desc_60_1, a.flg_cc_default_60_1, -- b.flg_cc_default_desc_60_1,

    a.TIPO_CLIENTE,
    
    -- Castigo
    a.flg_cast_u12m, a.flg_cast_u24m,
    a.flg_cast_0m, a.flg_cast_1m, a.flg_cast_2m, a.flg_cast_3m, a.flg_cast_4m, a.flg_cast_5m, a.flg_cast_6m,
    a.flg_cast_7m, a.flg_cast_8m, a.flg_cast_9m, a.flg_cast_10m, a.flg_cast_11m, a.flg_cast_12m,
    -- Refinanciado
    a.flg_sld_ref_u6m,
    a.flg_sld_ref_0m, a.flg_sld_ref_1m, a.flg_sld_ref_2m, a.flg_sld_ref_3m, a.flg_sld_ref_4m, a.flg_sld_ref_5m, a.flg_sld_ref_6m,
    a.flg_sld_ref_7m, a.flg_sld_ref_8m, a.flg_sld_ref_9m, a.flg_sld_ref_10m, a.flg_sld_ref_11m, a.flg_sld_ref_12m,
    -- Reestructurado 
    a.flg_sld_ree_u6m,
    a.flg_sld_ree_0m, a.flg_sld_ree_1m, a.flg_sld_ree_2m, a.flg_sld_ree_3m, a.flg_sld_ree_4m, a.flg_sld_ree_5m, a.flg_sld_ree_6m,
    a.flg_sld_ree_7m, a.flg_sld_ree_8m, a.flg_sld_ree_9m, a.flg_sld_ree_10m, a.flg_sld_ree_11m, a.flg_sld_ree_12m,
    -- Judicial
    a.flg_sld_jud_u12m, a.flg_sld_jud_u24m, 
    a.flg_sld_jud_0m, a.flg_sld_jud_1m, a.flg_sld_jud_2m, a.flg_sld_jud_3m, a.flg_sld_jud_4m, a.flg_sld_jud_5m, a.flg_sld_jud_6m,
    a.flg_sld_jud_7m, a.flg_sld_jud_8m, a.flg_sld_jud_9m, a.flg_sld_jud_10m, a.flg_sld_jud_11m, a.flg_sld_jud_12m,
    -- Bancarizado 
    a.flg_banc_u3m, a.flg_banc_u4m, a.flg_banc_u5m, a.flg_banc_u6m, a.flg_banc_u7m, a.flg_banc_u8m, a.flg_banc_u9m, a.flg_banc_u10m, a.flg_banc_u11m, a.flg_banc_u12m,
    -- Mora SSFF & IBK
    a.dm_sf_0m, a.dm_ibk_0m,
    -- Flgs Gahi, CV, Fraude, entidades, rango
    a.flg_garant_hip, a.flg_convenio, 
    a.flg_fraude, a.nombre_instit_financiera, a.flg_mayor_cpp_u1m, a.flg_entidades, a.rango_linea_alta,
    -- Targets binarios finales 
    a.target_60_12, a.target_60_11, a.target_60_10, a.target_60_9, a.target_60_8, a.target_60_7,
    a.target_60_6, a.target_60_5, a.target_60_4, a.target_60_3, a.target_60_2, a.target_60_1, 
    
    -- Flgs Swaps 
    a.flg_swap_u12m,
    a.flg_swap_1m, a.flg_swap_2m, a.flg_swap_3m, a.flg_swap_4m, a.flg_swap_5m, a.flg_swap_6m,
    a.flg_swap_7m, a.flg_swap_8m, a.flg_swap_9m, a.flg_swap_10m, a.flg_swap_11m, a.flg_swap_12m,
    a.p_codmes,
    
    -- PRELACION 
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_00m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_1 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_01m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_2 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_02m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_3 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_03m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_4 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_04m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_5 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_05m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_6 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_06m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_7 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_07m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_8 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_08m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_9 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_09m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_10 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_10m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_11 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_11m,
    case when flg_entidades= 1 then row_number()
        over (partition by a.codmes, a.tip_doc, a.key_value order by a.flg_cc_default_60_12 desc, a.cod_instit_financiera asc, a.linea_alta desc)
        else -99 end as prelacion_12m
from T_EDC_SD_tmp_altastc_po2_pre a

---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

-- Filtros Ubigeo & Reprogramaciones 
-------------------------------------------------

drop table T_EDC_SD_tmp_repro_ibk
create table T_EDC_SD_tmp_repro_ibk as
select distinct
    cast(a.periodo as varchar) as codmes,
    b.tip_doc,
    b.key_value,
    '00002' as cod_instit_financiera,
    1 as flg_repro
from e_perm_aws.t_cob_facilidades_ejecutadas a
left join e_perm_aws.t_mst_ctaibk_rsk b
    on a.codunicocli=b.cod_cuc
    where a.estado_facilidad = 'EJECUTADO' and a.facilidad = 'REPROGRAMACION' and a.tipo_facilidad in ('LLUVIAS', 'UNILATERAL_LLUVIAS', 'SOCIAL')


-- RCC: D.Mora & Saldo Ult. Mes
drop table T_EDC_SD_tmp_rcc_dm_u1m
create table T_EDC_SD_tmp_rcc_dm_u1m as
select 
    a.codmes ,a.key_value ,a.tip_doc ,a.cod_instit_financiera, 
    
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-1' month,'%Y%m')) =  b.codmes then b.dm_tc else null end) as dm_tc_u1m,
    max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+0' month,'%Y%m')) =  b.codmes then b.dm_tc else null end) as dm_tc_0m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-1' month,'%Y%m')) = b.codmes  then b.saldo_tc else null end) as saldo_tc_u1m,
    sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+0' month,'%Y%m')) = b.codmes  then b.saldo_tc else null end) as saldo_tc_0m

from T_EDC_SD_tmp_rcc_dm a
left join T_EDC_SD_tmp_rcc_dm b
    on a.key_value=b.key_value and a.tip_doc=b.tip_doc and cast(rtrim(ltrim(a.cod_instit_financiera)) as int) = cast(rtrim(ltrim(b.cod_instit_financiera)) as int)
group by a.codmes, a.key_value, a.tip_doc, a.cod_instit_financiera 


-- Var. Saldo & Flg:dm_vigente
drop table T_EDC_SD_tmp_var_saldo
create table T_EDC_SD_tmp_var_saldo as
select
    a.codmes, a.key_value, a.tip_doc, a.cod_instit_financiera,
    dm_tc_0m as dm, dm_tc_u1m as dm_mesant,
    a.saldo_tc_0m as saldo, saldo_tc_u1m as saldo_mesant,
    case when saldo_tc_u1m > 0 then (saldo_tc_0m / saldo_tc_u1m) else 0 end var_saldo,
    case when dm_tc_u1m > 0 and dm_tc_0m = 0 then 1 else 0 end flg_dm_vig
from T_EDC_SD_tmp_rcc_dm_u1m a


drop table T_EDC_SD_tmp_ubigeo1
create table T_EDC_SD_tmp_ubigeo1 as
select
    a.codmes,tipdoc as tip_doc, coddoc as key_value, departamento,
    max(provincia) as provincia,
    max(distrito) as distrito,
    max(ubigeofinal) as ubigeofinal
from e_perm_aws.t_ubigeo_hist a
inner join T_EDC_SD_tmp_altas_tc_rcc b -- tmp_altastc_rcc_distinct b
    on a.coddoc=b.key_value and a.tipdoc=b.tip_doc

/**
inner join tmp_dim_tiempo c on 1=1
    where a.p_codmes between lcodmesm01 and ncodmes10
    and
**/
    where 
    ((departamento='AMAZONAS' and provincia='BAGUA' and distrito='ARAMANGO') or
    (departamento='AMAZONAS' and provincia='BAGUA' and distrito='BAGUA') or
    (departamento='AMAZONAS' and provincia='BAGUA' and distrito='LA PECA') or
    (departamento='AMAZONAS' and provincia='CONDORCANQUI' and distrito='NIEVA') or
    (departamento='AMAZONAS' and provincia='CONDORCANQUI' and distrito='RIO SANTIAGO') or
    (departamento='AMAZONAS' and provincia='UTCUBAMBA' and distrito='BAGUA GRANDE') or
    (departamento='ANCASH' and provincia='ANTONIO RAYMONDI' and distrito='CHINGAS') or
    (departamento='ANCASH' and provincia='BOLOGNESI' and distrito='HUALLANCA') or
    (departamento='ANCASH' and provincia='BOLOGNESI' and distrito='HUAYLLACAYAN') or
    (departamento='ANCASH' and provincia='CARHUAZ' and distrito='YUNGAR') or
    (departamento='ANCASH' and provincia='CASMA' and distrito='CASMA') or
    (departamento='ANCASH' and provincia='HUARAZ' and distrito='HUARAZ') or
    (departamento='ANCASH' and provincia='HUARAZ' and distrito='INDEPENDENCIA') or
    (departamento='ANCASH' and provincia='HUARAZ' and distrito='PARIACOTO') or
    (departamento='ANCASH' and provincia='HUARAZ' and distrito='TARICA') or
    (departamento='ANCASH' and provincia='HUARI' and distrito='CHAVIN DE HUANTAR') or
    (departamento='ANCASH' and provincia='HUARI' and distrito='HUARI') or
    (departamento='ANCASH' and provincia='HUARI' and distrito='PONTO') or
    (departamento='ANCASH' and provincia='HUARI' and distrito='RAPAYAN') or
    (departamento='ANCASH' and provincia='HUARI' and distrito='SAN MARCOS') or
    (departamento='ANCASH' and provincia='HUARMEY' and distrito='HUARMEY') or
    (departamento='ANCASH' and provincia='MARISCAL LUZURIAGA' and distrito='MUSGA') or
    (departamento='ANCASH' and provincia='SANTA' and distrito='CHIMBOTE') or
    (departamento='ANCASH' and provincia='SANTA' and distrito='COISHCO') or
    (departamento='ANCASH' and provincia='SANTA' and distrito='SANTA') or
    (departamento='APURIMAC' and provincia='ABANCAY' and distrito='ABANCAY') or
    (departamento='APURIMAC' and provincia='ABANCAY' and distrito='CURAHUASI') or
    (departamento='APURIMAC' and provincia='ABANCAY' and distrito='TAMBURCO') or
    (departamento='APURIMAC' and provincia='ANDAHUAYLAS' and distrito='ANDAHUAYLAS') or
    (departamento='APURIMAC' and provincia='ANDAHUAYLAS' and distrito='SAN JERONIMO') or
    (departamento='APURIMAC' and provincia='AYMARAES' and distrito='CHALHUANCA') or
    (departamento='APURIMAC' and provincia='CHINCHEROS' and distrito='ANCO HUALLO') or
    (departamento='APURIMAC' and provincia='COTABAMBAS' and distrito='CHALLHUAHUACHO') or
    (departamento='APURIMAC' and provincia='COTABAMBAS' and distrito='COTABAMBAS') or
    (departamento='APURIMAC' and provincia='COTABAMBAS' and distrito='COYLLURQUI') or
    (departamento='APURIMAC' and provincia='COTABAMBAS' and distrito='HAQUIRA') or
    (departamento='APURIMAC' and provincia='COTABAMBAS' and distrito='MARA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='ALTO SELVA ALEGRE') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='AREQUIPA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='CAYMA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='CERRO COLorADO') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='CHARACATO') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='JACOBO HUNTER') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='JOSE LUIS BUSTAMANTE') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='LA JOYA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='MARIANO MELGAR') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='MIRAFLORES') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='MOLLEBAYA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='PAUCARPATA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='SABANDIA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='SACHACA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='SOCABAYA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='TIABAYA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='UCHUMAYO') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='YANAHUARA') or
    (departamento='AREQUIPA' and provincia='AREQUIPA' and distrito='YURA') or
    (departamento='AREQUIPA' and provincia='CAMANA' and distrito='CAMANA') or
    (departamento='AREQUIPA' and provincia='CAMANA' and distrito='NICOLAS DE PIEROLA') or
    (departamento='AREQUIPA' and provincia='CAMANA' and distrito='SAMUEL PASTOR') or
    (departamento='AREQUIPA' and provincia='CARAVELI' and distrito='ACARI') or
    (departamento='AREQUIPA' and provincia='CARAVELI' and distrito='CARAVELI') or
    (departamento='AREQUIPA' and provincia='CARAVELI' and distrito='LOMAS') or
    (departamento='AREQUIPA' and provincia='CASTILLA' and distrito='APLAO') or
    (departamento='AREQUIPA' and provincia='CAYLLOMA' and distrito='CABANACONDE') or
    (departamento='AREQUIPA' and provincia='CAYLLOMA' and distrito='MAJES') or
    (departamento='AREQUIPA' and provincia='CONDESUYOS' and distrito='RIO GRANDE') or
    (departamento='AREQUIPA' and provincia='ISLAY' and distrito='COCACHACRA') or
    (departamento='AREQUIPA' and provincia='ISLAY' and distrito='ISLAY') or
    (departamento='AREQUIPA' and provincia='ISLAY' and distrito='MOLLENDO') or
    (departamento='CAJAMARCA' and provincia='CAJABAMBA' and distrito='CACHACHI') or
    (departamento='CAJAMARCA' and provincia='CAJABAMBA' and distrito='CAJABAMBA') or
    (departamento='CAJAMARCA' and provincia='CAJAMARCA' and distrito='CAJAMARCA') or
    (departamento='CAJAMARCA' and provincia='CAJAMARCA' and distrito='JESUS') or
    (departamento='CAJAMARCA' and provincia='CAJAMARCA' and distrito='MAGDALENA') or
    (departamento='CAJAMARCA' and provincia='CAJAMARCA' and distrito='NAMORA') or
    (departamento='CAJAMARCA' and provincia='CELENDIN' and distrito='HUASMIN') or
    (departamento='CAJAMARCA' and provincia='CELENDIN' and distrito='SUCRE') or
    (departamento='CAJAMARCA' and provincia='CHOTA' and distrito='CHADIN') or
    (departamento='CAJAMARCA' and provincia='CHOTA' and distrito='CHOTA') or
    (departamento='CAJAMARCA' and provincia='CONTUMAZA' and distrito='YONAN') or
    (departamento='CAJAMARCA' and provincia='CUTERVO' and distrito='CUTERVO') or
    (departamento='CAJAMARCA' and provincia='HUALGAYOC' and distrito='BAMBAMARCA') or
    (departamento='CAJAMARCA' and provincia='HUALGAYOC' and distrito='HUALGAYOC') or
    (departamento='CAJAMARCA' and provincia='JAEN' and distrito='BELLAVISTA') or
    (departamento='CAJAMARCA' and provincia='JAEN' and distrito='HUABAL') or
    (departamento='CAJAMARCA' and provincia='JAEN' and distrito='JAEN') or
    (departamento='CAJAMARCA' and provincia='JAEN' and distrito='LAS PIRIAS') or
    (departamento='CAJAMARCA' and provincia='SAN IGNACIO' and distrito='CHIRINOS') or
    (departamento='CAJAMARCA' and provincia='SAN IGNACIO' and distrito='HUARANGO') or
    (departamento='CAJAMARCA' and provincia='SAN IGNACIO' and distrito='SAN IGNACIO') or
    (departamento='CAJAMARCA' and provincia='SAN MARCOS' and distrito='PEDRO GALVEZ') or
    (departamento='CAJAMARCA' and provincia='SANTA CRUZ' and distrito='SANTA CRUZ') or
    (departamento='CUSCO' and provincia='ANTA' and distrito='ZURITE') or
    (departamento='CUSCO' and provincia='CALCA' and distrito='CALCA') or
    (departamento='CUSCO' and provincia='CALCA' and distrito='COYA') or
    (departamento='CUSCO' and provincia='CALCA' and distrito='TARAY') or
    (departamento='CUSCO' and provincia='CANAS' and distrito='LANGUI') or
    (departamento='CUSCO' and provincia='CANCHIS' and distrito='SAN PEDRO') or
    (departamento='CUSCO' and provincia='CANCHIS' and distrito='SICUANI') or
    (departamento='CUSCO' and provincia='CHUMBIVILCAS' and distrito='SANTO TOMAS') or
    (departamento='CUSCO' and provincia='CUSCO' and distrito='CUSCO') or
    (departamento='CUSCO' and provincia='CUSCO' and distrito='POROY') or
    (departamento='CUSCO' and provincia='CUSCO' and distrito='SAN JERONIMO') or
    (departamento='CUSCO' and provincia='CUSCO' and distrito='SAN SEBASTIAN') or
    (departamento='CUSCO' and provincia='CUSCO' and distrito='SANTIAGO') or
    (departamento='CUSCO' and provincia='CUSCO' and distrito='SAYLLA') or
    (departamento='CUSCO' and provincia='CUSCO' and distrito='WANCHAQ') or
    (departamento='CUSCO' and provincia='ESPINAR' and distrito='ESPINAR') or
    (departamento='CUSCO' and provincia='ESPINAR' and distrito='PALLPATA') or
    (departamento='CUSCO' and provincia='LA CONVENCION' and distrito='ECHARATE') or
    (departamento='CUSCO' and provincia='LA CONVENCION' and distrito='PICHARI') or
    (departamento='CUSCO' and provincia='LA CONVENCION' and distrito='SANTA ANA') or
    (departamento='CUSCO' and provincia='QUISPICANCHI' and distrito='CUSIPATA') or
    (departamento='CUSCO' and provincia='QUISPICANCHI' and distrito='LUCRE') or
    (departamento='CUSCO' and provincia='URUBAMBA' and distrito='HUAYLLABAMBA') or
    (departamento='CUSCO' and provincia='URUBAMBA' and distrito='MACHUPICCHU') or
    (departamento='CUSCO' and provincia='URUBAMBA' and distrito='MARAS') or
    (departamento='CUSCO' and provincia='URUBAMBA' and distrito='URUBAMBA') or
    (departamento='HUANCAVELICA' and provincia='ANGARAES' and distrito='LIRCAY') or
    (departamento='HUANCAVELICA' and provincia='HUANCAVELICA' and distrito='ACOBAMBILLA') or
    (departamento='HUANCAVELICA' and provincia='HUANCAVELICA' and distrito='ACORIA') or
    (departamento='HUANCAVELICA' and provincia='TAYACAJA' and distrito='COLCABAMBA') or
    (departamento='HUANCAVELICA' and provincia='TAYACAJA' and distrito='SAN MARCOS DE ROCCHA') or
    (departamento='ICA' and provincia='CHINCHA' and distrito='ALTO LARAN') or
    (departamento='ICA' and provincia='CHINCHA' and distrito='CHINCHA ALTA') or
    (departamento='ICA' and provincia='CHINCHA' and distrito='CHINCHA BAJA') or
    (departamento='ICA' and provincia='CHINCHA' and distrito='EL CARMEN') or
    (departamento='ICA' and provincia='CHINCHA' and distrito='PUEBLO NUEVO') or
    (departamento='ICA' and provincia='ICA' and distrito='ICA') or
    (departamento='ICA' and provincia='ICA' and distrito='LOS AQUIJES') or
    (departamento='ICA' and provincia='ICA' and distrito='OCUCAJE') or
    (departamento='ICA' and provincia='ICA' and distrito='PACHACUTEC') or
    (departamento='ICA' and provincia='ICA' and distrito='PARCONA') or
    (departamento='ICA' and provincia='ICA' and distrito='PUEBLO NUEVO') or
    (departamento='ICA' and provincia='ICA' and distrito='SALAS') or
    (departamento='ICA' and provincia='ICA' and distrito='SAN JOSE DE LOS MOLI') or
    (departamento='ICA' and provincia='ICA' and distrito='SAN JUAN BAUTISTA') or
    (departamento='ICA' and provincia='ICA' and distrito='SANTIAGO') or
    (departamento='ICA' and provincia='ICA' and distrito='SUBTANJALLA') or
    (departamento='ICA' and provincia='ICA' and distrito='TATE') or
    (departamento='ICA' and provincia='NAZCA' and distrito='NAZCA') or
    (departamento='ICA' and provincia='PALPA' and distrito='PALPA') or
    (departamento='ICA' and provincia='PISCO' and distrito='HUMAY') or
    (departamento='ICA' and provincia='PISCO' and distrito='INDEPENDENCIA') or
    (departamento='ICA' and provincia='PISCO' and distrito='SAN ANDRES') or
    (departamento='JUNIN' and provincia='YAULI' and distrito='MOROCOCHA') or
    (departamento='LA LIBERTAD' and provincia='ASCOPE' and distrito='ASCOPE') or
    (departamento='LA LIBERTAD' and provincia='ASCOPE' and distrito='CASA GRANDE') or
    (departamento='LA LIBERTAD' and provincia='ASCOPE' and distrito='CHICAMA') or
    (departamento='LA LIBERTAD' and provincia='ASCOPE' and distrito='CHOCOPE') or
    (departamento='LA LIBERTAD' and provincia='ASCOPE' and distrito='MAGDALENA DE CAO') or
    (departamento='LA LIBERTAD' and provincia='ASCOPE' and distrito='PAIJAN') or
    (departamento='LA LIBERTAD' and provincia='ASCOPE' and distrito='SANTIAGO DE CAO') or
    (departamento='LA LIBERTAD' and provincia='CHEPEN' and distrito='CHEPEN') or
    (departamento='LA LIBERTAD' and provincia='CHEPEN' and distrito='PUEBLO NUEVO') or
    (departamento='LA LIBERTAD' and provincia='JULCAN' and distrito='CARABAMBA') or
    (departamento='LA LIBERTAD' and provincia='JULCAN' and distrito='JULCAN') or
    (departamento='LA LIBERTAD' and provincia='OTUZCO' and distrito='USQUIL') or
    (departamento='LA LIBERTAD' and provincia='PACASMAYO' and distrito='GUADALUPE') or
    (departamento='LA LIBERTAD' and provincia='PACASMAYO' and distrito='PACASMAYO') or
    (departamento='LA LIBERTAD' and provincia='PACASMAYO' and distrito='SAN JOSE') or
    (departamento='LA LIBERTAD' and provincia='PACASMAYO' and distrito='SAN PEDRO DE LLOC') or
    (departamento='LA LIBERTAD' and provincia='PATAZ' and distrito='PARCOY') or
    (departamento='LA LIBERTAD' and provincia='PATAZ' and distrito='TAYABAMBA') or
    (departamento='LA LIBERTAD' and provincia='SANCHEZ CARRION' and distrito='CHUGAY') or
    (departamento='LA LIBERTAD' and provincia='SANCHEZ CARRION' and distrito='HUAMACHUCO') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='EL PORVENIR') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='FLORENCIA DE MorA') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='HUANCHACO') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='LA ESPERANZA') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='LAREDO') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='MOCHE') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='POROTO') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='SALAVERRY') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='SIMBAL') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='TRUJILLO') or
    (departamento='LA LIBERTAD' and provincia='TRUJILLO' and distrito='VICTOR LARCO HERRERA') or
    (departamento='LA LIBERTAD' and provincia='VIRU' and distrito='CHAO') or
    (departamento='LA LIBERTAD' and provincia='VIRU' and distrito='GUADALUPITO') or
    (departamento='LA LIBERTAD' and provincia='VIRU' and distrito='VIRU') 
    )
    group by a.codmes,tipdoc, coddoc, departamento



drop table T_EDC_SD_tmp_ubigeo2
create table T_EDC_SD_tmp_ubigeo2 as
select
    a.codmes,tipdoc as tip_doc,coddoc as key_value,departamento,
    max(provincia) as provincia,
    max(distrito) as distrito,
    max(ubigeofinal) as ubigeofinal
from e_perm_aws.t_ubigeo_hist a
inner join T_EDC_SD_tmp_altas_tc_rcc b -- tmp_altastc_rcc_distinct b
    on a.coddoc=b.key_value and a.tipdoc=b.tip_doc
/**
inner join tmp_dim_tiempo c on 1=1
    where a.p_codmes between lcodmesm01 and ncodmes10
    and
**/
    where 
    ((departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='CAYALTI') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='CHICLAYO') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='CHONGOYAPE') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='ETEN') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='ETEN PUERTO') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='JOSE LEONARDO orTIZ') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='LA VICTORIA') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='MONSEFU') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='PATAPO') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='PICSI') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='PIMENTEL') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='POMALCA') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='PUCALA') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='REQUE') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='SANTA ROSA') or
    (departamento='LAMBAYEQUE' and provincia='CHICLAYO' and distrito='TUMAN') or
    (departamento='LAMBAYEQUE' and provincia='FERREQAFE' and distrito='PUEBLO NUEVO') or
    (departamento='LAMBAYEQUE' and provincia='LAMBAYEQUE' and distrito='JAYANCA') or
    (departamento='LAMBAYEQUE' and provincia='LAMBAYEQUE' and distrito='LAMBAYEQUE') or
    (departamento='LAMBAYEQUE' and provincia='LAMBAYEQUE' and distrito='MOCHUMI') or
    (departamento='LAMBAYEQUE' and provincia='LAMBAYEQUE' and distrito='MORROPE') or
    (departamento='LAMBAYEQUE' and provincia='LAMBAYEQUE' and distrito='MOTUPE') or
    (departamento='LAMBAYEQUE' and provincia='LAMBAYEQUE' and distrito='OLMOS') or
    (departamento='LAMBAYEQUE' and provincia='LAMBAYEQUE' and distrito='PACORA') or
    (departamento='LAMBAYEQUE' and provincia='LAMBAYEQUE' and distrito='SALAS') or
    (departamento='LAMBAYEQUE' and provincia='LAMBAYEQUE' and distrito='SAN JOSE') or
    (departamento='LAMBAYEQUE' and provincia='LAMBAYEQUE' and distrito='TUCUME') or
    (departamento='LIMA' and provincia='BARRANCA' and distrito='BARRANCA') or
    (departamento='LIMA' and provincia='BARRANCA' and distrito='PARAMONGA') or
    (departamento='LIMA' and provincia='BARRANCA' and distrito='PATIVILCA') or
    (departamento='LIMA' and provincia='BARRANCA' and distrito='SUPE') or
    (departamento='LIMA' and provincia='BARRANCA' and distrito='SUPE PUERTO') or
    (departamento='LIMA' and provincia='HUARAL' and distrito='ATAVILLOS BAJO') or
    (departamento='LIMA' and provincia='HUARAL' and distrito='AUCALLAMA') or
    (departamento='LIMA' and provincia='HUARAL' and distrito='CHANCAY') or
    (departamento='LIMA' and provincia='HUARAL' and distrito='HUARAL') or
    (departamento='LIMA' and provincia='HUARAL' and distrito='SAN MIGUEL DE ACOS') or
    (departamento='LIMA' and provincia='HUAROCHIRI' and distrito='ANTIOQUIA') or
    (departamento='LIMA' and provincia='HUAROCHIRI' and distrito='CALLAHUANCA') or
    (departamento='LIMA' and provincia='HUAROCHIRI' and distrito='CHICLA') or
    (departamento='LIMA' and provincia='HUAROCHIRI' and distrito='HUAROCHIRI') or
    (departamento='LIMA' and provincia='HUAROCHIRI' and distrito='RICARDO PALMA') or
    (departamento='LIMA' and provincia='HUAROCHIRI' and distrito='SAN ANTONIO') or
    (departamento='LIMA' and provincia='HUAROCHIRI' and distrito='SAN MATEO') or
    (departamento='LIMA' and provincia='HUAROCHIRI' and distrito='SANTA EULALIA') or
    (departamento='LIMA' and provincia='HUAROCHIRI' and distrito='SURCO') or
    (departamento='LIMA' and provincia='HUAURA' and distrito='CALETA DE CARQUIN') or
    (departamento='LIMA' and provincia='HUAURA' and distrito='CHECRAS') or
    (departamento='LIMA' and provincia='HUAURA' and distrito='HUACHO') or
    (departamento='LIMA' and provincia='HUAURA' and distrito='HUALMAY') or
    (departamento='LIMA' and provincia='HUAURA' and distrito='SANTA MARIA') or
    (departamento='LIMA' and provincia='HUAURA' and distrito='SAYAN') or
    (departamento='LIMA' and provincia='LIMA' and distrito='ANCON') or
    (departamento='LIMA' and provincia='LIMA' and distrito='ATE') or
    (departamento='LIMA' and provincia='LIMA' and distrito='CARABAYLLO') or
    (departamento='LIMA' and provincia='LIMA' and distrito='CHACLACAYO') or
    (departamento='LIMA' and provincia='LIMA' and distrito='CHORRILLOS') or
    (departamento='LIMA' and provincia='LIMA' and distrito='CIENEGUILLA') or
    (departamento='LIMA' and provincia='LIMA' and distrito='COMAS') or
    (departamento='LIMA' and provincia='LIMA' and distrito='EL AGUSTINO') or
    (departamento='LIMA' and provincia='LIMA' and distrito='INDEPENDENCIA') or
    (departamento='LIMA' and provincia='LIMA' and distrito='LA MOLINA') or
    (departamento='LIMA' and provincia='LIMA' and distrito='LA VICTorIA') or
    (departamento='LIMA' and provincia='LIMA' and distrito='LOS OLIVOS') or
    (departamento='LIMA' and provincia='LIMA' and distrito='LURIGANCHO') or
    (departamento='LIMA' and provincia='LIMA' and distrito='LURIN') or
    (departamento='LIMA' and provincia='LIMA' and distrito='PACHACAMAC') or
    (departamento='LIMA' and provincia='LIMA' and distrito='PUCUSANA') or
    (departamento='LIMA' and provincia='LIMA' and distrito='PUENTE PIEDRA') or
    (departamento='LIMA' and provincia='LIMA' and distrito='PUNTA HERMOSA') or
    (departamento='LIMA' and provincia='LIMA' and distrito='PUNTA NEGRA') or
    (departamento='LIMA' and provincia='LIMA' and distrito='RIMAC') or
    (departamento='LIMA' and provincia='LIMA' and distrito='SAN BARTOLO') or
    (departamento='LIMA' and provincia='LIMA' and distrito='SAN JUAN DE LURIGANC') or
    (departamento='LIMA' and provincia='LIMA' and distrito='SAN JUAN DE MIRAFLOR') or
    (departamento='LIMA' and provincia='LIMA' and distrito='SAN MARTIN DE PORRES') or
    (departamento='LIMA' and provincia='LIMA' and distrito='SANTA ANITA') or
    (departamento='LIMA' and provincia='LIMA' and distrito='VILLA EL SALVADOR') or
    (departamento='LIMA' and provincia='LIMA' and distrito='VILLA MARIA DEL TRIU') or
    (departamento='LIMA' and provincia='YAUYOS' and distrito='HUANCAYA') or
    (departamento='LIMA' and provincia='YAUYOS' and distrito='MIRAFLORES') or
    (departamento='LIMA' and provincia='YAUYOS' and distrito='SAN JOAQUIN') or
    (departamento='LIMA' and provincia='YAUYOS' and distrito='TOMAS') or
    (departamento='MADRE DE DIOS' and provincia='MANU' and distrito='MADRE DE DIOS') or
    (departamento='MADRE DE DIOS' and provincia='TAMBOPATA' and distrito='INAMBARI') or
    (departamento='MADRE DE DIOS' and provincia='TAMBOPATA' and distrito='LAS PIEDRAS') or
    (departamento='MADRE DE DIOS' and provincia='TAMBOPATA' and distrito='TAMBOPATA') or
    (departamento='MOQUEGUA' and provincia='ILO' and distrito='ILO') or
    (departamento='MOQUEGUA' and provincia='ILO' and distrito='PACOCHA') or
    (departamento='MOQUEGUA' and provincia='MARISCAL NIETO' and distrito='CARUMAS') or
    (departamento='MOQUEGUA' and provincia='MARISCAL NIETO' and distrito='MOQUEGUA') or
    (departamento='MOQUEGUA' and provincia='MARISCAL NIETO' and distrito='SAMEGUA') or
    (departamento='PIURA' and provincia='AYABACA' and distrito='AYABACA') or
    (departamento='PIURA' and provincia='AYABACA' and distrito='PACAIPAMPA') or
    (departamento='PIURA' and provincia='AYABACA' and distrito='SAPILLICA') or
    (departamento='PIURA' and provincia='HUANCABAMBA' and distrito='HUANCABAMBA') or
    (departamento='PIURA' and provincia='MORROPON' and distrito='CHALACO') or
    (departamento='PIURA' and provincia='MORROPON' and distrito='CHULUCANAS') or
    (departamento='PIURA' and provincia='MORROPON' and distrito='MORROPON') or
    (departamento='PIURA' and provincia='MORROPON' and distrito='SALITRAL') or
    (departamento='PIURA' and provincia='MORROPON' and distrito='SANTA CATALINA DE MO') or
    (departamento='PIURA' and provincia='PAITA' and distrito='COLAN') or
    (departamento='PIURA' and provincia='PAITA' and distrito='LA HUACA') or
    (departamento='PIURA' and provincia='PAITA' and distrito='PAITA') or
    (departamento='PIURA' and provincia='PIURA' and distrito='26 DE OCTUBRE') or
    (departamento='PIURA' and provincia='PIURA' and distrito='CASTILLA') or
    (departamento='PIURA' and provincia='PIURA' and distrito='CATACAOS') or
    (departamento='PIURA' and provincia='PIURA' and distrito='CURA MORI') or
    (departamento='PIURA' and provincia='PIURA' and distrito='EL TALLAN') or
    (departamento='PIURA' and provincia='PIURA' and distrito='LA ARENA') or
    (departamento='PIURA' and provincia='PIURA' and distrito='LA UNION') or
    (departamento='PIURA' and provincia='PIURA' and distrito='PIURA') or
    (departamento='PIURA' and provincia='PIURA' and distrito='TAMBO GRandE') or
    (departamento='PIURA' and provincia='PIURA' and distrito='VEINTISEIS DE OCTUBR') or
    (departamento='PIURA' and provincia='SECHURA' and distrito='BELLAVISTA DE LA UNI') or
    (departamento='PIURA' and provincia='SECHURA' and distrito='SECHURA') or
    (departamento='PIURA' and provincia='SECHURA' and distrito='VICE') or
    (departamento='PIURA' and provincia='SULLANA' and distrito='BELLAVISTA') or
    (departamento='PIURA' and provincia='SULLANA' and distrito='IGNACIO ESCUDERO') or
    (departamento='PIURA' and provincia='SULLANA' and distrito='LANCONES') or
    (departamento='PIURA' and provincia='SULLANA' and distrito='MARCAVELICA') or
    (departamento='PIURA' and provincia='SULLANA' and distrito='MIGUEL CHECA') or
    (departamento='PIURA' and provincia='SULLANA' and distrito='QUERECOTILLO') or
    (departamento='PIURA' and provincia='SULLANA' and distrito='SALITRAL') or
    (departamento='PIURA' and provincia='SULLANA' and distrito='SULLANA') or
    (departamento='PIURA' and provincia='TALARA' and distrito='EL ALTO') or
    (departamento='PIURA' and provincia='TALARA' and distrito='LA BREA') or
    (departamento='PIURA' and provincia='TALARA' and distrito='LOBITOS') or
    (departamento='PIURA' and provincia='TALARA' and distrito='LOS ORGANOS') or
    (departamento='PIURA' and provincia='TALARA' and distrito='MANCORA') or
    (departamento='PUNO' and provincia='AZANGARO' and distrito='ACHAYA') or
    (departamento='PUNO' and provincia='AZANGARO' and distrito='ARAPA') or
    (departamento='PUNO' and provincia='AZANGARO' and distrito='AZANGARO') or
    (departamento='PUNO' and provincia='AZANGARO' and distrito='CHUPA') or
    (departamento='PUNO' and provincia='AZANGARO' and distrito='JOSE DOMINGO CHOQUEH') or
    (departamento='PUNO' and provincia='AZANGARO' and distrito='SANTIAGO DE PUPUJA') or
    (departamento='PUNO' and provincia='CHUCUITO' and distrito='JULI') or
    (departamento='PUNO' and provincia='EL COLLAO' and distrito='ILAVE') or
    (departamento='PUNO' and provincia='HUANCANE' and distrito='COJATA') or
    (departamento='PUNO' and provincia='HUANCANE' and distrito='VILQUE CHICO') or
    (departamento='PUNO' and provincia='LAMPA' and distrito='PARATIA') or
    (departamento='PUNO' and provincia='LAMPA' and distrito='PUCARA') or
    (departamento='PUNO' and provincia='MELGAR' and distrito='AYAVIRI') or
    (departamento='PUNO' and provincia='MELGAR' and distrito='CUPI') or
    (departamento='PUNO' and provincia='PUNO' and distrito='ACORA') or
    (departamento='PUNO' and provincia='PUNO' and distrito='CHUCUITO') or
    (departamento='PUNO' and provincia='PUNO' and distrito='PUNO') or
    (departamento='PUNO' and provincia='PUNO' and distrito='VILQUE') or
    (departamento='PUNO' and provincia='SAN ROMAN' and distrito='CABANA') or
    (departamento='PUNO' and provincia='SAN ROMAN' and distrito='JULIACA') or
    (departamento='PUNO' and provincia='SAN ROMAN' and distrito='SAN MIGUEL') or
    (departamento='TACNA' and provincia='JORGE BASADRE' and distrito='ITE') or
    (departamento='TACNA' and provincia='JORGE BASADRE' and distrito='LOCUMBA') or
    (departamento='TACNA' and provincia='TACNA' and distrito='ALTO DE LA ALIANZA') or
    (departamento='TACNA' and provincia='TACNA' and distrito='CALANA') or
    (departamento='TACNA' and provincia='TACNA' and distrito='CIUDAD NUEVA') or
    (departamento='TACNA' and provincia='TACNA' and distrito='CORONEL GREGORIO ALB') or
    (departamento='TACNA' and provincia='TACNA' and distrito='LA YARADA LOS PALOS') or
    (departamento='TACNA' and provincia='TACNA' and distrito='POCOLLAY') or
    (departamento='TACNA' and provincia='TACNA' and distrito='SAMA') or
    (departamento='TACNA' and provincia='TACNA' and distrito='TACNA') or
    (departamento='TACNA' and provincia='TARATA' and distrito='TARATA') or
    (departamento='TUMBES' and provincia='CONTRALMIRANTE VILLA' and distrito='ZorRITOS') or
    (departamento='TUMBES' and provincia='TUMBES' and distrito='CORRALES') or
    (departamento='TUMBES' and provincia='TUMBES' and distrito='LA CRUZ') or
    (departamento='TUMBES' and provincia='TUMBES' and distrito='PAMPAS DE HOSPITAL') or
    (departamento='TUMBES' and provincia='ZARUMILLA' and distrito='AGUAS VERDES') or
    (departamento='TUMBES' and provincia='ZARUMILLA' and distrito='ZARUMILLA')
    )
    group by a.codmes,tipdoc, coddoc, departamento


-- Unificamos Tabla Ubigeos
drop table T_EDC_SD_tmp_ubigeo
create table T_EDC_SD_tmp_ubigeo as
select
    codmes, tip_doc, key_value, ubigeofinal
from T_EDC_SD_tmp_ubigeo1
union
select
    codmes, tip_doc, key_value, ubigeofinal
from T_EDC_SD_tmp_ubigeo2



-- Exclusion Noviembre RCC ????
drop table T_EDC_SD_tmp_pre_flg_nov
create table T_EDC_SD_tmp_pre_flg_nov as
select
    codmes, tip_doc, key_value,
    max(case when b.cod_clasificacion_deudor in ('0','1') then 1 else 0 end) as flg_norm_cpp,
    sum(case when((substr(b.cod_cuenta_rcc,1,2) in ('14') and substr(b.cod_cuenta_rcc,4,1) in ('4')) or 
                (substr(b.cod_cuenta_rcc, 1, 2) || '0' || substr(b.cod_cuenta_rcc, 4, 1) in ('1405', '1406') and 
                 substr(b.cod_cuenta_rcc, 7, 2) in ('19')) 
                )
                and b.cod_clasificacion_deudor <> '8'
                then b.saldo 
                else null 
                end) as sld_ref,
    codmes as p_codmes
from e_perm_aws.t_fact_report_rcc_rsk b 
where (b.p_codmes between '202204' and '202211')
    and tipo_credito in ('11','12','13')
group by codmes, tip_doc, key_value


drop table T_EDC_SD_tmp_flg_nov
create table T_EDC_SD_tmp_flg_nov as
    select a.codmes ,a.key_value ,a.tip_doc ,a.cod_instit_financiera ,
    max(a.dm) as dm,
    max(a.dm_mesant) as dm_mesant,
    max(a.saldo) as saldo,
    max(a.saldo_mesant) as saldo_mesant,
    max(a.var_saldo) as var_saldo,
    max(case when b.codmes = '202211' and b.flg_norm_cpp = 1 then 1 else 0 end) as flg_nov22,
    sum(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-6' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-1' month,'%Y%m'))  
        then sld_ref else null end) as sld_ref_u6m,
    max(case when c.ubigeofinal is not null then 1 else 0 end) as flg_ubigeo,
    a.codmes as p_codmes
from T_EDC_SD_tmp_var_saldo a
left join T_EDC_SD_tmp_pre_flg_nov b
    on a.tip_doc=b.tip_doc and a.key_value=b.key_value           
left join T_EDC_SD_tmp_ubigeo c on
    a.tip_doc=c.tip_doc and a.key_value=c.key_value and a.codmes=c.codmes      
group by a.codmes ,a.key_value ,a.tip_doc ,a.cod_instit_financiera 



-- Reprogramados inf
drop table T_EDC_SD_tmp_repro_inferido_ssff
create table T_EDC_SD_tmp_repro_inferido_ssff as
select
    codmes, key_value, tip_doc, cod_instit_financiera, dm, dm_mesant, saldo, saldo_mesant, var_saldo, flg_nov22, flg_ubigeo, sld_ref_u6m
from T_EDC_MD_tmp_flg_nov
where flg_nov22=1 and flg_ubigeo=1 and var_saldo>=0.9 and var_saldo<=1.1 and (sld_ref_u6m is null) and dm_mesant>0 and dm=0


-- Reprogramados: Eliminamos dups
drop table T_EDC_SD_tmp_repro_inferido
create table T_EDC_SD_tmp_repro_inferido as
select distinct codmes, tip_doc, key_value as key_value, cod_instit_financiera, 1 as flg_repro
from T_EDC_SD_tmp_repro_inferido_ssff a


-- Reprogramados: unificamos 
drop table T_EDC_SD_tmp_reprogramaciones
create table T_EDC_SD_tmp_reprogramaciones as
select distinct
    codmes, tip_doc, key_value, flg_repro
from T_EDC_SD_tmp_repro_ibk
    where codmes >= '202301'
union
select
    codmes, tip_doc, key_value, flg_repro
from T_EDC_SD_tmp_repro_inferido
    where codmes between '202101' and '202212'
union
select
    codmes, tip_doc, key_value, flg_repro
from T_EDC_SD_tmp_repro_inferido
    where codmes >= '202301' and cod_instit_financiera <> '00002'



drop table T_EDC_SD_tmp_flg_repro
create table T_EDC_SD_tmp_flg_repro as
select
    codmes, tip_doc, key_value, max(flg_repro) as flg_repro
from T_EDC_SD_tmp_reprogramaciones
group by codmes, key_value, tip_doc 


-----------------------------------------------------------------------------------------

-- Reprogramados: 01m -> 12m
drop table T_EDC_SD_tmp_altastc_pre_po3
create table T_EDC_SD_tmp_altastc_pre_po3 as
select
    a.codmes,a.tip_doc, a.key_value,
    --> Reprogramados 1m -> 12m
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_1m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+2' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_2m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+3' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_3m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+4' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_4m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+5' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_5m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+6' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_6m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+7' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_7m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+8' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_8m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+9' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_9m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+10' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_10m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+11' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_11m,
    max(case when b.codmes between (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+1' month,'%Y%m')) and
        (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+12' month,'%Y%m'))  
        then coalesce(b.flg_repro,0) else null end) as flg_repro_12m
from T_EDC_SD_tmp_altastc_po2  a
left join T_EDC_SD_tmp_flg_repro b
    on a.tip_doc=b.tip_doc and a.key_value=b.key_value
group by a.codmes, a.key_value, a.tip_doc



-- Tablon Score & variables 
drop table T_EDC_SD_tmp_score
create table T_EDC_SD_tmp_score as
select
    a.fecinformacion as codmes, key_value, tip_doc

/*    ,woe_prm_ddatelc12m
    ,woe_lvl_edu_poten
    ,woe_nro_tit_dist_ant_fec_ref
    ,woe_prm_sldtippas_12m
    ,woe_nro_otremprep_12m
    ,woe_prm_dif_in_out_total_sol_6m
    ,woe_ubigeo_cat
    ,woe_flg_pasibk
    ,woe_prm_trxrestaurant_12m
    ,woe_flg_dependiente
    ,woe_flg_conyuge
    ,woe_prm_sld_tot_txs
    ,woe_edad_reniec
    ,woe_prm_sld_tot_alcancia_3m
    ,woe_nro_incsldtippas_12m
    ,woe_flg_informal_new
    ,woe_cat_tipo_contribuyente
    ,woe_min_pasctasld_12m
    ,woe_beta_sldpc_u1a
    ,woe_flg_replegal
    ,woe_flg_veh
    ,woe_sum_cash_in_total_solarizado
    ,woe_prm_trxgasol12m
    ,woe_nro_hijoshog*/
    , cast(puntuacion as int) as puntuacion
from e_perm_aws.scr_admtcnobk1_rsk a



-- Tablon Final: Agregamos Filtros, Score & Variables 
------------------------------------------------------------
drop table T_EDC_SD_tmp_altastc_po3
create table T_EDC_SD_tmp_altastc_po3 as
select 
    a.codmes, a.tip_doc, a.key_value, a.cod_instit_financiera, a.linea_alta, a.edad, flg_edad,
    -- D.Mora
    a.dm_tc_0m, a.flg_malos_origen,
    a.dm_tc_1m, a.dm_tc_2m, a.dm_tc_3m, a.dm_tc_4m, a.dm_tc_5m, a.dm_tc_6m,
    a.dm_tc_7m, a.dm_tc_8m, a.dm_tc_9m, a.dm_tc_10m, a.dm_tc_11m, a.dm_tc_12m,
    -- Max. D.Mora
    a.max_dm_tc_1m, a.max_dm_tc_2m, a.max_dm_tc_3m,
    a.max_dm_tc_4m, a.max_dm_tc_5m, a.max_dm_tc_6m,
    a.max_dm_tc_7m, a.max_dm_tc_8m, a.max_dm_tc_9m,
    a.max_dm_tc_10m, a.max_dm_tc_11m, a.max_dm_tc_12m,
    -- Marcas Default | Categórico & Binario
    a.cc_default_desc_60_12, a.flg_cc_default_60_12, -- b.flg_cc_default_desc_60_12,
    a.cc_default_desc_60_11, a.flg_cc_default_60_11, -- b.flg_cc_default_desc_60_11,
    a.cc_default_desc_60_10, a.flg_cc_default_60_10, -- b.flg_cc_default_desc_60_10,
    a.cc_default_desc_60_9, a.flg_cc_default_60_9, -- b.flg_cc_default_desc_60_9,
    a.cc_default_desc_60_8, a.flg_cc_default_60_8, -- b.flg_cc_default_desc_60_8,
    a.cc_default_desc_60_7, a.flg_cc_default_60_7, -- b.flg_cc_default_desc_60_7,
    a.cc_default_desc_60_6, a.flg_cc_default_60_6, -- b.flg_cc_default_desc_60_6,
    a.cc_default_desc_60_5, a.flg_cc_default_60_5, -- b.flg_cc_default_desc_60_5,
    a.cc_default_desc_60_4, a.flg_cc_default_60_4, -- b.flg_cc_default_desc_60_4,
    a.cc_default_desc_60_3, a.flg_cc_default_60_3, -- b.flg_cc_default_desc_60_3,
    a.cc_default_desc_60_2, a.flg_cc_default_60_2, -- b.flg_cc_default_desc_60_3,
    a.cc_default_desc_60_1, a.flg_cc_default_60_1, -- b.flg_cc_default_desc_60_1,

    --a.TIPO_CLIENTE,

    case 
        when a.flg_cast_0m = 1 or a.flg_sld_jud_0m = 1 or a.flg_sld_ref_0m = 1 or a.flg_sld_ree_0m = 1 or a.flg_malos_origen = 1 
        then 1 else 0
    end as flg_malo_orig,

    -- Castigo
    a.flg_cast_u12m, a.flg_cast_u24m,
    a.flg_cast_0m, a.flg_cast_1m, a.flg_cast_2m, a.flg_cast_3m, a.flg_cast_4m, a.flg_cast_5m, a.flg_cast_6m,
    a.flg_cast_7m, a.flg_cast_8m, a.flg_cast_9m, a.flg_cast_10m, a.flg_cast_11m, a.flg_cast_12m,
    -- Refinanciado
    a.flg_sld_ref_u6m,
    a.flg_sld_ref_0m, a.flg_sld_ref_1m, a.flg_sld_ref_2m, a.flg_sld_ref_3m, a.flg_sld_ref_4m, a.flg_sld_ref_5m, a.flg_sld_ref_6m,
    a.flg_sld_ref_7m, a.flg_sld_ref_8m, a.flg_sld_ref_9m, a.flg_sld_ref_10m, a.flg_sld_ref_11m, a.flg_sld_ref_12m,
    -- Reestructurado 
    a.flg_sld_ree_u6m,
    a.flg_sld_ree_0m, a.flg_sld_ree_1m, a.flg_sld_ree_2m, a.flg_sld_ree_3m, a.flg_sld_ree_4m, a.flg_sld_ree_5m, a.flg_sld_ree_6m,
    a.flg_sld_ree_7m, a.flg_sld_ree_8m, a.flg_sld_ree_9m, a.flg_sld_ree_10m, a.flg_sld_ree_11m, a.flg_sld_ree_12m,
    -- Judicial
    a.flg_sld_jud_u12m, a.flg_sld_jud_u24m, 
    a.flg_sld_jud_0m, a.flg_sld_jud_1m, a.flg_sld_jud_2m, a.flg_sld_jud_3m, a.flg_sld_jud_4m, a.flg_sld_jud_5m, a.flg_sld_jud_6m,
    a.flg_sld_jud_7m, a.flg_sld_jud_8m, a.flg_sld_jud_9m, a.flg_sld_jud_10m, a.flg_sld_jud_11m, a.flg_sld_jud_12m,
    -- Bancarizado 
    a.flg_banc_u3m, a.flg_banc_u4m, a.flg_banc_u5m, a.flg_banc_u6m, a.flg_banc_u7m, a.flg_banc_u8m, a.flg_banc_u9m, a.flg_banc_u10m, a.flg_banc_u11m, a.flg_banc_u12m,
    -- Mora SSFF & IBK
    a.dm_sf_0m, a.dm_ibk_0m,
    -- Flgs Gahi, CV, Fraude, entidades, rango
    a.flg_garant_hip, a.flg_convenio, 
    a.flg_fraude, a.nombre_instit_financiera, a.flg_mayor_cpp_u1m, a.flg_entidades, a.rango_linea_alta,
    -- Targets binarios finales 
    a.target_60_12, a.target_60_11, a.target_60_10, a.target_60_9, a.target_60_8, a.target_60_7,
    a.target_60_6, a.target_60_5, a.target_60_4, a.target_60_3, a.target_60_2, a.target_60_1, 
    
    -- Flgs Swaps 
    a.flg_swap_u12m,
    a.flg_swap_1m, a.flg_swap_2m, a.flg_swap_3m, a.flg_swap_4m, a.flg_swap_5m, a.flg_swap_6m,
    a.flg_swap_7m, a.flg_swap_8m, a.flg_swap_9m, a.flg_swap_10m, a.flg_swap_11m, a.flg_swap_12m,
    a.p_codmes

    -- Prelacion 
    ,a.prelacion_00m, a.prelacion_01m, a.prelacion_02m, a.prelacion_03m, a.prelacion_04m, a.prelacion_05m,
    a.prelacion_06m, a.prelacion_07m, a.prelacion_08m, a.prelacion_09m, a.prelacion_10m, a.prelacion_11m, a.prelacion_12m,
    
    -- Reprogramados 
    b.flg_repro_1m, b.flg_repro_2m, b.flg_repro_3m, b.flg_repro_4m, b.flg_repro_5m, b.flg_repro_6m,
    b.flg_repro_7m, b.flg_repro_8m, b.flg_repro_9m, b.flg_repro_10m, b.flg_repro_11m, b.flg_repro_12m
    
    -- Variables 
/*    ,woe_prm_ddatelc12m
    ,woe_lvl_edu_poten
    ,woe_nro_tit_dist_ant_fec_ref
    ,woe_prm_sldtippas_12m
    ,woe_nro_otremprep_12m
    ,woe_prm_dif_in_out_total_sol_6m
    ,woe_ubigeo_cat
    ,woe_flg_pasibk
    ,woe_prm_trxrestaurant_12m
    ,woe_flg_dependiente
    ,woe_flg_conyuge
    ,woe_prm_sld_tot_txs
    ,woe_edad_reniec
    ,woe_prm_sld_tot_alcancia_3m
    ,woe_nro_incsldtippas_12m
    ,woe_flg_informal_new
    ,woe_cat_tipo_contribuyente
    ,woe_min_pasctasld_12m
    ,woe_beta_sldpc_u1a
    ,woe_flg_replegal
    ,coalesce(woe_flg_veh,0) as woe_flg_veh
    ,woe_sum_cash_in_total_solarizado
    ,woe_prm_trxgasol12m
    ,woe_nro_hijoshog*/
    
    ,cast(puntuacion as int) as puntuacion
    
    --> Filtros Categoricos finales 
        
    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen
        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen         
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 1m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_1 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_1 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_1 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_1m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_1m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_1= 0 then 'BUENO'
        when target_60_1= 1 then 'MALO'
        end as flg_malo_1m
        
    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen
        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen         
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 2m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_2 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_2 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_2 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_2m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_2m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_2= 0 then 'BUENO'
        when target_60_2= 1 then 'MALO'
        end as flg_malo_2m
        
    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen
        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen         
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 3m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_3 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_3 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_3 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_3m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_3m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_3= 0 then 'BUENO'
        when target_60_3= 1 then 'MALO'
        end as flg_malo_3m
        
    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen
        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen         
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 4m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_4 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_4 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_4 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_4m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_4m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_4= 0 then 'BUENO'
        when target_60_4= 1 then 'MALO'
        end as flg_malo_4m
        
    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen
        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen         
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 5m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_5 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_5 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_5 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_5m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_5m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_5= 0 then 'BUENO'
        when target_60_5= 1 then 'MALO'
        end as flg_malo_5m
        
    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen
        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen         
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 6m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_6 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_6 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_6 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_6m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_6m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_6= 0 then 'BUENO'
        when target_60_6= 1 then 'MALO'
        end as flg_malo_6m
        
    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen
        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen         
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 7m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_7 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_7 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_7 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_7m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_7m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_7= 0 then 'BUENO'
        when target_60_7= 1 then 'MALO'
        end as flg_malo_7m
        
    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen
        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen         
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 8m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_8 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_8 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_8 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_8m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_8m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_8= 0 then 'BUENO'
        when target_60_8= 1 then 'MALO'
        end as flg_malo_8m
          
    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen

        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen      
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 9m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_9 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_9 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_9 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_9m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_9m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_9= 0 then 'BUENO'
        when target_60_9= 1 then 'MALO'
        end as flg_malo_9m

    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen

        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen      
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 10m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_10 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_10 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_10 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_10m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_10m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_10 = 0 then 'BUENO'
        when target_60_10 = 1 then 'MALO'
        end as flg_malo_10m

    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen

        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen
        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 
        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen      
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 11m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_11 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_11 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_11 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_11m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_11m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_11 = 0 then 'BUENO'
        when target_60_11 = 1 then 'MALO'
        end as flg_malo_11m
        
    ,case when flg_edad = 0 THEN 'EDAD' -- ## filtro edad #origen
        when flg_banc_u12m = 1 THEN 'BANCARIZADOS U12M' -- ## filtro bancarizado ultimos 12 meses #pasado    
        when flg_cast_0m = 1 THEN 'CASTIGADOS EN EL ORIGEN' -- ## filtro castigados en el origen #origen
        when flg_sld_jud_0m = 1 THEN 'JUDICIAL EN EL ORIGEN' -- ## filtro judicial en el origen #origen
        when flg_sld_ref_0m = 1 THEN 'REFINANCIADOS EN EL ORIGEN' -- ## filtro refinanciados en el origen #origen
        when flg_sld_ree_0m = 1 THEN 'RESTRUCTURADOS EN EL ORIGEN' -- ## filtro restructurados en el origen #origen
        when flg_malos_origen = 1 THEN 'MALOS EN EL ORIGEN' -- ## filtro malos en el origen #origen

        when flg_cast_u24m = 1 THEN 'CASTIGADOS U24M' -- ## filtro castigos ultimos 24 meses (gesti�n) #pasado
        when flg_sld_jud_u24m = 1 THEN 'JUDICIAL U24M' -- ## filtro saldo judicial ultimos 24 meses (gesti�n)  #pasado 
        when flg_sld_ref_u6m = 1 THEN 'REFINANCIADOS U6M' -- ## filtro refinanciado ultimos 6 meses (gesti�n)  #pasado 

        when flg_mayor_cpp_u1m = 1 THEN 'MAYOR CPP PREVIO AL ALTA' -- ## filtro mayor a cpp (gesti�n) #pasado 
        when flg_convenio = 1 OR flg_garant_hip = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO' -- ## filtro convenio y garant�a hipotecaria #origen      
        when flg_fraude = 1 THEN 'FRAUDE' -- ## filtro fraude #origen   
        when flg_entidades = 0 THEN 'ENTIDADES' -- ## filtro de entidades #origen 
          -- Aqui modifica a ventana 12m    
        when flg_swap_u12m = 1 THEN 'SWAPS U12M' -- # filtro de swaps ultimos 12 meses  #pasado 
        when cc_default_desc_60_12 = '1.UNCASHED' THEN 'UNCASHED' --#futuro
        when cc_default_desc_60_12 = '3.INSUFICIENTE' THEN 'INSUFICIENTE' --#futuro
        when cc_default_desc_60_12 = '4.INDETERMINADO' THEN 'INDETERMINADO' --#futuro

        when flg_swap_12m = 1 THEN 'SWAPS P12M' -- # filtro de swaps proximos 12 meses #futuro
        when flg_repro_12m = 1 THEN 'REPRO P12M' -- # filtro de repros proximos 12 meses #futuro
        when target_60_12= 0 then 'BUENO'
        when target_60_12= 1 then 'MALO'
        end as flg_malo_12m,
    
    -- Universo Maestro TC No Bank 
    case when d.key_value is null then 0 else 1 end as flg_no_bank,
    d.sit_laboral as sit_laboral_no_bank,
    d.puntaje as puntaje_no_bank,
    d.concepto_nivel as concepto_nivel_no_bank,
    -- Universo Maestro TC Bank
    case when e.key_value is null then 0 else 1 end as flg_bank,
    d.sit_laboral as sit_laboral_bank,
    d.puntaje as puntaje_bank,
    d.concepto_nivel as concepto_nivel_bank
    
from (select * from T_EDC_SD_tmp_altastc_po2  where tip_doc='1') a
left join T_EDC_SD_tmp_altastc_pre_po3 b
    on a.tip_doc=b.tip_doc and a.key_value=b.key_value and a.codmes=b.codmes
left join T_EDC_SD_tmp_score c
    on a.codmes=c.codmes and a.key_value=c.key_value and a.tip_doc=c.tip_doc 
-- Univ. No Bank
left join (select periodo, key_value, tipdoc, concepto_nivel, sit_laboral, max(puntaje) as puntaje
           from e_perm_aws.t_rsk_maestro_score where nom_modelo = 'Score Originación TC No Bank 2024'
           group by periodo, key_value, tipdoc, concepto_nivel, sit_laboral ) d
    on a.codmes=d.periodo and a.key_value=d.key_value and a.tip_doc=d.tipdoc 
-- Univ. Bank
left join (select periodo, key_value, tipdoc, concepto_nivel, sit_laboral, max(puntaje) as puntaje
           from e_perm_aws.t_rsk_maestro_score where nom_modelo = 'Score Originación TC Bank 2024'
           group by periodo, key_value, tipdoc, concepto_nivel, sit_laboral) e 
    on a.codmes=e.periodo and a.key_value=e.key_value and a.tip_doc=e.tipdoc 


--------------------------------------------------------------------------------------------------------------------------

-- control duplicados 
select codmes, key_value, cod_instit_financiera, count(*) as n
from T_EDC_SD_tmp_altastc_po3 -- where tip_doc='1'
group by codmes, key_value, cod_instit_financiera
having count(*) > 1
--------------------------------------------------------------------------------------------------------------------------

-----------------------------------------------
-- UNIFICAMOS ESCALERA DEFAULTS ---------------
-----------------------------------------------

--DEF12 : 202409
drop table T_EDC_SD_bd_app_tc_nobank
create table T_EDC_SD_bd_app_tc_nobank as
    select *,
    (1000.0000 - CAST(puntuacion AS double)) / 1000.0000 AS PD,
    case when cod_instit_financiera='00002' then 'IBK' else 'OTROS' end as Entidad,
    case when puntuacion is null then 0 else 1 end as flg_pd,
    
    case 
        when cast(codmes as int) <= 202504 THEN flg_malo_12m
        when cast(codmes as int) = 202505 THEN flg_malo_11m
        when cast(codmes as int) = 202506 THEN flg_malo_10m
        when cast(codmes as int) = 202507 THEN flg_malo_9m
        when cast(codmes as int) = 202508 THEN flg_malo_8m
        when cast(codmes as int) = 202509 THEN flg_malo_7m
        when cast(codmes as int) = 202510 THEN flg_malo_6m
        when cast(codmes as int) = 202511 THEN flg_malo_5m
        when cast(codmes as int) = 202512 THEN flg_malo_4m
        when cast(codmes as int) = 202601 THEN flg_malo_3m
        when cast(codmes as int) = 202602 THEN flg_malo_2m
        when cast(codmes as int) >= 202603 THEN flg_malo_1m
    END AS TIPO_CLIENTE,

    case 
        when cast(codmes as int) <= 202504 THEN prelacion_12m
        when cast(codmes as int) = 202505 THEN prelacion_11m
        when cast(codmes as int) = 202506 THEN prelacion_10m
        when cast(codmes as int) = 202507 THEN prelacion_09m
        when cast(codmes as int) = 202508 THEN prelacion_08m
        when cast(codmes as int) = 202509 THEN prelacion_07m
        when cast(codmes as int) = 202510 THEN prelacion_06m
        when cast(codmes as int) = 202511 THEN prelacion_05m
        when cast(codmes as int) = 202512 THEN prelacion_04m
        when cast(codmes as int) = 202601 THEN prelacion_03m
        when cast(codmes as int) = 202602 THEN prelacion_02m
        when cast(codmes as int) >= 202603 THEN prelacion_01m
    END AS FLG_PRELACION 
    
FROM T_EDC_SD_tmp_altastc_po3 where tip_doc='1'

--------------------------------------------------------------------------------------------------------------------------------------------------------------------------

-- control duplicados 
select codmes, key_value, cod_instit_financiera, count(*) as n
from T_EDC_SD_bd_app_tc_nobank -- where tip_doc='1'
group by codmes, key_value, cod_instit_financiera
having count(*) > 1


--------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN -- FIN --
--------------------------------------------------------------------------------------------------------------------------------------------------------------------------




drop table T_EDC_SD_bd_app_tc_nobank_
create table T_EDC_SD_bd_app_tc_nobank_ as 
select *,
    (1000.000 - cast(puntaje_no_bank as double)) /1000.0000 as PD_NoBank,
    CASE WHEN TIPO_CLIENTE IN ('BUENO', 'MALO') THEN 'BUENO/MALO' ELSE 'OTROS' END AS TIPO_CLIENTE_
from T_EDC_SD_bd_app_tc_nobank

select * from T_EDC_SD_bd_app_tc_nobank_ limit 55 

-- Casos sin PD
select * from T_EDC_SD_bd_app_tc_nobank_ where flg_pd=0 limit 55

select * from e_perm_aws.t_rsk_maestro_score
    where key_value='B07926E926A4C1D3A5F5C50AB317508A058E0372A12CEC605194BC0A8CC000FC' and periodo='202505'

-- cubazoo 
select codmes, flg_pd, flg_no_bank, flg_bank, count(*) as n from T_EDC_SD_bd_app_tc_nobank_ 
group by codmes, flg_pd, flg_no_bank, flg_bank

------------------------------------------------------
-- CUBO 1 | CALIBRACION CUENTAS
------------------------------------------------------

select 
    codmes, entidad, tipo_cliente, FLG_PRELACION, sit_laboral_no_bank, concepto_nivel_no_bank,
    count(*) as n,
    sum( (1000.000 - cast(puntaje_no_bank as double))/1000.0000 ) as PD_NoBank,
    sum(PD) as PD,
-- target modelo sin sesgar indeterminados, etc
    SUM(target_60_12) as DEF12,
    SUM(target_60_11) as DEF11, 
    SUM(target_60_10) as DEF10,
    SUM(target_60_9) as DEF9,
    SUM(target_60_8) as DEF8,
    SUM(target_60_7) as DEF7,
    SUM(target_60_6) as DEF6,
    SUM(target_60_5) as DEF5,
    SUM(target_60_4) as DEF4,
    SUM(target_60_3) as DEF3
    
from T_EDC_SD_bd_app_tc_nobank_ where flg_no_bank=1 -- puntuacion is not null
group by
    codmes, entidad, tipo_cliente, FLG_PRELACION, sit_laboral_no_bank, concepto_nivel_no_bank


select codmes, count(*) as n from T_EDC_MD_bd_app_tc_nobank_ group by codmes order by codmes 


--------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- RANKEAMOS PD
DROP TABLE T_EDC_SD_bd_app_tc_nobank_vf
CREATE TABLE T_EDC_SD_bd_app_tc_nobank_vf AS
SELECT *,
    CASE
        WHEN PD_NoBank <= 0.033 THEN 'a. [0.002, 0.033]'
        WHEN PD_NoBank > 0.033 AND PD_NoBank <= 0.057 THEN 'b. (0.033, 0.057]'
        WHEN PD_NoBank > 0.057 AND PD_NoBank <= 0.081 THEN 'c. (0.057, 0.081]'
        WHEN PD_NoBank > 0.081 AND PD_NoBank <= 0.108 THEN 'd. (0.081, 0.108]'
        WHEN PD_NoBank > 0.108 AND PD_NoBank <= 0.128 THEN 'e. (0.108, 0.128]'
        WHEN PD_NoBank > 0.128 AND PD_NoBank <= 0.154 THEN 'f. (0.128, 0.154]'
        WHEN PD_NoBank > 0.154 AND PD_NoBank <= 0.189 THEN 'g. (0.154, 0.189]'
        WHEN PD_NoBank > 0.189 AND PD_NoBank <= 0.24 THEN 'h. (0.189, 0.24]'
        WHEN PD_NoBank > 0.24 AND PD_NoBank <= 0.315 THEN 'i. (0.24, 0.315]'
        WHEN PD_NoBank > 0.315 AND PD_NoBank <= 0.883 THEN 'j. (0.315, 0.883]'
    END AS rk_pd
FROM T_EDC_SD_bd_app_tc_nobank_;


-----------------------------------
-- CUBE FINALE 
-----------------------------------

select rk_pd, count(*) as n from T_EDC_MD_bd_app_tc_nobank_vf where flg_no_bank=1 and codmes='202201'-- puntuacion is not null
 group by rk_pd

select 
    codmes, case 
  when cod_instit_financiera in ('00001') then 'BCP'
  when cod_instit_financiera in ('00002') then 'IBK'
  when cod_instit_financiera in ('00004') then 'SCOTIA'
  when cod_instit_financiera in ('00006') then 'BBVA'  
  when cod_instit_financiera in ('00142') then 'FALA'
  when cod_instit_financiera in ('00145') then 'FUNO'
end entidad2 , tipo_cliente, FLG_PRELACION, sit_laboral_no_bank, concepto_nivel_no_bank, rk_pd,
    count(*) as n,
    sum( (1000.000 - cast(puntaje_no_bank as double))/1000.0000 ) as PD_NoBank,
    sum(PD) as PD,
-- target modelo sin sesgar indeterminados, etc
    SUM(target_60_12) as DEF12,
    SUM(target_60_11) as DEF11, 
    SUM(target_60_10) as DEF10,
    SUM(target_60_9) as DEF9,
    SUM(target_60_8) as DEF8,
    SUM(target_60_7) as DEF7,
    SUM(target_60_6) as DEF6,
    SUM(target_60_5) as DEF5,
    SUM(target_60_4) as DEF4,
    SUM(target_60_3) as DEF3
    
from T_EDC_SD_bd_app_tc_nobank_vf where flg_no_bank=1 -- puntuacion is not null
group by
    codmes, case 
  when cod_instit_financiera in ('00001') then 'BCP'
  when cod_instit_financiera in ('00002') then 'IBK'
  when cod_instit_financiera in ('00004') then 'SCOTIA'
  when cod_instit_financiera in ('00006') then 'BBVA'
  when cod_instit_financiera in ('00142') then 'FALA'
  when cod_instit_financiera in ('00145') then 'FUNO'
end, tipo_cliente, FLG_PRELACION, sit_laboral_no_bank, concepto_nivel_no_bank, rk_pd





--###################################################################################################
-----------------------------------------------------------------------------------------------------------------------------
----------- 2. CONTRUCCION DE VARIABLES PARA NODOS
-----------------------------------------------------------------------------------------------------------------------------
--###################################################################################################


--EJECUCION EN ATHENA AWS
drop table datalab_risk_people_banking.t_edc_sd_bd_app_tc_nobank_vf_1
create table datalab_risk_people_banking.t_edc_sd_bd_app_tc_nobank_vf_1 as 
with temp_0 as (
select distinct a.*,

case when substr(trim(cast(a.codmes as varchar(10))),5,2) in ('01','04','07','10') then -4
     when substr(trim(cast(a.codmes as varchar(10))),5,2) in ('02','05','08','11') then -2
     when substr(trim(cast(a.codmes as varchar(10))),5,2) in ('03','06','09','12') then -3
end desfase_cluster,

b.probabilidad prob_vc_nb_new_v2,
b.puntuacion puntaje_vc_nb_new_v2,
b.bin niveles_vc_nb_new_v2,


case when c.key_value is not null then 1 else 0 end flg_vc_nb_new_v3,
c.prob_modelo_cal prob_vc_nb_new_v3,
c.puntuacion_cal puntaje_vc_nb_new_v3,

case 
  when c.prob_modelo_cal < 0.035583 then 'BIN 1'
  when c.prob_modelo_cal < 0.044147 then 'BIN 2'
  when c.prob_modelo_cal < 0.060157 then 'BIN 3'
  when c.prob_modelo_cal < 0.082756 then 'BIN 4'
  when c.prob_modelo_cal < 0.122617 then 'BIN 5'
  when c.prob_modelo_cal < 0.171667 then 'BIN 6'
  when c.prob_modelo_cal < 0.197074 then 'BIN 7'                        
  when c.prob_modelo_cal < 0.248290 then 'BIN 8'
  when c.prob_modelo_cal < 0.314294 then 'BIN 9'
  when c.prob_modelo_cal >= 0.314294 then 'BIN 10'                     
end niveles_vc_nb_new_v3,

case when k.key_value is not null then 1 else 0 end flg_afp,
case when m1.key_value is not null then 1 else 0 end flg_cliente_ibk, 
case when m1.saldo_fdp_tot_pas_sin_cts>900 then 1 else 0 end flag_pasv_sald900_m1,
case when m2.saldo_fdp_tot_pas_sin_cts>900 then 1 else 0 end flag_pasv_sald900_m2,
case when m3.saldo_fdp_tot_pas_sin_cts>900 then 1 else 0 end flag_pasv_sald900_m3,
case when m4.saldo_fdp_tot_pas_sin_cts>900 then 1 else 0 end flag_pasv_sald900_m4,
case when m5.saldo_fdp_tot_pas_sin_cts>900 then 1 else 0 end flag_pasv_sald900_m5,
case when m6.saldo_fdp_tot_pas_sin_cts>900 then 1 else 0 end flag_pasv_sald900_m6,
  

d.flg_malo60_12m_ever,
d.flg_malo60_6m_ever

from (select * from datalab_risk_people_banking.t_edc_sd_bd_app_tc_nobank_vf ) a
left join d_perm_aws.t_b39004_scr_mvpnbank_rsk_ds_scr_cal b on a.codmes = b.codmes and a.key_value = b.key_value and b.cod_tip_doc = '1'
--left join d_perm_aws.scr_vcnbank_rsk c on a.codmes = c.cod_mes and a.key_value = c.key_value and c.cod_tip_doc = '1'
left join d_perm_aws.scr_vcnbank_rsk_2 c on a.codmes = c.cod_mes and a.key_value = c.key_value and c.cod_tip_doc = '1'
left join d_perm_aws.t_universo_rd_202603_oficial d on a.codmes = d.p_codmes and a.key_value = d.key_value and d.tip_doc = '1'
left join (select cod_mes, key_value, cod_tipo_documento, sum(saldo_fdp_tot_pas_sin_cts)saldo_fdp_tot_pas_sin_cts from datalab_risk_people_banking.t_edc_sd_pasiv_23_25 group by cod_mes, key_value, cod_tipo_documento) m1 on a.key_value = m1.key_value and m1.cod_tipo_documento = 1 and date_format(date_add('month',-1,date_parse(a.codmes, '%Y%m')),'%Y%m') = m1.cod_mes
left join (select cod_mes, key_value, cod_tipo_documento, sum(saldo_fdp_tot_pas_sin_cts)saldo_fdp_tot_pas_sin_cts from datalab_risk_people_banking.t_edc_sd_pasiv_23_25 group by cod_mes, key_value, cod_tipo_documento) m2 on a.key_value = m2.key_value and m2.cod_tipo_documento = 1 and date_format(date_add('month',-2,date_parse(a.codmes, '%Y%m')),'%Y%m') = m2.cod_mes
left join (select cod_mes, key_value, cod_tipo_documento, sum(saldo_fdp_tot_pas_sin_cts)saldo_fdp_tot_pas_sin_cts from datalab_risk_people_banking.t_edc_sd_pasiv_23_25 group by cod_mes, key_value, cod_tipo_documento) m3 on a.key_value = m3.key_value and m3.cod_tipo_documento = 1 and date_format(date_add('month',-3,date_parse(a.codmes, '%Y%m')),'%Y%m') = m3.cod_mes
left join (select cod_mes, key_value, cod_tipo_documento, sum(saldo_fdp_tot_pas_sin_cts)saldo_fdp_tot_pas_sin_cts from datalab_risk_people_banking.t_edc_sd_pasiv_23_25 group by cod_mes, key_value, cod_tipo_documento) m4 on a.key_value = m4.key_value and m4.cod_tipo_documento = 1 and date_format(date_add('month',-4,date_parse(a.codmes, '%Y%m')),'%Y%m') = m4.cod_mes
left join (select cod_mes, key_value, cod_tipo_documento, sum(saldo_fdp_tot_pas_sin_cts)saldo_fdp_tot_pas_sin_cts from datalab_risk_people_banking.t_edc_sd_pasiv_23_25 group by cod_mes, key_value, cod_tipo_documento) m5 on a.key_value = m5.key_value and m5.cod_tipo_documento = 1 and date_format(date_add('month',-5,date_parse(a.codmes, '%Y%m')),'%Y%m') = m5.cod_mes
left join (select cod_mes, key_value, cod_tipo_documento, sum(saldo_fdp_tot_pas_sin_cts)saldo_fdp_tot_pas_sin_cts from datalab_risk_people_banking.t_edc_sd_pasiv_23_25 group by cod_mes, key_value, cod_tipo_documento) m6 on a.key_value = m6.key_value and m6.cod_tipo_documento = 1 and date_format(date_add('month',-6,date_parse(a.codmes, '%Y%m')),'%Y%m') = m6.cod_mes
left join (select distinct date_format(ts_solicitud,'%Y%m') as codmes, key_value, cod_tip_doc from awsdatacatalog.e_perm_aws.t_fact_edc_solicitud_retiro_afp_ibk) k on a.key_value = k.key_value and a.tip_doc = k.cod_tip_doc and a.codmes >= k.codmes

)
,
temp_1 as (
select distinct a.*,

date_format(date_add('month', desfase_cluster, date_parse(substring(trim(codmes),1,6),'%Y%m')), '%Y%m') codmes_cluster,

  case
     when (coalesce(flag_pasv_sald900_m1,0)+coalesce(flag_pasv_sald900_m2,0)+coalesce(flag_pasv_sald900_m3,0)+
           coalesce(flag_pasv_sald900_m4,0)+coalesce(flag_pasv_sald900_m5,0)+coalesce(flag_pasv_sald900_m6,0)) = 6 and 
           coalesce(flg_afp,0) = 0 THEN 1
     else 0             
  end flag_pasivos_afp_f,
  
c.sit_lab, 
c.fuente, 
c.ing_net_vig,

CASE
    --WHEN A.RENTA <=1000 AND A.RENTA > 0 THEN '01.<=1M'
    WHEN c.ing_net_vig <=1500 AND c.ing_net_vig > 0 THEN '01.<0 - 1.5M]'
    WHEN c.ing_net_vig <=2500 THEN '02.<1.5M - 2.5M]'
    WHEN c.ing_net_vig <=4000 THEN '03.<2.5M - 4M]'            
    WHEN c.ing_net_vig <=5000 THEN '04.<4M - 5M]'      
    WHEN c.ing_net_vig <=6000 THEN '05.<5M - 6M]'   
    WHEN c.ing_net_vig <=7000 THEN '06.<6M - 7M]'     
    WHEN c.ing_net_vig >7000 THEN '07.>7M'
END rng_ingr_tc,   
    
case when c.sit_lab in ('DEPENDIENTE') and c.fuente in ('INFERIDO','EXPERIAN','SUSALUD') then 'DEPEN_BASE'
     when c.sit_lab is not null then c.sit_lab 
end sit_lab_ap,

d.sit_lab sit_lab_2606, 
d.fuente fuente_2606, 
d.ing_net_vig ing_net_vig_2606,

case when d.sit_lab in ('DEPENDIENTE') and d.fuente in ('INFERIDO','EXPERIAN','SUSALUD') then 'DEPEN_BASE'
     when d.sit_lab is not null then d.sit_lab 
end sit_lab_ap_2606,

CASE
    --WHEN A.RENTA <=1000 AND A.RENTA > 0 THEN '01.<=1M'
    WHEN d.ing_net_vig <=1500 AND c.ing_net_vig > 0 THEN '01.<0 - 1.5M]'
    WHEN d.ing_net_vig <=2500 THEN '02.<1.5M - 2.5M]'
    WHEN d.ing_net_vig <=4000 THEN '03.<2.5M - 4M]'            
    WHEN d.ing_net_vig <=5000 THEN '04.<4M - 5M]'      
    WHEN d.ing_net_vig <=6000 THEN '05.<5M - 6M]'   
    WHEN d.ing_net_vig <=7000 THEN '06.<6M - 7M]'     
    WHEN d.ing_net_vig >7000 THEN '07.>7M'
END rng_ingr_tc_2606,

k.codclientesbs


from temp_0 a
left join (select periodo, substring(subject_id,1,1)tipdoc, substring(subject_id,3,80)key_value , sit_lab, fuente, ing_net_vig, numcarga from awsdatacatalog.e_perm_aws.ds_rtd_rskvol_cas_ingr_ir where (periodo >= '202401' and periodo <= '202510') or (periodo = '202511' and p_fecinformacion in ('20251107')) or periodo >= '202512') c on a.key_value = c.key_value and c.tipdoc = '1' and c.numcarga = 2 and a.codmes =  c.periodo
left join (select periodo, substring(subject_id,1,1)tipdoc, substring(subject_id,3,80)key_value , sit_lab, fuente, ing_net_vig, numcarga from awsdatacatalog.e_perm_aws.ds_rtd_rskvol_cas_ingr_ir where periodo = '202606' and numcarga = 1) d on a.key_value = d.key_value and d.tipdoc = '1'
left join t_edc_sd_encrip_nro_doc k on a.key_value = k.key_value and k.tipdoc = '1' and trim(codclientesbs) <> '0000000000'
),
temp_2 as (
select distinct a.*,

b.segmentacion_gdp cluster_v2

from temp_1 a
left join (
           select * 
           from (
                 select c.*, row_number() over (partition by codmes, key_value order by segmentacion_gdp desc) orden
                 from e_perm_aws.t_rsk_segmentacion_gdp c
                 ) where orden = 1
           ) b on a.key_value = b.key_value and a.codmes_cluster = b.codmes
) select * from temp_2 



--validacion duplicidad
select codmes, cod_instit_financiera, key_value, tip_doc, count(*) 
from datalab_risk_people_banking.t_edc_sd_bd_app_tc_nobank_vf_1
group by codmes, cod_instit_financiera, key_value, tip_doc
having count(*) > 1



--EJECUCION EN ATHENA AWS
drop table datalab_risk_people_banking.t_edc_sd_bd_app_tc_nobank_vf_1_;
create table datalab_risk_people_banking.t_edc_sd_bd_app_tc_nobank_vf_1_ as
select distinct a.*,

m1.trx_in_tot trx_in_tot_m1,
m1.mto_in_tot mto_in_tot_m1,
m1.max_mto_in_tot max_mto_in_tot_m1,
m1.mto_q3_in_tot mto_q3_in_tot_m1,
m1.mto_q2_in_tot mto_q2_in_tot_m1,

m1.trx_out_tot trx_out_tot_m1,
m1.mto_out_tot mto_out_tot_m1,
m1.max_mto_out_tot max_mto_out_tot_m1,
m1.mto_q3_out_tot mto_q3_out_tot_m1,
m1.mto_q2_out_tot mto_q2_out_tot_m1,

m2.trx_in_tot trx_in_tot_m2,
m2.mto_in_tot mto_in_tot_m2,
m2.max_mto_in_tot max_mto_in_tot_m2,
m2.mto_q3_in_tot mto_q3_in_tot_m2,
m2.mto_q2_in_tot mto_q2_in_tot_m2,

m2.trx_out_tot trx_out_tot_m2,
m2.mto_out_tot mto_out_tot_m2,
m2.max_mto_out_tot max_mto_out_tot_m2,
m2.mto_q3_out_tot mto_q3_out_tot_m2,
m2.mto_q2_out_tot mto_q2_out_tot_m2,

m3.trx_in_tot trx_in_tot_m3,
m3.mto_in_tot mto_in_tot_m3,
m3.max_mto_in_tot max_mto_in_tot_m3,
m3.mto_q3_in_tot mto_q3_in_tot_m3,
m3.mto_q2_in_tot mto_q2_in_tot_m3,

m3.trx_out_tot trx_out_tot_m3,
m3.mto_out_tot mto_out_tot_m3,
m3.max_mto_out_tot max_mto_out_tot_m3,
m3.mto_q3_out_tot mto_q3_out_tot_m3,
m3.mto_q2_out_tot mto_q2_out_tot_m3


from datalab_risk_people_banking.t_edc_sd_bd_app_tc_nobank_vf_1 a
--left join datalab_risk_people_banking.t_ed_sd_trx_plin_vars_f m1 on a.key_value = m1.key_value and a.codmes = date_format(date_add('month', 1, date_parse(substring(m1.cod_mes,1,6),'%Y%m')), '%Y%m')
--left join datalab_risk_people_banking.t_ed_sd_trx_plin_vars_f m2 on a.key_value = m2.key_value and a.codmes = date_format(date_add('month', 2, date_parse(substring(m2.cod_mes,1,6),'%Y%m')), '%Y%m')
--left join datalab_risk_people_banking.t_ed_sd_trx_plin_vars_f m3 on a.key_value = m3.key_value and a.codmes = date_format(date_add('month', 3, date_parse(substring(m3.cod_mes,1,6),'%Y%m')), '%Y%m')
left join datalab_risk_people_banking.t_ed_sd_trx_plin_vars_v2_f m1 on a.key_value = m1.key_value and a.codmes = date_format(date_add('month', 1, date_parse(substring(m1.codmes,1,6),'%Y%m')), '%Y%m')
left join datalab_risk_people_banking.t_ed_sd_trx_plin_vars_v2_f m2 on a.key_value = m2.key_value and a.codmes = date_format(date_add('month', 2, date_parse(substring(m2.codmes,1,6),'%Y%m')), '%Y%m')
left join datalab_risk_people_banking.t_ed_sd_trx_plin_vars_v2_f m3 on a.key_value = m3.key_value and a.codmes = date_format(date_add('month', 3, date_parse(substring(m3.codmes,1,6),'%Y%m')), '%Y%m')



--validacion duplicidad
select codmes, cod_instit_financiera, key_value, tip_doc, count(*) 
from datalab_risk_people_banking.t_edc_sd_bd_app_tc_nobank_vf_1_
group by codmes, cod_instit_financiera, key_value, tip_doc
having count(*) > 1



--EJECUCION EN DBEAVER
--IMPORTACION A ORACLE PLSQL
--drop table t_edc_sd_bd_app_tc_nobank_vf_1 purge;
create table oracle_exadata_dwhcyg.dwhcyg.t_edc_sd_bd_app_tc_nobank_vf_1 as
select 
cast(codmes as varchar(10))codmes,
cast(codclientesbs as varchar(10))codclientesbs,
cast(tip_doc as varchar(10))tip_doc,
cast(key_value as varchar(180))key_value,
cast(cod_instit_financiera as varchar(10))cod_instit_financiera,
cast(target_60_12 as int)target_60_12,
cast(target_60_6 as int)target_60_6,
cast(linea_alta as int)linea_alta,
cast(flg_no_bank as int)flg_no_bank,
cast(sit_laboral_no_bank as varchar(50))sit_laboral_no_bank,
cast(tipo_cliente as varchar(50))tipo_cliente,
cast(puntaje_no_bank as int)puntaje_no_bank,
cast(concepto_nivel_no_bank as varchar(20))concepto_nivel_no_bank,
cast(rk_pd as varchar(20))rk_pd,
cast(pd as decimal(10,4))pd,
cast(prob_vc_nb_new_v2 as decimal(10,4))prob_vc_nb_new_v2,
cast(puntaje_vc_nb_new_v2 as int)puntaje_vc_nb_new_v2,
cast(niveles_vc_nb_new_v2 as varchar(10))niveles_vc_nb_new_v2,
cast(flg_vc_nb_new_v3 as int)flg_vc_nb_new_v3,
cast(prob_vc_nb_new_v3 as decimal(10,4))prob_vc_nb_new_v3,
cast(puntaje_vc_nb_new_v3 as int)puntaje_vc_nb_new_v3,
cast(niveles_vc_nb_new_v3 as varchar(10))niveles_vc_nb_new_v3,
cast(flag_pasivos_afp_f as int)flag_pasivos_afp_f,
cast(flg_cliente_ibk as int)flg_cliente_ibk,
cast(cluster_v2 as varchar(10))cluster_v2,
cast(rng_ingr_tc as varchar(10))rng_ingr_tc,
cast(ing_net_vig as int)ing_net_vig,
cast(sit_lab_ap as varchar(20))sit_lab_ap,
cast(fuente as varchar(50))fuente,
cast(rng_ingr_tc_2606 as varchar(20))rng_ingr_tc_2606,
cast(ing_net_vig_2606 as int)ing_net_vig_2606,
cast(sit_lab_ap_2606 as varchar(50))sit_lab_ap_2606,
cast(fuente_2606 as varchar(50))fuente_2606,

cast(flg_malo60_12m_ever as int)flg_malo60_12m_ever,
cast(flg_malo60_6m_ever as int)flg_malo60_6m_ever,

--Variables PLIN
cast(trx_in_tot_m1 as int)trx_in_tot_m1,
cast(mto_in_tot_m1 as decimal(20,3))mto_in_tot_m1,
cast(max_mto_in_tot_m1 as decimal(20,3))max_mto_in_tot_m1,
cast(mto_q3_in_tot_m1 as decimal(20,3))mto_q3_in_tot_m1,
cast(mto_q2_in_tot_m1 as decimal(20,3))mto_q2_in_tot_m1,

cast(trx_out_tot_m1 as int)trx_out_tot_m1,
cast(mto_out_tot_m1 as decimal(20,3))mto_out_tot_m1,
cast(max_mto_out_tot_m1 as decimal(20,3))max_mto_out_tot_m1,
cast(mto_q3_out_tot_m1 as decimal(20,3))mto_q3_out_tot_m1,
cast(mto_q2_out_tot_m1 as decimal(20,3))mto_q2_out_tot_m1,

cast(trx_in_tot_m2 as int)trx_in_tot_m2,
cast(mto_in_tot_m2 as decimal(20,3))mto_in_tot_m2,
cast(max_mto_in_tot_m2 as decimal(20,3))max_mto_in_tot_m2,
cast(mto_q3_in_tot_m2 as decimal(20,3))mto_q3_in_tot_m2,
cast(mto_q2_in_tot_m2 as decimal(20,3))mto_q2_in_tot_m2,

cast(trx_out_tot_m2 as int)trx_out_tot_m2,
cast(mto_out_tot_m2 as decimal(20,3))mto_out_tot_m2,
cast(max_mto_out_tot_m2 as decimal(20,3))max_mto_out_tot_m2,
cast(mto_q3_out_tot_m2 as decimal(20,3))mto_q3_out_tot_m2,
cast(mto_q2_out_tot_m2 as decimal(20,3))mto_q2_out_tot_m2,

cast(trx_in_tot_m3 as int)trx_in_tot_m3,
cast(mto_in_tot_m3 as decimal(20,3))mto_in_tot_m3,
cast(max_mto_in_tot_m3 as decimal(20,3))max_mto_in_tot_m3,
cast(mto_q3_in_tot_m3 as decimal(20,3))mto_q3_in_tot_m3,
cast(mto_q2_in_tot_m3 as decimal(20,3))mto_q2_in_tot_m3,

cast(trx_out_tot_m3 as int)trx_out_tot_m3,
cast(mto_out_tot_m3 as decimal(20,3))mto_out_tot_m3,
cast(max_mto_out_tot_m3 as decimal(20,3))max_mto_out_tot_m3,
cast(mto_q3_out_tot_m3 as decimal(20,3))mto_q3_out_tot_m3,
cast(mto_q2_out_tot_m3 as decimal(20,3))mto_q2_out_tot_m3

from aws_dlab_rsk_bp.datalab_risk_people_banking.t_edc_sd_bd_app_tc_nobank_vf_1_ a





--2min
--EJECUCION EN PLSQL
drop table t_edc_sd_bd_app_tc_nobank_vf_2 purge;
create table t_edc_sd_bd_app_tc_nobank_vf_2 compress as 
with temp_0 as (
select a.*, b.nro_doc, c.codclientesbs codsbs

--select distinct flg_no_bank
from t_edc_sd_bd_app_tc_nobank_vf_1 a
left join t_edc_mo_encrip_nro_doc b on a.key_value = b.key_value 
left join (select coddoc, tipdoc, max(codclientesbs)codclientesbs from bds.lcl_maepersona group by coddoc, tipdoc) c on c.tipdoc = '1' and trim(b.nro_doc) = trim(c.coddoc)
),
temp_1 as (
select a.*, 
case when b.nro_doc is not null then 1 else 0 end flg_cs_v2,
b.desc_color_empresa,

case when nvl(b.flg_cs_v2,0) = 1 then
     case
       when b.desc_color_empresa in ('1. Verde') then '01.CS_VER'
       when b.desc_color_empresa in ('2. Amarillo','3. Naranja') then '02.CS_AMAR-NAR'
       when b.desc_color_empresa in ('4. Rojo') then '03.CS_ROJO'                  
     end
     when nvl(b.flg_cs_v2,0) = 0 then
     case 
       when nvl(a.flag_pasivos_afp_f,0) = 1 then '04.NOCS_PASIV'
       when nvl(a.flag_pasivos_afp_f,0) = 0 then '05.NOCS_NOPASIV'                 
     end  
end nodo_vig,

case
  when cod_instit_financiera in ('00001') then 'BCP'
  when cod_instit_financiera in ('00002') then 'IBK'
  when cod_instit_financiera in ('00004') then 'SCOTIA'
  when cod_instit_financiera in ('00006') then 'BBVA'  
  when cod_instit_financiera in ('00142') then 'FALA'
  when cod_instit_financiera in ('00145') then 'FUNO'
else 'OTRO'    
end codempresa,

c.marca_pd60_12,
c.n_0_m12,

c.marca_pd60_6,
c.n_0_m6,

c.pilotos pilotos_ibk,

c.cns_realizado_m6,
c.cns_realizado_m12,

case
  when a.codmes <= 202412 then d6_2.cns_realizado 
  when a.codmes > 202412 then d6_1.cns_realizado 
end cns_realizado_m6_,
case
  when a.codmes <= 202412 then d12_2.cns_realizado 
  when a.codmes > 202412 then d12_1.cns_realizado 
end cns_realizado_m12_

from temp_0 a
left join t_edc_au_ctasldo_color_hist b on a.codmes = to_char(add_months(to_date(b.cod_mes,'YYYYMM'),1),'YYYYMM') and trim(a.nro_doc) = trim(b.nro_doc) and nvl(b.flg_cs_v2,0)= 1
left join t_edc_sd_cosechas_tcn c on a.codmes = c.codmes and a.key_value = c.key_value and a.cod_instit_financiera = '00002'
left join t_edc_sd_cns_realizado_ssff d6_1 on a.codmes = d6_1.codmes and a.codclientesbs = d6_1.codsbs and a.cod_instit_financiera = lpad(d6_1.codempresa,5,'0') and d6_1.maduracion = 6
left join t_edc_gl_cns_re_altas_ssff d6_2 on a.codmes = d6_2.codmes and a.codclientesbs = d6_2.codsbs and a.cod_instit_financiera = lpad(d6_2.codempresa,5,'0') and d6_2.maduracion = 6
left join t_edc_sd_cns_realizado_ssff d12_1 on a.codmes = d12_1.codmes and a.codclientesbs = d12_1.codsbs and a.cod_instit_financiera = lpad(d12_1.codempresa,5,'0') and d12_1.maduracion = 12
left join t_edc_gl_cns_re_altas_ssff d12_2 on a.codmes = d12_2.codmes and a.codclientesbs = d12_2.codsbs and a.cod_instit_financiera = d12_2.codempresa and d12_2.maduracion = 12
) select * from temp_1;


--Validacion duplicidad
select codmes, cod_instit_financiera, key_value, count(*)
from t_edc_sd_bd_app_tc_nobank_vf_2
group by codmes, cod_instit_financiera, key_value
having count(*) > 1




drop table t_edc_sd_bd_app_tc_nobank_vf_3 purge;
create table t_edc_sd_bd_app_tc_nobank_vf_3 compress as 
with temp_0 as (
select distinct a.*,

case when codmes >= 202411 and codmes <= 202504 and cod_instit_financiera = '00002' and tipo_cliente in ('BUENO','MALO','INSUFICIENTE','INDETERMINADO') then 1 else 0 end flg_univ,
  
b.tipsexo,

case
  when cluster_v2 in ('G1','G2') then '01.C1C2'
  when cluster_v2 in ('G3','G4') then '02.C3C4'
  when nvl(cluster_v2,'G5') in ('G5') then '03.C5'
end cluster_v2_agrup

--select *
from t_edc_sd_bd_app_tc_nobank_vf_2 a
left join (select coddoc, tipdoc, max(tipsexo)tipsexo from bds.lcl_maepersona group by coddoc, tipdoc) b on trim(a.nro_doc) = trim(b.coddoc) and a.tip_doc = b.tipdoc
),
temp_1 as (
select a.*,

case 
  when niveles_vc_nb_new_v3 in ('BIN 1','BIN 2') then 'G1'
  when niveles_vc_nb_new_v3 in ('BIN 3') then 'G2'
  when niveles_vc_nb_new_v3 in ('BIN 4','BIN 5') then 'G3'
  when niveles_vc_nb_new_v3 in ('BIN 6','BIN 7') then 'G4'
  when niveles_vc_nb_new_v3 in ('BIN 8','BIN 9') then 'G5'  
  else 'GR'
end grupos_tc_nb --nivel_tc_bin_p1 ----->grupos TC NO BANK

from temp_0 a
),
temp_2 as (
select a.*,

case when codmes >= 202410 and codmes <= 202504 and cod_instit_financiera = '00002' and tipo_cliente in ('BUENO','MALO','INDETERMINADO','INSUFICIENTE') and nivel_tc_bin_p1  in ('G1','G2','G3','G4','G5') then 1 end flg_univ_2

from temp_1 a
),
temp_3 as (
select a.*,

case when coalesce(trx_out_tot_m1,0) <> 0 then mto_out_tot_m1/trx_out_tot_m1 end prm_out_tot_m1,
case when coalesce(trx_out_tot_m2,0) <> 0 then mto_out_tot_m2/trx_out_tot_m2 end prm_out_tot_m2,
case when coalesce(trx_out_tot_m3,0) <> 0 then mto_out_tot_m3/trx_out_tot_m3 end prm_out_tot_m3


from temp_2 a
),
temp_4 as (
select a.*,

case when prm_out_tot_m1 >= 30 then 1 else 0 end flg_30_prm_out_tot_m1,
case when prm_out_tot_m2 >= 30 then 1 else 0 end flg_30_prm_out_tot_m2,
case when prm_out_tot_m3 >= 30 then 1 else 0 end flg_30_prm_out_tot_m3,

case when trx_out_tot_m1 >= 20 then 1 else 0 end flg_20_trx_out_tot_m1,
case when trx_out_tot_m2 >= 20 then 1 else 0 end flg_20_trx_out_tot_m2,
case when trx_out_tot_m3 >= 20 then 1 else 0 end flg_20_trx_out_tot_m3
         

from temp_3 a
),
temp_5 as (
select a.*,



case 
  when (nvl(trx_out_tot_m1,0)+nvl(trx_out_tot_m2,0)+nvl(trx_out_tot_m3,0)) = 0 then '00.0_NO_TRX'  
  when (nvl(flg_30_prm_out_tot_m1,0)+nvl(flg_30_prm_out_tot_m2,0)+nvl(flg_30_prm_out_tot_m3,0)) = 3 then '03.3_U3M' 
  when (nvl(flg_30_prm_out_tot_m1,0)+nvl(flg_30_prm_out_tot_m2,0)+nvl(flg_30_prm_out_tot_m3,0)) = 2 then '02.2_U3M' 
  when (nvl(flg_30_prm_out_tot_m1,0)+nvl(flg_30_prm_out_tot_m2,0)+nvl(flg_30_prm_out_tot_m3,0)) = 1 THEN '01.1_U3M'
  when (nvl(flg_30_prm_out_tot_m1,0)+nvl(flg_30_prm_out_tot_m2,0)+nvl(flg_30_prm_out_tot_m3,0)) = 0 THEN '00.0_U3M'      
end cant_30_prm_out_tot_u3m,

case 
  when (nvl(trx_out_tot_m1,0)+nvl(trx_out_tot_m2,0)+nvl(trx_out_tot_m3,0)) = 0 then '00.0_NO_TRX'     
  when (nvl(flg_20_trx_out_tot_m1,0)+nvl(flg_20_trx_out_tot_m2,0)+nvl(flg_20_trx_out_tot_m3,0)) = 3 then '03.3_U3M' 
  when (nvl(flg_20_trx_out_tot_m1,0)+nvl(flg_20_trx_out_tot_m2,0)+nvl(flg_20_trx_out_tot_m3,0)) = 2 then '02.2_U3M' 
  when (nvl(flg_20_trx_out_tot_m1,0)+nvl(flg_20_trx_out_tot_m2,0)+nvl(flg_20_trx_out_tot_m3,0)) = 1 THEN '01.1_U3M'
  when (nvl(flg_20_trx_out_tot_m1,0)+nvl(flg_20_trx_out_tot_m2,0)+nvl(flg_20_trx_out_tot_m3,0)) = 0 THEN '00.0_U3M'      
end cant_20_trx_out_tot_u3m



from temp_4 a
),
temp_6 as (
select a.*,

case when cant_30_prm_out_tot_u3m in ('01.1_U3M','02.2_U3M','03.3_U3M') then 1 else 0 end flg_plin_f1,
case when cant_20_trx_out_tot_u3m in ('01.1_U3M','02.2_U3M','03.3_U3M') then 1 else 0 end flg_plin_f2

from temp_5 a
),
temp_7 as (
select a.*,

case   
  when nvl(flag_pasivos_afp_f,0) = 1 and nvl(flg_cs_v2,0) = 1 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 1 and nvl(flg_plin_f2,0)= 1 then 'N1'
  when nvl(flag_pasivos_afp_f,0) = 1 and nvl(flg_cs_v2,0) = 0 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 1 and nvl(flg_plin_f2,0)= 1 then 'N1'    
  when nvl(flag_pasivos_afp_f,0) = 1 and nvl(flg_cs_v2,0) = 1 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 1 and nvl(flg_plin_f2,0)= 0 then 'N1'    
  when nvl(flag_pasivos_afp_f,0) = 1 and nvl(flg_cs_v2,0) = 0 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 1 and nvl(flg_plin_f2,0)= 0 then 'N1'    
  when nvl(flag_pasivos_afp_f,0) = 1 and nvl(flg_cs_v2,0) = 1 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 0 and nvl(flg_plin_f2,0)= 1 then 'N1'    
  when nvl(flag_pasivos_afp_f,0) = 1 and nvl(flg_cs_v2,0) = 0 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 0 and nvl(flg_plin_f2,0)= 1 then 'N2'    
  when nvl(flag_pasivos_afp_f,0) = 1 and nvl(flg_cs_v2,0) = 1 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 0 and nvl(flg_plin_f2,0)= 0 then 'N1'        
  when nvl(flag_pasivos_afp_f,0) = 1 and nvl(flg_cs_v2,0) = 0 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 0 and nvl(flg_plin_f2,0)= 0 then 'N1'    
  when nvl(flag_pasivos_afp_f,0) = 1 and nvl(flg_cs_v2,0) = 1 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '00.NO_PLIN' then 'N2'    
  when nvl(flag_pasivos_afp_f,0) = 1 and nvl(flg_cs_v2,0) = 0 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '00.NO_PLIN' then 'N2'    
   
  when nvl(flag_pasivos_afp_f,0) = 0 and nvl(flg_cs_v2,0) = 1 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 1 and nvl(flg_plin_f2,0)= 1 then 'N1'
  when nvl(flag_pasivos_afp_f,0) = 0 and nvl(flg_cs_v2,0) = 0 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 1 and nvl(flg_plin_f2,0)= 1 then 'N3'    
  when nvl(flag_pasivos_afp_f,0) = 0 and nvl(flg_cs_v2,0) = 1 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 1 and nvl(flg_plin_f2,0)= 0 then 'N1'    
  when nvl(flag_pasivos_afp_f,0) = 0 and nvl(flg_cs_v2,0) = 0 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 1 and nvl(flg_plin_f2,0)= 0 then 'N2'    
  when nvl(flag_pasivos_afp_f,0) = 0 and nvl(flg_cs_v2,0) = 1 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 0 and nvl(flg_plin_f2,0)= 1 then 'N3'    
  when nvl(flag_pasivos_afp_f,0) = 0 and nvl(flg_cs_v2,0) = 0 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 0 and nvl(flg_plin_f2,0)= 1 then 'N3'    
  when nvl(flag_pasivos_afp_f,0) = 0 and nvl(flg_cs_v2,0) = 1 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 0 and nvl(flg_plin_f2,0)= 0 then 'N2'        
  when nvl(flag_pasivos_afp_f,0) = 0 and nvl(flg_cs_v2,0) = 0 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and nvl(flg_plin_f1,0) = 0 and nvl(flg_plin_f2,0)= 0 then 'N3'    
  when nvl(flag_pasivos_afp_f,0) = 0 and nvl(flg_cs_v2,0) = 1 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '00.NO_PLIN' then 'N2'    
  when nvl(flag_pasivos_afp_f,0) = 0 and nvl(flg_cs_v2,0) = 0 and nvl(flg_plinero_u3m,'00.NO_PLIN') = '00.NO_PLIN' then 'N3'  
    
end nodo_final, --nodos_tc_nb_f6 ------------>PROPUESTA GANADORA


case   
  when nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and flg_plin_f1 = 1 and flg_plin_f2 = 1 then '01.ACTIVO_CONSIST_MTOPRM30_CONSIST_TRX20' 
  when nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and flg_plin_f1 = 1 and flg_plin_f2 = 0 then '02.ACTIVO_CONSIST_MTOPRM30_NOCONSIST_TRX20'    
  when nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and flg_plin_f1 = 0 and flg_plin_f2 = 1 then '03.ACTIVO_NOCONSIST_MTOPRM30_CONSIST_TRX20' 
  when nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and flg_plin_f1 = 0 and flg_plin_f2 = 0 then '04.ACTIVO_NOCONSIST_MTOPRM30_NOCONSIST_TRX20'       
  when nvl(flg_plinero_u3m,'00.NO_PLIN') = '00.NO_PLIN' then '05.NO_ACTIVO'    
end fila_p1,

case   
  when nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and flg_plin_f3 = 1 and flg_plin_f2 = 1 then '01.ACTIVO_CONSIST_MED10_CONSIST_TRX20' 
  when nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and flg_plin_f3 = 1 and flg_plin_f2 = 0 then '02.ACTIVO_CONSIST_MED10_NOCONSIST_TRX20'    
  when nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and flg_plin_f3 = 0 and flg_plin_f2 = 1 then '03.ACTIVO_NOCONSIST_MED10_CONSIST_TRX20' 
  when nvl(flg_plinero_u3m,'00.NO_PLIN') = '01.PLIN' and flg_plin_f3 = 0 and flg_plin_f2 = 0 then '04.ACTIVO_NOCONSIST_MED10_NOCONSIST_TRX20'       
  when nvl(flg_plinero_u3m,'00.NO_PLIN') = '00.NO_PLIN' then '05.NO_ACTIVO'    
end fila_p2
    

from temp_6 a
) select * from temp_7



--Validacion duplicidad
select codmes, cod_instit_financiera, key_value, count(*)
--select distinct nivel_tc_bin_p1
from t_edc_sd_bd_app_tc_nobank_vf_3
group by codmes, cod_instit_financiera, key_value
having count(*) > 1



--DATASET FINAL (CARLOS ACOSTA)
select 
codmes, 
key_value, 
tip_doc, 
cod_instit_financiera, 
tipo_cliente,
'NO_BANK' TIPO_ALTA,
nivel_tc_bin_p1 grupos_tc_nb,
--modelo vigente
--target_60_12 target60_12_mod, 
--vision cliente
flg_malo60_12m_ever target60_12_vc,
cns_realizado_m12_,
--modelo nuevo (vc no cliente)
flg_vc_nb_new_v3,
prob_vc_nb_new_v3,
puntaje_vc_nb_new_v3,
niveles_vc_nb_new_v3,

--variables nodos
flag_pasivos_afp_f,
flg_cs_v2,
cant_trx_in_out_tot_u3m,
cant_30_prm_out_tot_u3m,
cant_20_trx_out_tot_u3m,
flg_plinero_u3m, -- plin activo /no activo u3m
flg_plin_f1, -- al menos 1 mes con mto prm mensual out >= S/30
flg_plin_f2, -- al menos 1 mes con cant plineos out >= 20
nodos_tc_nb_f6 nodo_final

--select distinct flg_vc_nb_new_v3
from t_edc_sd_bd_app_tc_nobank_vf_3
where codmes >= '202410' and codmes <= '202504' and codempresa = 'IBK' and tipo_cliente in ('BUENO','MALO','INSUFICIENTE','INDETERMINADO')






