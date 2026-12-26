---
icon: lucide/globe
title: Divisas
description:
    Tributación de las diferencias de cambio en cuentas en divisa, de los valores
    negociados en otra moneda y de las pérdidas por tipo de cambio.
---

Las operaciones en divisa afectan al IRPF de dos formas: por las diferencias de cambio
de los saldos en una cuenta en moneda extranjera y por la compra y venta de valores
cotizados en otra moneda. Esta página recoge el tratamiento legal de cada caso y las
consultas que lo desarrollan.

## Bibliografía

- Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas,
  arts. 14.1.a, 14.2.e, 33.1, 33.5.e, 35 y 49.1.b.
  [BOE](https://www.boe.es/buscar/act.php?id=BOE-A-2006-20764).
- Ley 46/1998, de 17 de diciembre, sobre introducción del euro, art. 36.
  [BOE](https://www.boe.es/buscar/act.php?id=BOE-A-1998-29216).
- DGT, consultas vinculantes
  [V0152-26](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V0152-26),
  [V1740-17](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V1740-17),
  [V2422-20](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V2422-20),
  [V1613-25](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V1613-25) y
  [V0463-21](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V0463-21).

## Saldos en divisa

Las diferencias positivas o negativas de las cuentas en divisas, producidas por la
variación de su cotización, se imputan en el momento del cobro o del pago (art. 14.2.e
LIRPF). Hasta esa conversión no hay ganancia ni pérdida patrimonial.

La conversión de divisas a euros genera una ganancia o pérdida patrimonial, salvo que se
realice en el ámbito de una actividad económica. Su importe es la diferencia entre el
valor de transmisión de la divisa, al tipo de cambio de la conversión, y su valor de
adquisición (V1613-25, que reproduce la V0463-21). Si la divisa procede de intereses
cobrados en esa moneda, su valor de adquisición es el tipo de cambio con que esos
intereses se convirtieron a euros para declararlos (V0463-21). Esa ganancia o pérdida se
integra en el bloque de ganancias y pérdidas patrimoniales de la base del ahorro (art.
49.1.b LIRPF).

!!! note

    La herramienta aplica este criterio a los cambios de divisa del extracto que no van
    unidos a una compra o venta de valores ni al cobro de un dividendo. Casa las
    unidades vendidas con las compradas por orden de antigüedad (FIFO), una cola por
    moneda. Si una conversión vende más unidades de las compradas antes en el extracto,
    calcula la ganancia de las unidades que tienen coste, con la parte proporcional de
    los euros recibidos, y deja fuera con aviso las que no lo tienen. Un cambio de
    divisa al que le falta una de sus dos filas tampoco se calcula, y se avisa. La
    normativa no fija el orden de las unidades.

## Valores negociados en otra moneda

La DGT ha fijado el método para las acciones cotizadas en otra moneda (V1740-17,
V0152-26 y V2422-20):

- La ganancia o pérdida se calcula en la moneda en que están denominadas las acciones,
  con sus valores de adquisición y transmisión.
- La diferencia resultante se convierte a euros al tipo de cambio vigente en la fecha de
  la transmisión.
- Si el resultado en la moneda del valor es cero, no hay ganancia ni pérdida en la
  transmisión de las acciones. La conversión posterior de las divisas a euros se calcula
  aparte, como se describe en [saldos en divisa](#saldos-en-divisa). En la V2422-20
  tampoco hay ganancia ni pérdida por la conversión, porque los dólares se cambian a
  euros al mismo tipo al que se compraron.

!!! note

    La herramienta valora cada compra y cada venta con los euros que el bróker cargó o
    abonó en la orden, que es el importe real del artículo 35 LIRPF. Ninguna consulta
    resuelve si ese criterio es equivalente al de la DGT cuando el bróker convierte
    automáticamente cada orden. Véase [cuestiones
    abiertas](../03_cuestiones_abiertas/section_1_fundamentals.md).

## Pérdidas por tipo de cambio

Las pérdidas por variación del tipo de cambio no se rigen por la regla de los dos meses
de las letras f) y g) del artículo 33.5, sino por el plazo de un año del artículo 33.5.e
LIRPF (V1613-25). Si el contribuyente vuelve a adquirir la divisa dentro del año
siguiente, la pérdida se integra cuando se transmita la divisa de nuevo.

!!! note

    La herramienta no aplica esta regla. Computa la pérdida de cada cambio de divisa en
    el ejercicio en que se produce, aunque se vuelva a comprar la divisa dentro del año.

## Dividendos en moneda extranjera

El artículo 14.1.a LIRPF fija el período en que se imputa el rendimiento, cuando es
exigible. El cambio oficial frente a otras divisas es el que publica para el euro el
Banco Central Europeo (BCE), por sí o a través del Banco de España (art. 36 de la Ley
46/1998). La DGT convierte con ese tipo los intereses cobrados en otra moneda, al cambio
vigente el día en que son exigibles (V0463-21). Ninguna fuente leída lo dice de forma
expresa para los dividendos.

!!! note

    La herramienta convierte el dividendo en divisa con el tipo implícito del cambio de
    divisa de la liquidación del bróker, no con el del BCE del día en que es exigible.
