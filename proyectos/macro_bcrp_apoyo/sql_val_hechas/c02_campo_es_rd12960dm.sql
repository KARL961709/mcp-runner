-- 02 confirma que mto_cobre_ica_tm_f de e_perm_aws.t_mst_bcrp_rsk es la serie bcrp RD12960DM (cobre - ica, tm.f) que el funnel bn descarto por especifica
with wrk_ref as (
  select cod_mes, cast(valor as double) as valor
  from (values
    ('202507', 16564.000669E0),
    ('202508', 17059.122829E0),
    ('202509', 16271.2389323E0),
    ('202510', 14500.995885E0),
    ('202511', 15028.134452E0),
    ('202512', 15033.505248E0),
    ('202601', 13992.02513E0),
    ('202602', 13277.114209E0)
  ) as v(cod_mes, valor)
)
select count(*) as n_meses_referencia,
count(t.mto_cobre_ica_tm_f) as n_con_dato_banco,
max(abs(cast(t.mto_cobre_ica_tm_f as double) - r.valor)) as max_dif
from wrk_ref r
left join e_perm_aws.t_mst_bcrp_rsk t on cast(t.cod_mes as varchar) = r.cod_mes
