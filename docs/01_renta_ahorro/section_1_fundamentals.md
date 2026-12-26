---
icon: lucide/calculator
title: Base del ahorro
description:
    Formación de la base del ahorro, compensación de saldos, escala aplicable, deducción
    por doble imposición y pagos a cuenta.
---

La base del ahorro reúne las rentas de capital mobiliario y las ganancias y pérdidas
patrimoniales que la LIRPF integra y compensa entre sí. Esta página describe cómo se
forma la base, cómo se grava y qué son los pagos a cuenta.

## Bibliografía

- Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas,
  arts. 46, 49, 56, 66, 76, 80 y 99.
  [BOE](https://www.boe.es/buscar/act.php?id=BOE-A-2006-20764).
- Ley 22/2009, de 18 de diciembre, por la que se regula el sistema de financiación de
  las Comunidades Autónomas de régimen común y Ciudades con Estatuto de Autonomía y se
  modifican determinadas normas tributarias, art. 46.
  [BOE](https://www.boe.es/buscar/act.php?id=BOE-A-2009-20375).
- Ley 7/2024, de 20 de diciembre, por la que se establecen un Impuesto Complementario
  para garantizar un nivel mínimo global de imposición para los grupos multinacionales y
  los grupos nacionales de gran magnitud, un Impuesto sobre el margen de intereses y
  comisiones de determinadas entidades financieras y un Impuesto sobre los líquidos para
  cigarrillos electrónicos y otros productos relacionados con el tabaco, y se modifican
  otras normas tributarias. Modifica los artículos 66 y 76 de la LIRPF con efectos desde
  el 1 de enero de 2025. [BOE](https://www.boe.es/buscar/act.php?id=BOE-A-2024-26694).
- Real Decreto 439/2007, de 30 de marzo, Reglamento del Impuesto sobre la Renta de las
  Personas Físicas, art. 90.
  [BOE](https://www.boe.es/buscar/act.php?id=BOE-A-2007-6820).
- Agencia Tributaria, _Manual práctico de Renta 2025_, capítulo 12.
  [Integración y compensación de rentas](https://sede.agenciatributaria.gob.es/Sede/ayuda/manuales-videos-folletos/manuales-practicos/irpf-2025/c12-integracion-compensacion-rentas.html).
- Agencia Tributaria, _Manual práctico de Renta 2025_, capítulo 15.
  [Gravamen de la base liquidable del ahorro](https://sede.agenciatributaria.gob.es/Sede/ayuda/manuales-videos-folletos/manuales-practicos/irpf-2025/c15-calculo-impuesto-determinacion-cuotas-integras/gravamen-base-liquidable-ahorro.html).
- Agencia Tributaria, _Manual práctico de Renta 2025_, capítulo 18.
  [Deducción por doble imposición internacional](https://sede.agenciatributaria.gob.es/Sede/ayuda/manuales-videos-folletos/manuales-practicos/irpf-2025/c18-cuota-liquida-resultante-autoliquidacion/deducciones-cuota-liquida-total/deduccion-doble-imposicion-internacional.html).
- Orden HAC/277/2026, de 25 de marzo, por la que se aprueba el modelo de declaración del
  Impuesto sobre la Renta de las Personas Físicas del ejercicio 2025, casilla 0588.
  [BOE](https://www.boe.es/buscar/doc.php?id=BOE-A-2026-7041).
- Agencia Tributaria, tabla de convenios para evitar la doble imposición, y Convenio
  entre España y Estados Unidos, art. 10, en la redacción del Protocolo de 2013 vigente
  desde el 27 de noviembre de 2019.
- DGT, consultas vinculantes
  [V0080-20](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V0080-20),
  sobre el tope del convenio en la deducción por doble imposición internacional, y
  [V3061-13](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V3061-13),
  sobre la devolución del exceso de retención en el país de origen.

## Introducción

La **base imponible del ahorro** es el saldo positivo de dos bloques (art. 49.1 LIRPF).
El primero integra y compensa, entre sí, los rendimientos del capital mobiliario del
artículo 46 LIRPF. El segundo hace lo mismo con las ganancias y pérdidas patrimoniales
del mismo artículo. Cada bloque se calcula por separado en cada período impositivo y el
resultado de ambos se suma.

## Compensación entre bloques

Cuando un bloque arroja saldo negativo, este se compensa con el saldo positivo del otro
bloque, con el límite del 25 por ciento de ese saldo positivo (art. 49.1 LIRPF). El
saldo negativo que no se compensa en el ejercicio se traslada a los cuatro años
siguientes, en el mismo orden, y en la cuantía que permita cada uno de ellos (arts. 49.1
y 49.2 LIRPF). Transcurrido ese plazo, el saldo no puede aplicarse.

El Manual práctico de Renta 2025 (capítulo 12) ordena la compensación en dos fases:

1. **Saldos del propio ejercicio**: cada bloque se integra con sus partidas. Si uno
   queda en negativo, compensa al positivo del otro con el límite del 25 por ciento.
2. **Saldos negativos de los cuatro ejercicios anteriores**: cada uno se compensa
   primero con el saldo positivo que queda en su propio bloque. El resto se compensa con
   el saldo positivo que queda en el otro bloque. Esta compensación comparte con la de
   la fase anterior el límite del 25 por ciento del saldo positivo del otro bloque,
   medido antes de cualquier compensación.

!!! note

    El Manual no fija un orden entre los saldos negativos de distintos ejercicios. La
    herramienta aplica primero los más antiguos. El
    [cálculo del ejercicio](../04_herramienta/section_1_tratamiento_extracto.md#calculo-del-ejercicio)
    describe qué saldos recoge la sección «Saldos negativos pendientes de compensar» del
    informe.

## Escala del ahorro

La escala se aplica a toda la base liquidable del ahorro. De esa cuota se resta la que
resulta de aplicar la misma escala a la parte del
[mínimo personal y familiar](section_6_cuota_declaracion.md#minimo-personal-y-familiar)
que corresponde a la base del ahorro (arts. 56.2, 66.1 y 76 LIRPF, y Manual, capítulo
15). Los tipos se aplican por tramos según la escala del artículo 66 LIRPF, para el
Estado, y la del artículo 76, para las comunidades autónomas. Ambos artículos recogen la
misma escala, de modo que la cuota íntegra del ahorro es la suma de las dos cuotas:

| Base liquidable del ahorro (tramo) | Tipo estatal | Tipo autonómico | Tipo total |
| ---------------------------------- | ------------ | --------------- | ---------- |
| Hasta 6.000 euros                  | 9,5 %        | 9,5 %           | 19 %       |
| De 6.000 a 50.000 euros            | 10,5 %       | 10,5 %          | 21 %       |
| De 50.000 a 200.000 euros          | 11,5 %       | 11,5 %          | 23 %       |
| De 200.000 a 300.000 euros         | 13,5 %       | 13,5 %          | 27 %       |
| Más de 300.000 euros               | 15 %         | 15 %            | 30 %       |

Las comunidades autónomas de régimen común no pueden regular los tipos autonómicos del
ahorro (art. 46.2.a de la Ley 22/2009), así que la escala es la misma en todas ellas.
Esta escala rige desde el 1 de enero de 2025 (Ley 7/2024). Las rentas de ejercicios
anteriores se gravaron con la escala vigente entonces.

## Deducción por doble imposición internacional

Cuando la base incluye rendimientos o ganancias gravados en el extranjero, se deduce la
menor de dos cantidades: lo satisfecho en el extranjero por un impuesto análogo y el
tipo medio efectivo aplicado a la parte de la base gravada allí (art. 80.1 LIRPF). El
tipo medio se obtiene dividiendo la cuota líquida total entre la base liquidable, con
dos decimales, y se calcula por separado para las rentas generales y para las del ahorro
(art. 80.2 LIRPF). Para el ahorro, el Manual (capítulo 18) toma la parte de la cuota
líquida total que corresponde a la cuota íntegra del ahorro y la divide entre la base
liquidable del ahorro. Ese capítulo no dice si el tipo se redondea. Su ejemplo da un
tipo general del 17,10 por ciento para un cociente de 17,1088, es decir, corta a dos
decimales, como el capítulo 15 dice de los tipos medios de gravamen general estatal y
autonómico. La deducción se consigna en la casilla 0588 del modelo de 2025 (Orden
HAC/277/2026).

El artículo 80.1.a LIRPF toma lo efectivamente satisfecho en el extranjero, sin un tope
propio para la retención en origen. El tope lo fija el convenio de doble imposición con
cada país, porque el impuesto extranjero deducible no puede superar lo que el convenio
permite gravar al país de origen (V0080-20). Para los dividendos de cartera, el convenio
con Estados Unidos fija el 15 por ciento. La parte retenida por encima del tope del
convenio no da derecho a deducción y se reclama al país de origen (V3061-13).

!!! note

    La herramienta limita la retención admisible al 15 por ciento de cada dividendo
    extranjero, el tipo del convenio con Estados Unidos, sin comprobar los demás países
    uno a uno, y el informe nombra cada país en que se ha usado sin verificar. El país
    es el que indican las dos primeras letras del ISIN.

    El límite del artículo 80.1.b LIRPF se calcula con el tipo medio de la cuota
    estimada del ahorro, que es esa cuota dividida entre la base del ahorro. La
    herramienta corta ese tipo a dos decimales, sin redondear. Sin base general ni otras
    deducciones en la cuota, la fórmula del Manual se reduce a ese cociente. Ese tipo se
    aplica al importe íntegro de los dividendos extranjeros, sin superar la base del
    ahorro. La cuota estimada aplica la escala a toda la base sin descontar el mínimo
    personal y familiar, por lo que el límite puede diferir del de la declaración. El
    informe muestra la casilla 0588 cuando la deducción es mayor que cero, y aparte la
    retención admisible que este límite deja sin deducir.

## Pagos a cuenta

Las retenciones y los ingresos a cuenta son pagos a cuenta del impuesto (art. 99 LIRPF).
Para los rendimientos del capital mobiliario, la retención es el 19 por ciento de la
base de retención (art. 90 RIRPF). Su descuento de la cuota y la devolución del exceso
se describen en
[pagos a cuenta y devolución](section_6_cuota_declaracion.md#pagos-a-cuenta-y-devolucion).

!!! note

    La retención practicada en un país extranjero no es un pago a cuenta del IRPF
    español. Solo da derecho a la deducción del artículo 80 LIRPF.

La regla de los dos meses, que puede retrasar la integración de una pérdida, se trata en
la página de la [regla de los dos meses](section_3_regla_dos_meses.md).
