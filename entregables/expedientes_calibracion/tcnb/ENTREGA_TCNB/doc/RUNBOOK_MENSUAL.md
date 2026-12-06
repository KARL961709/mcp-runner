# Runbook mensual — actualizar el macro y scorear el mes nuevo

Dos cosas se actualizan a ritmos distintos. Confundirlas es el error facil.

| qué | cada cuánto | automático |
|---|---|---|
| **IPC observado** del BCRP | mensual, ~1 de cada mes | el cálculo sí; bajar el dato **no** |
| **senda trimestral** proyectada | al salir un Reporte de Inflación | **no**, y hoy no está trazada |

## Cada mes

### 1 · Bajar el IPC

Serie **PN38705PM** (IPC Lima Metropolitana, base Dic.2021 = 100):

    https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN38705PM/json/2018-1/<ano>-<mes>/ing

Guardar como `Data/bcrp_ipc_PN38705PM.tsv`, dos columnas separadas por tab:
`codmes` y `ipc`, una línea por mes, sin cabecera.

**Bajar la serie ENTERA, no solo el mes nuevo.** El BCRP revisa hacia atrás: en
la corrida del 2026-08-14 tenía 41 de 52 meses revisados desde 202201, con
diferencias de hasta 0.518 en nivel. Pegar solo el último mes deja el resto en
un vintage viejo.

### 2 · Refrescar la serie macro

    python Programas/analisis/00b_refresca_macro_bcrp.py Data/bcrp_ipc_PN38705PM.tsv

Recalcula el observado, y **re-ancla la senda proyectada contra el último mes
cerrado**: mide cuánto le erró, corrige entero en el primer mes proyectado y lo
disuelve linealmente en 6. La brecha **se recalcula sola** en cada corrida, no
es un número congelado.

Mirar el aviso que imprime. Si dice que la brecha supera el mayor paso mensual
de la senda, **no alcanza con corregir**: hace falta reemplazar la proyección
con la del último Reporte de Inflación. El umbral no es elegido — sale de la
propia senda.

### 3 · Re-correr la cadena

    cd Programas
    python pipeline/03_macro_ft.py
    python pipeline/05_lambda_mle.py
    python pipeline/06_pit_transformation.py
    python pipeline/08_final_pd_table.py

Sólo hace falta si el mes nuevo entra en Z1 o Z2. Si el maestro no cambió, los
JSON salen con el mismo hash y no se movió nada — conviene comprobarlo.

### 4 · Validar

    python Programas/analisis/valida_e2e.py

### 5 · Regenerar y empujar los SQL

Los generadores leen los JSON y el calendario, así que arrastran solos los
coeficientes y los F nuevos. Verificar antes de empujar y correr el G0.

### 6 · Scorear el mes nuevo

Un tramo más en `sql_prod/03_univ`, con `INSERT INTO`. **Nunca re-correr un
tramo ya corrido**: duplica sus filas sin avisar. Reconciliar con
`sql_val_univ/01_reconciliacion.sql` ante cualquier duda.

## Lo que NO se actualiza solo

La **senda trimestral**. Está anclada en el mes central de cada trimestre con
valores redondos (4.25, 4.56, 4.45, 4.10, 3.65) y los meses intermedios vienen
interpolados con un método que no se pudo reproducir — lineal falla por 0.050
pp, spline cúbica por 0.029, PCHIP por 0.024.

De dónde sale no está trazado: ningún script la genera y el archivo no cita
fuente. Mientras eso siga así, el mes en curso se scorea con un insumo sin
procedencia. Ver `LIMITACIONES.md`.
