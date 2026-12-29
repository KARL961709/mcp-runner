# El plan y el estimado de tiempo

El calibrador tiene que saber en qué se mete antes de empezar. El plan se presenta al cerrar P0,
se aprueba con `AskUserQuestion` y se deja en `plan.md`.

## El plan

Cinco bloques, en este orden:

1. **Qué se va a documentar.** Modelo, producto, versión, y qué PD publica la cadena. Sale del
   expediente, no se pregunta: se muestra para confirmar.
2. **Qué capítulos lleva el documento.** La lista del núcleo, más los módulos que el perfil
   encendió, cada uno con la pieza que lo justifica. Y —esto importa tanto como lo anterior— **la
   lista de los que no van, con el motivo**: así el calibrador ve lo que se está dejando fuera y
   puede corregirlo antes, no al final.
3. **Qué falta en el expediente.** De `hallazgos.md`: los roles ausentes, los artefactos de
   gobierno que no viajan, las piezas con señal débil. Para cada uno, qué se pide y a quién.
4. **Qué decisiones habrá que tomar.** El conteo de preguntas previsibles por paso, para que el
   calibrador sepa cuántas veces se le va a interrumpir y pueda reservar el rato.
5. **El estimado**, con su desglose.

## El estimado

**No hay una tabla de tiempos oficiales, así que el skill no inventa una.** El estimado se calcula
sobre cosas que se pueden contar en el expediente, con un rendimiento por unidad que **el
calibrador confirma la primera vez** y que a partir de ahí se reusa.

Los contadores, todos medibles en P1 y P2:

| Contador | De dónde sale |
|---|---|
| capítulos encendidos | el perfil confirmado |
| cuadros y figuras previstos | uno a tres por capítulo, según el mapa de `estructura.md` |
| cifras a reproducir | las que el documento va a publicar, agrupadas por `ev_*.py` |
| criterios `C-XX` sin resolver en el expediente | la Ficha Técnica tras la primera pasada |
| dudas abiertas | `dudas.md` |
| scripts a depurar | el inventario, roles `pipeline` y `script_sql` |

La primera vez que se corre el skill en el equipo, **se pregunta al calibrador cuánto le toma cada
unidad** —redactar un capítulo con sus cuadros, montar y correr un grupo de evidencia, resolver una
duda con el equipo del modelo— y se guarda su respuesta en `assets/rendimientos.yaml`, con quién
la dio y cuándo. El estimado es el producto de contadores por rendimientos, y se presenta así,
desglosado, no como un número redondo.

A partir de la segunda calibración, **se compara lo estimado con lo que de verdad tomó** y se
ajusta el rendimiento, diciéndolo: «la vez pasada estimamos X y tomó Y; ajusto a Z, ¿lo confirmas?».

**Por qué así:** cualquier cifra de horas que el skill traiga de fábrica sería inventada, y una vez
escrita se lee como compromiso. Un estimado construido sobre contadores del propio expediente se
puede discutir pieza por pieza; uno redondo, solo se puede incumplir.

## Lo que mueve el estimado más de lo que parece

Dicho en el plan, porque son las fuentes reales de retraso:

- **Las dudas que dependen de otro equipo.** Una duda que contesta el calibrador tarda minutos;
  una que tiene que contestar el equipo del modelo o Data Engineers tarda lo que tarde esa
  persona. Se cuentan aparte y el plan dice de quién depende cada una.
- **Los artefactos de gobierno que no viajan.** Pedir la Matriz de Fuentes y el Diccionario de
  Datos es un correo, pero el reloj corre fuera del skill.
- **Las cifras que no reproducen.** Si el control previo de evidencia no reproduce la cadena
  contra el expediente, el trabajo deja de ser documentar y pasa a ser diagnosticar. Eso no es
  parte del estimado: se avisa y se vuelve a estimar.
- **Los módulos pesados.** El panel de entidades y el embudo macro son los dos que más cuadros y
  más mediciones traen; cuando el perfil los enciende, se dice en el plan.

## Cómo se presenta

En `plan.md` y en el chat, con el desglose a la vista:

```
Capítulos: 11 del núcleo + 3 módulos (capa dirty, embudo macro, proyector de madurez)
Fuera: panel de entidades (la pendiente se hereda), senda proyectada (no hay meses proyectados)
Evidencia: 9 grupos, 34 cifras
Criterios por resolver: 5 de 16
Dudas abiertas: 7, de las cuales 3 dependen del equipo del modelo
Falta en el expediente: Matriz de Fuentes, Diccionario de Datos

Estimado: <contadores x rendimientos, desglosado>
No incluye: el tiempo de respuesta de terceros, ni diagnosticar si la cadena no reproduce.
```

Y se pregunta si se aprueba, si se recorta el alcance o si se cambia algún rendimiento.
