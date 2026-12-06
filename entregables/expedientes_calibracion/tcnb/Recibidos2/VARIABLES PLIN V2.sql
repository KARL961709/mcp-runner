
--#############################################################################################################
-- Nombre: Creacion Variables PLIN
-- Fuente: e_perm_aws.t_agg_retail_user_trx_plin
-- Definicion Fuente: Transacciones PLIN IN/OUT por Cliente/Día
-- Comentarios:

--#############################################################################################################


create table datalab_risk_people_banking.t_ed_sd_trx_plin_vars_v2 as
select codmes, cif_key key_value,

sum(case when tipo_transf in ('Recibidas') and banco in ('BIM') then numero_trx else 0 end)ope_in_bim,
sum(case when tipo_transf in ('Recibidas') and banco in ('Alfin Banco','BanBif','BBVA','Scotiabank','Consorcio') then numero_trx else 0 end)ope_in_con,
sum(case when tipo_transf in ('Recibidas') and banco in ('Interbank') then numero_trx else 0 end)ope_in_ibk,
sum(case when tipo_transf in ('Recibidas') and banco in ('Caja Arequipa','Caja Huancayo','Caja Ica','Caja Sullana','Financiera Confianza','Ligo Wallet','Otros bancos') then numero_trx else 0 end)ope_in_cce,
sum(case when tipo_transf in ('Recibidas') and banco in ('QR IzipayYa') then numero_trx else 0 end)ope_in_izi,
sum(case when tipo_transf in ('Recibidas') and banco in ('Yape') then numero_trx else 0 end)ope_in_yap,
sum(case when tipo_transf in ('Enviadas') and banco in ('BIM') then numero_trx else 0 end)ope_out_bim,
sum(case when tipo_transf in ('Enviadas') and banco in ('Alfin Banco','BanBif','BBVA','Scotiabank','Consorcio') then numero_trx else 0 end)ope_out_con,
sum(case when tipo_transf in ('Enviadas') and banco in ('Interbank') then numero_trx else 0 end)ope_out_ibk,
sum(case when tipo_transf in ('Enviadas') and banco in ('Caja Arequipa','Caja Huancayo','Caja Ica','Caja Sullana','Financiera Confianza','Ligo Wallet','Otros bancos') then numero_trx else 0 end)ope_out_cce,
--sum(case when tipo_transf in ('Enviadas') and banco in ('Metropolitano') then numero_trx else 0 end)ope_out_met,
--sum(case when tipo_transf in ('Enviadas') and banco in ('QR POS') then numero_trx else 0 end)ope_out_pos,
sum(case when tipo_transf in ('Enviadas') and banco in ('Yape') then numero_trx else 0 end)ope_out_yap,

sum(case when tipo_transf in ('Recibidas') and banco in ('BIM') then monto_transf else 0 end)mto_in_bim,
sum(case when tipo_transf in ('Recibidas') and banco in ('Alfin Banco','BanBif','BBVA','Scotiabank','Consorcio') then monto_transf else 0 end)mto_in_con,
sum(case when tipo_transf in ('Recibidas') and banco in ('Interbank') then monto_transf else 0 end)mto_in_ibk,
sum(case when tipo_transf in ('Recibidas') and banco in ('Caja Arequipa','Caja Huancayo','Caja Ica','Caja Sullana','Financiera Confianza','Ligo Wallet','Otros bancos') then monto_transf else 0 end)mto_in_cce,
sum(case when tipo_transf in ('Recibidas') and banco in ('QR IzipayYa') then monto_transf else 0 end)mto_in_izi,
sum(case when tipo_transf in ('Recibidas') and banco in ('Yape') then monto_transf else 0 end)mto_in_yap,
sum(case when tipo_transf in ('Enviadas') and banco in ('BIM') then monto_transf else 0 end)mto_out_bim,
sum(case when tipo_transf in ('Enviadas') and banco in ('Alfin Banco','BanBif','BBVA','Scotiabank','Consorcio') then monto_transf else 0 end)mto_out_con,
sum(case when tipo_transf in ('Enviadas') and banco in ('Interbank') then monto_transf else 0 end)mto_out_ibk,
sum(case when tipo_transf in ('Enviadas') and banco in ('Caja Arequipa','Caja Huancayo','Caja Ica','Caja Sullana','Financiera Confianza','Ligo Wallet','Otros bancos') then monto_transf else 0 end)mto_out_cce,
--sum(case when tipo_transf in ('Enviadas') and banco in ('Metropolitano') then monto_transf else 0 end)mto_out_met,
--sum(case when tipo_transf in ('Enviadas') and banco in ('QR POS') then monto_transf else 0 end)mto_out_pos,
sum(case when tipo_transf in ('Enviadas') and banco in ('Yape') then monto_transf else 0 end)mto_out_yap,


max(case when tipo_transf in ('Recibidas') and banco in ('BIM') then monto_transf else 0 end)mto_max_in_bim,
max(case when tipo_transf in ('Recibidas') and banco in ('Alfin Banco','BanBif','BBVA','Scotiabank','Consorcio') then monto_transf else 0 end)mto_max_in_con,
max(case when tipo_transf in ('Recibidas') and banco in ('Interbank') then monto_transf else 0 end)mto_max_in_ibk,
max(case when tipo_transf in ('Recibidas') and banco in ('Caja Arequipa','Caja Huancayo','Caja Ica','Caja Sullana','Financiera Confianza','Ligo Wallet','Otros bancos') then monto_transf else 0 end)mto_max_in_cce,
sum(case when tipo_transf in ('Recibidas') and banco in ('QR IzipayYa') then monto_transf else 0 end)mto_max_in_izi,
max(case when tipo_transf in ('Recibidas') and banco in ('Yape') then monto_transf else 0 end)mto_max_in_yap,
max(case when tipo_transf in ('Enviadas') and banco in ('BIM') then monto_transf else 0 end)mto_max_out_bim,
max(case when tipo_transf in ('Enviadas') and banco in ('Alfin Banco','BanBif','BBVA','Scotiabank','Consorcio') then monto_transf else 0 end)mto_max_out_con,
max(case when tipo_transf in ('Enviadas') and banco in ('Interbank') then monto_transf else 0 end)mto_max_out_ibk,
max(case when tipo_transf in ('Enviadas') and banco in ('Caja Arequipa','Caja Huancayo','Caja Ica','Caja Sullana','Financiera Confianza','Ligo Wallet','Otros bancos') then monto_transf else 0 end)mto_max_out_cce,
--sum(case when tipo_transf in ('Enviadas') and banco in ('Metropolitano') then monto_transf else 0 end)mto_max_out_met,
--sum(case when tipo_transf in ('Enviadas') and banco in ('QR POS') then monto_transf else 0 end)mto_max_out_pos,
max(case when tipo_transf in ('Enviadas') and banco in ('Yape') then monto_transf else 0 end)mto_max_out_yap,

max(case when n4_mto_in_tot = 3 then monto_transf_in else 0 end)mto_q3_in_tot,
max(case when n4_mto_out_tot = 3 then monto_transf_out else 0 end)mto_q3_out_tot,

max(case when n4_mto_in_tot = 2 then monto_transf_in else 0 end)mto_q2_in_tot,
max(case when n4_mto_out_tot = 2 then monto_transf_out else 0 end)mto_q2_out_tot

from (
select b.*, 

ntile(4) over (partition by codmes, cif_key order by monto_transf_in)n4_mto_in_tot,
ntile(4) over (partition by codmes, cif_key order by monto_transf_out)n4_mto_out_tot

from 
(
select a.*, 
  
case when tipo_transf in ('Recibidas') then monto_transf else 0 end monto_transf_in,
case when tipo_transf in ('Enviadas') then monto_transf else 0 end monto_transf_out  
  
from (select codmes, transf, tipo_transf, banco, cif_key, cast(cast(trim(numero_trx) as decimal(10,2)) as int)numero_trx, monto_transf from e_perm_aws.t_agg_retail_user_trx_plin) a
) b
)

group by codmes, cif_key




--Validacion duplicidad
select codmes, key_value, count(*)
from datalab_risk_people_banking.t_ed_sd_trx_plin_vars_v2
group by codmes, key_value
having count(*)>1



drop table datalab_risk_people_banking.t_ed_sd_trx_plin_vars_v2_f;
create table datalab_risk_people_banking.t_ed_sd_trx_plin_vars_v2_f as
select distinct a.*, 

(coalesce(ope_in_bim,0)+coalesce(ope_in_con,0)+coalesce(ope_in_ibk,0)+coalesce(ope_in_cce,0)+coalesce(ope_in_izi,0)+coalesce(ope_in_yap,0))trx_in_tot,

(coalesce(ope_out_bim,0)+coalesce(ope_out_con,0)+coalesce(ope_out_ibk,0)+coalesce(ope_out_cce,0)+coalesce(ope_out_yap,0))trx_out_tot,

(coalesce(mto_in_bim,0)+coalesce(mto_in_con,0)+coalesce(mto_in_ibk,0)+coalesce(mto_in_cce,0)+coalesce(mto_in_izi,0)+coalesce(mto_in_yap,0))mto_in_tot,

(coalesce(mto_out_bim,0)+coalesce(mto_out_con,0)+coalesce(mto_out_ibk,0)+coalesce(mto_out_cce,0)+coalesce(mto_out_yap,0))mto_out_tot,

greatest(mto_in_bim, mto_in_con, mto_in_ibk, mto_in_cce, mto_in_izi, mto_in_yap)max_mto_in_tot,
greatest(mto_out_bim, mto_out_con, mto_out_ibk, mto_out_cce, mto_out_yap)max_mto_out_tot

from datalab_risk_people_banking.t_ed_sd_trx_plin_vars_v2 a
