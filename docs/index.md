---
icon: lucide/house
title: Inicio
description:
    Normativa del IRPF y de las obligaciones informativas que afectan a las inversiones
    en valores negociados, con sus referencias.
hide_table_of_contents: true
slug: /
---

Esta documentación reúne la normativa que determina cómo se declaran en España las
inversiones en valores negociados. Solo recoge lo que afecta a esas inversiones, con la
referencia exacta de cada artículo, consulta o enlace oficial. Sirve de base a la
herramienta `degiro-renta`, que calcula la base del ahorro a partir del extracto de un
bróker.

!!! warning "Información general"

    Este documento resume la normativa vigente a fecha de noviembre de 2026. No
    constituye asesoramiento fiscal. La aplicación de un caso concreto corresponde a la
    Administración tributaria o a un asesor fiscal.

## Abreviaturas

| Abreviatura | Norma o entidad                                                                                                                        |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| LIRPF       | Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas.                                                  |
| RIRPF       | Real Decreto 439/2007, de 30 de marzo, Reglamento del Impuesto sobre la Renta de las Personas Físicas.                                 |
| RGGI        | Real Decreto 1065/2007, de 27 de julio, Reglamento General de las actuaciones y los procedimientos de gestión e inspección tributaria. |
| LGT         | Ley 58/2003, de 17 de diciembre, General Tributaria.                                                                                   |
| DGT         | Dirección General de Tributos.                                                                                                         |
| AEAT        | Agencia Estatal de Administración Tributaria.                                                                                          |

## Mapa del informe

| Sección o avisos del informe                                  | Página                                                                                                                                                                                                                                            |
| ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Avisos «Extracto»                                             | [Tratamiento del extracto](04_herramienta/section_1_tratamiento_extracto.md).                                                                                                                                                                     |
| Avisos «Regla de los dos meses (arts. 33.5.f y 25.2.b LIRPF)» | [Tratamiento del extracto](04_herramienta/section_1_tratamiento_extracto.md#operaciones-de-valores).                                                                                                                                              |
| Avisos «Otros importes abonados»                              | [Rendimientos del capital mobiliario](01_renta_ahorro/section_5_rendimientos.md#abonos-del-broker).                                                                                                                                               |
| Avisos «Modelo 720»                                           | [Modelo 720](02_otras_obligaciones/section_1_modelo_720.md#que-hace-la-herramienta).                                                                                                                                                              |
| Ventas del ejercicio · Acciones, · ETF y · SOCIMI             | [Ganancias y pérdidas patrimoniales](01_renta_ahorro/section_2_ganancias_perdidas.md#declaracion-en-el-modelo-100).                                                                                                                               |
| Transmisión de activos financieros (art. 25.2.b LIRPF)        | [Rendimientos del capital mobiliario](01_renta_ahorro/section_5_rendimientos.md#transmision-de-activos-financieros).                                                                                                                              |
| Regla de los dos meses (arts. 33.5.f y 25.2.b LIRPF)          | [Regla de los dos meses](01_renta_ahorro/section_3_regla_dos_meses.md).                                                                                                                                                                           |
| Ganancias y pérdidas por cambio de divisa                     | [Divisas](01_renta_ahorro/section_4_divisas.md#saldos-en-divisa).                                                                                                                                                                                 |
| Dividendos cobrados                                           | [Rendimientos del capital mobiliario](01_renta_ahorro/section_5_rendimientos.md#dividendos).                                                                                                                                                      |
| Intereses de la cuenta                                        | [Rendimientos del capital mobiliario](01_renta_ahorro/section_5_rendimientos.md#intereses-y-cuentas).                                                                                                                                             |
| Operaciones excluidas por no tener contravalor en EUR         | [Tratamiento del extracto](04_herramienta/section_1_tratamiento_extracto.md#operaciones-de-valores).                                                                                                                                              |
| Otros importes abonados                                       | [Rendimientos del capital mobiliario](01_renta_ahorro/section_5_rendimientos.md#abonos-del-broker).                                                                                                                                               |
| Deducción por doble imposición internacional (art. 80 LIRPF)  | [Base del ahorro](01_renta_ahorro/section_1_fundamentals.md#deduccion-por-doble-imposicion-internacional).                                                                                                                                        |
| Saldos negativos pendientes de compensar (art. 49 LIRPF)      | [Base del ahorro](01_renta_ahorro/section_1_fundamentals.md#compensacion-entre-bloques).                                                                                                                                                          |
| Resumen fiscal                                                | [Base del ahorro](01_renta_ahorro/section_1_fundamentals.md), [cuota y obligación de declarar](01_renta_ahorro/section_6_cuota_declaracion.md) y [cálculo del ejercicio](04_herramienta/section_1_tratamiento_extracto.md#calculo-del-ejercicio). |

El [tratamiento del extracto](04_herramienta/section_1_tratamiento_extracto.md) recoge
qué hace la herramienta con cada fila del extracto.

## Alcance

Las reglas corresponden a la LIRPF consolidada a fecha de noviembre de 2026, con la
escala del ahorro vigente desde el ejercicio 2025, que la herramienta aplica a todos los
ejercicios. Las cuestiones que la normativa o la doctrina administrativa no resuelven
aparecen en las [cuestiones abiertas](03_cuestiones_abiertas/section_1_fundamentals.md),
junto con el tratamiento que aplica la herramienta.

La herramienta no calcula:

- La base general, el mínimo personal y familiar y las deducciones distintas de la de
  doble imposición internacional.
- El Impuesto sobre el Patrimonio.
- Las pérdidas de ejercicios anteriores que no consten en el extracto.
- Las compras y ventas realizadas en otros brókeres o en otras cuentas.
- El valor de mercado a 31 de diciembre, que el modelo 720 necesita.
