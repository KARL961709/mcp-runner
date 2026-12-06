# MANIFIESTO TC_VC sin datos (2026-12-04)

Origen: TC VC.zip (730,324,911 bytes, sha256 d5e3fff754a6f8aaeec3ece65e4651151954692a31f22d2536d510d0e0054e04)
Cada archivo incluido es copia byte a byte del original (sha256 abajo). Excluido: data fila a fila,
salidas de Athena, .git, bytecode, temporales de Office y zips anidados con parquet.

## Incluidos (41)

sha256  bytes  ruta
09616e65a02e8d38f31b8d3ff24d121865d0be6964d7bc2c44654aa12b85c974  182863  TC VC/01_Reproceso_tc_rd_m2.sql
b83ac7348bc816109ce9c0410052267cef50812c77201e0f0e5488aa9cd2d309  2475  TC VC/02_Reproceso_tc_rd_m2_tipcliente.sql
6df581c802d0c0d6801448225ef3b3a1d1c593ddcab15eddc1b55286c55394e7  39708  TC VC/03_Logica_nodos_vc.sql
1e9f2286a5687e03ef26bb97d533f3fb21b239e5d9b91097217aa1d50ba14d1a  2868  TC VC/04_Reproceso_tc_rd_m2_nodos_vc.sql
1e3131d1be3ee3718998747ca22cf20db4fdb843ab70e7ad56c8b749b5836d8a  3756  TC VC/calibracion/config_tcvc.py
84b9e46b4d2786a1a4f1117edc406852fd3b0c86a12507eaaad6a6e5e5c346f1  376  TC VC/calibracion/outputs/csv/celdas_coef.csv
6af32aecb22f88dc7326960e7f07d7326a757cff62b942aa863bbc32ab2fe146  8617  TC VC/calibracion/outputs/csv/coef_ft_mes.csv
ebefc1c5dead810d6ffa4014d0d8cbf168571987027d854fcb90360cf248b8f5  13699  TC VC/calibracion/outputs/csv/coef_iso_tc.csv
3f41da1b35e7ba5396328fbd2f399ee02a3fd904ce217c08e8e93d12ae187b70  294  TC VC/calibracion/outputs/csv/lra_celdas.csv
547c3c5f2e9244f7511e6c528dbb67b69c7b9c9eefd95426847c6eb67f180108  3203  TC VC/calibracion/outputs/csv/rd_hist_ibk.csv
17cea003609e40af137f80a0ce2f06af085ac01c53ae74b3bf8e841734486d9c  3045  TC VC/calibracion/outputs/csv/rd_ibk_serie.csv
3b5ef0e1e75a23f9454c1d59136d7b34fd00f35328ba05ffc8a777da23aac69f  1544  TC VC/calibracion/outputs/csv/rd_sistema_serie.csv
d21de892353eae07bdd0876ad1c31bab91eaa26f7f1b7b1090669962b9324304  14460  TC VC/calibracion/outputs/dirty_final_tc.html
75369e34336e39936d631bf741a40a02d3742ce93a1ed65af30c7e200678e421  13902  TC VC/calibracion/outputs/dirty_lam1_tc.html
3a8013029143d4512ba04e631fe2917b7ddbac25b966754c673a37c0a8e07197  14439  TC VC/calibracion/outputs/dirty_step_tc.html
a15097e66fcd888033f4377bfbf7704ca56aed2acf4ef45bbcd3348f50aa0b1f  13377  TC VC/calibracion/outputs/dirty_tc.html
dc2a00c1467fa4ff05e820557b126cb180ca6a078bc000f227cbae7d04cae7af  11442  TC VC/calibracion/outputs/gen_dirty_final_tc.py
bb831c69b68253fe7a19f4f6bcbd86c5fbb3f3057853cb3c903fab43f6af8724  10726  TC VC/calibracion/outputs/gen_dirty_lam1_tc.py
d4165bd0036f1a71d4ebeb485e9678758fd62ed163c6b38e110a5c114d3a0e18  11106  TC VC/calibracion/outputs/gen_dirty_step_tc.py
a3cf1b073bd252132261f7c716fada737c133665a56fbaade949d8880cbd54b9  9873  TC VC/calibracion/outputs/gen_dirty_tc.py
018258f20f51499acd0bb427bd9571a9d4b88f3d056fe8db2754b81a585d41c3  9537  TC VC/calibracion/outputs/gen_pdrd_tc.py
23cec56db5b5077d0f94f56bdab634fc4f66bb71d52bc70ec39418ff95f280dc  9595  TC VC/calibracion/outputs/gen_vistas_tc.py
c34d56ac3ddb49d68de39f2f89f8ce0b8c38957c0d95962608713422b0f6d7d1  1048  TC VC/calibracion/outputs/json/benchmark_calib.json
87aa94f93819d9404327c0d350d2028fcd8786069f9abf314ba8dc237b93afc9  1856  TC VC/calibracion/outputs/json/coeficientes_finales.json
a6ad0e1c84f8e602eb6806251333b1947584709c8d4483c0ece36ae3f4241b7c  831  TC VC/calibracion/outputs/json/lambda_analysis.json
fc143e0f800f7b22ae368e8eeb1493c4ec722f936196d59c0daefbc3a3a4b8fe  208  TC VC/calibracion/outputs/json/macro_rho.json
458515e594653e39b3228bdda7cd112bee97a340dc9dd26adcd23070f9cc3b2f  1509  TC VC/calibracion/outputs/json/seleccion_bv.json
ede386a88ca76e35059d2e8e1cf035d30e3b715ba7da1bb9f4340f222b6d512c  8787  TC VC/calibracion/outputs/pdrd_tc.html
b1511084f1a7571995b06eabaad7ce28a29dab6320db6bc88a7c1ba542347fd3  15274  TC VC/calibracion/outputs/vistas_tc.html
021a3b4076c6afe655100fb7b423a2e0bbdfa607d5648a8ecc52fefec0c0cf25  4553  TC VC/calibracion/pipeline/01_insumos_lra_cal.py
093d22e26f72c656fff7db3be0fdd8c952040079cab0e7c7d8bda03e771f8c6a  3992  TC VC/calibracion/pipeline/02_macro_rho.py
cdaba45fa0db59e9c451fa4796e8de31561f71d0e75d737984d5e2e999dcb677  4493  TC VC/calibracion/pipeline/02b_lambda.py
e82842bf0106dcb98de0ef9dacde2154df421103b5fdbe01cd0c4edf36e8f93a  4649  TC VC/calibracion/pipeline/03_pit.py
4c9409ec4daa4c031326cde9f6985bea6fbb04545827577cbb6ca020498f853c  2934  TC VC/calibracion/pipeline/04_dirty.py
005d2da76d8547cb123f407eb762082a44f047f343c9558d798c077e0cb447aa  6459  TC VC/calibracion/pipeline/05_seleccion_bv.py
fb6e1e2c4a3516a58e299c62e381be7bd24aa9fadc504ab94ad9ad9de8f1b539  3833  TC VC/calibracion/pipeline/06_moc.py
31d76938117dba2b66376721bbcbb935c888bcbbb4e8a66759cdee4c02a6c8cb  7048  TC VC/calibracion/pipeline/gen_altas_tc_cal.py
f2cd4901fd4338773375c56413d3bed5769166893ce34ee05af40158cd7ecca1  5103  TC VC/calibracion/src/calibradores.py
b14efea02812f35088449eeb89a03dd4a9a7ab35c35a144c786cef5b459701ab  1592  TC VC/calibracion/src/reg.py
319cd057e1c6c1a96fb567b37f1026088cfee1f95733decc0cf85bc49f3240bb  2931  TC VC/config/ACUERDOS.md
aab608fc25e1adda90fede073136f5c400a530ae192d8c60bf16b0602b91be4a  8793  TC VC/config/manifest_N1.md

## Excluidos (19, 20.5 MB)

bytes  motivo  ruta
2818  bytecode  TC VC/calibracion/__pycache__/config_tcvc.cpython-312.pyc
34382  data (.parquet)  TC VC/calibracion/data/panel_tcvc.parquet
12485  bytecode  TC VC/calibracion/src/__pycache__/calibradores.cpython-312.pyc
9544761  zip anidado con 9 salidas de Athena en parquet (fit fila a fila)  TC VC/tcvc_fit.zip
1236186  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_fit/20260901_131109_00088_6mh67_05fd4913-24d5-41aa-ad3f-65cb77852cd8
1173380  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_fit/20260901_131109_00088_6mh67_16142bfe-838f-4899-bff0-6cfdcddc8061
1184119  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_fit/20260901_131109_00088_6mh67_3cd5d5fd-5664-43bf-a043-9750a137cf0f
1062970  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_fit/20260901_131109_00088_6mh67_5b30d5ca-285a-4536-96b2-08ee3ffa1ff5
1184371  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_fit/20260901_131109_00088_6mh67_6725709f-c80a-48d0-84cf-9143d3e1866b
1244421  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_fit/20260901_131109_00088_6mh67_bec3a21b-e507-44bc-ad6e-833206c47c63
1216427  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_fit/20260901_131109_00088_6mh67_bfc824b2-b677-4a0f-be8a-27984eb5aeda
1293004  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_fit/20260901_131109_00088_6mh67_e2f9a48d-5efe-4969-9b8a-ab9e7599cb0c
1226045  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_fit/20260901_131109_00088_6mh67_e7117fef-3052-4d3e-bb3a-35de511ee0a2
10272  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_panel/20260901_132234_00241_ykhp8_37c0d4e9-9e75-4c6d-b0d2-514ac60fddb8
8113  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_panel/20260901_132234_00241_ykhp8_b6f9bd9e-c7fb-4c64-a15b-d531f5b64fc4
12937  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_panel/20260901_132234_00241_ykhp8_ed00b706-042e-40d5-972d-6a030c11a6a1
12967  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_panel/20260901_133344_00304_cguuc_99cdde9d-da26-4631-b47b-91010c41a41e
10165  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_panel/20260901_133344_00304_cguuc_a85509a3-e33c-483d-ba01-c808faaa2d2a
8205  salida de Athena (fila a fila)  TC VC/tcvc_fit/tcvc_panel/20260901_133344_00304_cguuc_cbc35667-cb07-4376-bc84-1f96dfbe4790
