---
icon: lucide/circle-help
title: Cuestiones abiertas
description:
    Supuestos sin respuesta en la normativa ni en las consultas de la DGT, con el
    tratamiento que aplica la herramienta y lo necesario para cerrarlos.
---

Esta página recoge los supuestos del extracto que la normativa y las consultas leídas no
resuelven y que afectan a la declaración o a un valor en cartera. Para cada uno se
indica el tratamiento que aplica la herramienta, de forma que el informe sea explícito
sobre el criterio elegido.

## Bibliografía

- DGT, consultas vinculantes
  [V0152-26](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V0152-26),
  [V2117-19](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V2117-19),
  [V1740-17](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V1740-17),
  [V2422-20](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V2422-20),
  [V0778-25](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V0778-25) y
  [V0267-25](https://petete.tributos.hacienda.gob.es/consultas/?num_consulta=V0267-25).
- Ley 35/2006, de 28 de noviembre, del Impuesto sobre la Renta de las Personas Físicas,
  arts. 25.2.b, 26.1.a, 33.5.f, 35, 37.1.a, 37.1.c y 37.1.l.
  [BOE](https://www.boe.es/buscar/act.php?id=BOE-A-2006-20764).
- Real Decreto 1082/2012, de 13 de julio, por el que se aprueba el Reglamento de
  desarrollo de la Ley 35/2003, de 4 de noviembre, de instituciones de inversión
  colectiva, art. 79. [BOE](https://www.boe.es/buscar/act.php?id=BOE-A-2012-9716).
- Agencia Tributaria, _Manual práctico de Renta 2025_, capítulo 11,
  [instituciones de inversión colectiva](https://sede.agenciatributaria.gob.es/Sede/ayuda/manuales-videos-folletos/manuales-practicos/irpf-2025/c11-ganancias-perdidas-patrimoniales/determinacion-importe-ganancias-perdidas-patrimon-especificas/transmisiones-reembolsos-acciones-iic/regimen-general.html)
  y
  [no derivadas de transmisiones de elementos patrimoniales](https://sede.agenciatributaria.gob.es/Sede/ayuda/manuales-videos-folletos/manuales-practicos/irpf-2025/c11-ganancias-perdidas-patrimoniales/determinacion-importe-ganancias-perdidas-patrimon-generales/no-derivadas-transmisiones-elementos-patrimoniales.html).
- Agencia Tributaria, ayuda del modelo 100 de 2025, apartado F2,
  [Acciones admitidas a negociación](https://sede.agenciatributaria.gob.es/Sede/Ayuda/25Presentacion/100/7_6_6_2/ganancias_perdidas_patrimoniales_derivadas_acciones.html)
  e
  [instituciones de inversión colectiva](https://sede.agenciatributaria.gob.es/Sede/Ayuda/25Presentacion/100/7_6_6_2/transmisiones_instituciones_inversion_colectiva.html).

## Supuestos abiertos

- **Conversión automática de divisas**: las consultas sobre acciones en divisa
  (V1740-17, V2422-20, V0152-26) suponen una cuenta abierta en esa moneda (reglas en
  [valores negociados en otra moneda](../01_renta_ahorro/section_4_divisas.md#valores-negociados-en-otra-moneda)).
  La herramienta valora cada orden con los euros que el bróker cargó o abonó, que es el
  importe real del artículo 35 LIRPF. Para cerrarlo hace falta una consulta vinculante
  sobre una cuenta con conversión por orden.
- **Comisión de conectividad con el mercado**: es la tarifa que el bróker cobra por el
  acceso a cada mercado. Ninguna consulta leída la califica como gasto de administración
  y depósito (art. 26.1.a LIRPF, V2117-19) ni como gasto de compra o venta (art. 35
  LIRPF), cuyas reglas se describen en
  [gastos deducibles](../01_renta_ahorro/section_5_rendimientos.md#gastos-deducibles).
  La herramienta no la deduce de la base y solo la resta de la rentabilidad neta real.
  Para cerrarlo hace falta una consulta vinculante que califique la tarifa.
- **Valor de transmisión de una institución de inversión colectiva (IIC) extranjera
  análoga a los fondos cotizados**: el artículo 37.1.c LIRPF y el Manual práctico de
  Renta 2025, capítulo 11, solo remiten a la cotización, o al precio pactado si es
  superior, para los fondos del artículo 79 del Real Decreto 1082/2012 vendidos en bolsa
  (reglas en
  [valores de adquisición y de transmisión](../01_renta_ahorro/section_2_ganancias_perdidas.md#valores-de-adquisicion-y-de-transmision)).
  Ninguna fuente leída dice qué valor se aplica a la venta en bolsa de una IIC
  extranjera análoga, como un ETF extranjero. La herramienta usa el importe real de la
  venta, menos sus gastos (art. 35.2 LIRPF). Para cerrarlo hace falta una consulta
  vinculante sobre la venta en bolsa de un ETF extranjero.
- **Acciones de un mercado de un tercer país en la declaración**: la ayuda del modelo
  100 de 2025 lleva al bloque de acciones las admitidas en los mercados definidos en la
  Directiva 2014/65/UE, y envía las demás al apartado de otros elementos patrimoniales
  (reglas en
  [declaración en el modelo 100](../01_renta_ahorro/section_2_ganancias_perdidas.md#declaracion-en-el-modelo-100)).
  La V0778-25 incluye en el ámbito de los artículos 37.1.a y 33.5.f LIRPF los mercados
  de Estados Unidos que la Decisión de Ejecución (UE) 2017/2320 declara equivalentes. La
  ayuda describe el bloque con las mismas palabras del artículo 37.1.a, pero ninguna
  fuente leída dice expresamente en qué bloque van las acciones negociadas en esos
  mercados, ni las de un mercado sin decisión de equivalencia, como el canadiense. La
  herramienta declara en el bloque de acciones todas las que no son fondos cotizados ni
  SOCIMI, sin mirar el mercado. Para cerrarlo hace falta que la ayuda de Renta WEB o una
  consulta a la AEAT o la DGT diga en qué bloque van esas acciones.
- **Calificación del iShares Bitcoin ETP**: la V0267-25 califica como activo financiero
  un ETC análogo, pero no hay consulta sobre este ISIN (descripción en
  [caso de los valores de deuda](../01_renta_ahorro/section_5_rendimientos.md#caso-de-los-valores-de-deuda)).
  La herramienta trata su transmisión como rendimiento del capital mobiliario (art.
  25.2.b LIRPF), porque lo incluye en su lista cerrada de valores de deuda. Para
  cerrarlo hace falta una consulta vinculante sobre este producto.
- **Promoción de reembolso de comisiones**: un abono por comisiones ya pagadas puede
  considerarse menor gasto de las operaciones (arts. 35.1.b y 35.2 LIRPF) o ganancia
  patrimonial (art. 37.1.l LIRPF). El criterio del Manual sobre las gratificaciones no
  cubre este abono (reglas en
  [abonos del bróker](../01_renta_ahorro/section_5_rendimientos.md#abonos-del-broker)).
  La herramienta lo resta de los costes de transacción más antiguos y avisa del importe
  restado y de lo que sobra. Para cerrarlo hace falta que el bróker confirme por escrito
  el concepto del abono, los costes que reembolsa y el periodo al que corresponde y, con
  esos datos, una consulta a la DGT.
- **NIF de un fondo extranjero en la declaración**: la ayuda del modelo 100 de 2025 pide
  el NIF de la sociedad o del fondo en el bloque de los fondos cotizados (casilla 2225),
  pero no dice qué identificador corresponde a un fondo extranjero. La herramienta deja
  la casilla como «No figura en el extracto» y no propone ningún dato, tampoco el del
  bróker. Para cerrarlo hace falta la ayuda técnica de Renta WEB, el servicio INFORMA o
  una consulta a la AEAT que indique el ejercicio, la casilla y los datos del fondo.

## Límites de los datos

La herramienta solo ve un extracto. No conoce las operaciones realizadas en otros
brókeres, que el artículo 33.5.f LIRPF atribuye al contribuyente y no a la cuenta.
Tampoco conoce el valor de mercado a 31 de diciembre ni las pérdidas de ejercicios
anteriores. El extracto no dice si un producto es una acción, un fondo cotizado o una
SOCIMI, así que la herramienta lo deduce del nombre (_UCITS_ o _ETF_ para los fondos y
_SOCIMI_ para las SOCIMI), que es lo que llevan todos los productos de ese tipo del
extracto. El extracto tampoco trae el NIF de los fondos ni de las SOCIMI, que la
declaración pide en sus bloques.
