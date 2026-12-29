# Catálogo de preguntas

La regla cero dice que el skill no decide. Este archivo dice **qué se pregunta, cuándo y cómo**,
para que «preguntar todo» no se convierta en cien preguntas sueltas que el calibrador abandona a
la tercera.

## Cómo se pregunta

- Con `AskUserQuestion`, **en rondas de hasta cuatro**, agrupadas por lo que desbloquean. Una ronda
  por paso; si un paso necesita más de cuatro, se parte en rondas sucesivas y se dice cuántas van.
- Cada pregunta **se sostiene sola**: dice qué se encontró, dónde, y qué cambia según la respuesta.
  El calibrador puede estar mirando solo el cuadro de la pregunta, sin el texto anterior.
- **La recomendación va primero y dicha como recomendación.** Si hay una opción que el expediente,
  el Manual o la prudencia favorecen, va de primera y con el porqué en una línea. Nunca se presenta
  como ya decidida.
- Las opciones son **las reales**, con lo que cada una implica. Si una opción obliga a medir algo
  que todavía no está medido, la opción lo dice.
- La respuesta se registra en `decisiones_del_calibrador.md` con la fecha y quién respondió. Ese
  archivo es la defensa: si Validación pregunta por qué se eligió algo, la respuesta tiene dueño.

## Qué NO se pregunta

Lo que ya tiene fuente. Preguntar lo que está escrito cansa al calibrador y le enseña a responder
sin leer, que es peor que no preguntar.

| No se pregunta | Se hace esto |
|---|---|
| Lo que el Manual fija con su criterio | se aplica y se cita `C-XX, pág. NN` |
| Lo que fija el formato del documento | se aplica; es `cacostat_formato_doc_metodologico` |
| Lo que el expediente ya resolvió | se lee y se cita `archivo:línea` |
| Lo que ya se preguntó y se respondió | se reusa la respuesta registrada |

Si el Manual y el expediente se contradicen, **eso sí se pregunta**: es una divergencia y hay que
declararla.

## P0 · Quién calibra y qué entra

1. **Datos del calibrador.** Nombre y correo, para la portada, el control del documento y la
   bitácora de decisiones. No se infiere del expediente: el `owner` y el `steward` de
   `info_model.json` son del modelo, no de la calibración.
2. **Versión y fecha del documento.** Si reemplaza a una anterior, cuál.
3. **Confirmación de lo leído.** Se muestra lo que salió de `info_model.json` y del `target.sql`
   —modelo, rama, versión, dueño, tier, periodicidad, tabla de score, llaves, cortes, definición
   del objetivo— y se pide confirmar o corregir. **Se muestra, no se pregunta campo por campo.**
4. **El plan y el alcance**, ya con el perfil preliminar: qué capítulos van, cuáles se encienden,
   cuáles no y por qué, con el estimado de tiempo. Se aprueba antes de redactar.

## P1 · Inventario

5. **Falta la Matriz de Fuentes o el Diccionario de Datos.** Opciones: pedirlos al equipo del
   modelo (recomendado: existen, los produce la entrega a MLOps, y traen el rezago por fuente) /
   construirlos desde el SQL del expediente / seguir sin ellos y declararlo como limitación.
6. **Falta un rol entero** (sin SQL del insumo, sin fuentes, sin pipeline). Qué se hace: pedirlo,
   documentar sin él y declarar el hueco, o detener hasta tenerlo.
7. **Hay artefactos que no se sabe si entran al alcance** (versiones anteriores, pruebas,
   cuadernos). Cuáles se documentan y cuáles se declaran fuera.

## P2 · Perfil

8. **Una pregunta por pieza con señal débil o ausente**, con la evidencia que la disparó. Las
   preguntas vienen escritas en `assets/senales_perfil.yaml`, campo `pregunta`.
9. **Confirmación del mapa de capítulos** resultante: los que van, los que no, y por qué.

## P3 · Cadena

10. **Cada discrepancia entre el código y la prosa del expediente.** Se muestran las dos versiones
    con su cita. Manda el código salvo que el calibrador diga lo contrario, y entonces su respuesta
    queda registrada con el motivo.
11. **Cada parámetro que el código fija y el expediente no explica.** De dónde sale, quién lo
    decidió y contra qué alternativa.
12. **Valores que cambian con el mes.** Cuál es el mes del valor publicado y si la serie completa
    viaja en el anexo.

## P4 · Ficha Técnica

13. **El valor adoptado de cada criterio `C-01…C-16`** que no se pueda leer del expediente.
14. **Cada divergencia**: motivo y efecto en la PD. El Manual permite divergir; no permite callarlo.
15. **Los umbrales que el Manual no fija** y hay que declarar con su origen: cortes del error de
    calibración, piso de ruido del shift, floor de ρ con su clase de exposición y fuente normativa,
    mínimo de meses de historia. **Ninguno se escribe sin que el calibrador diga de dónde sale.**

## P5 · Dudas

16. **Todas.** Cada `U1…Un` con qué se rompe si la respuesta es otra. Las que tocan objetivo,
    ventana, llaves o población **bloquean**; el resto siguen y viajan como limitación si no se
    resuelven.

## P6 · Evidencia

17. **Población, ventana y agregación de cada grupo de cifras**, cuando el expediente no las fija
    sin ambigüedad. Es lo que va en el bloque `_meta` de cada JSON y lo primero que mira un
    validador que quiere reproducir.
18. **Qué hacer con una cifra que no se puede reproducir**: medirla de nuevo, citarla por el
    archivo donde vive, o sacarla del documento.

## P7 · Redacción

19. **Al cerrar cada capítulo, sus huecos.** Para cada uno: medirlo, pedirlo o declararlo `L-XX`.
20. **Cada afirmación que no se pudo anclar a un artefacto.** Se reescribe para que sea anclable, o
    se quita. No se deja afirmada sin respaldo.

## P8 · Controles

21. **Cada FALLA**: cómo se corrige. Ninguna sale a Validación sin resolver.
22. **Cada AVISO**: si es real o si es un falso positivo del control. Si es falso positivo
    recurrente, se afina el control y se dice que se afinó.

## P9 · Entrega

23. **Qué se depura y qué se conserva** del pipeline y los scripts. Un comentario que explica una
    decisión del negocio puede valer más en el código que fuera de él: lo decide el calibrador.
24. **Qué hacer si la depuración no reproduce bit a bit.** Nunca se entrega: o se corrige la
    depuración, o se entrega el original. Se pregunta cuál de las dos.
