-- 01  Extraccion de direcciones de API Cliente (insumo de 01_geocodificar_api_cliente.py)
-- La geocodificacion usa ubigeo, departamento, provincia, distrito, direccion y manzana; el resto de
-- columnas (identificador de la persona) pasa al cruce con RENIEC.
SELECT *
FROM d_perm_aws.t_dmdireccion_apicliente
WHERE prioridad = 1
  AND tipdoc = 1
  AND direccion IS NOT NULL
  AND TRIM(CAST(direccion AS VARCHAR)) <> ''
