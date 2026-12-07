# Transporte privado: tarifas y recargo de feriados — 7 diciembre 2026

## Autorización y alcance

Ernestinho autorizó expresamente esta corrección en producción el 7 de diciembre de 2026. Alcance: la ruta publicada `/transportes/transporte-privado/` en español, portugués brasileño e inglés, y su fuente `transportes/transporte-privado/index.html`.

## Cambios aprobados

- En Região dos Lagos, Costa Verde y Paraty se añadió un aviso debajo de cada tabla: el adicional de R$50 es exclusivamente para feriados, por vehículo, aplica a Sedán/Spin/Doblò y excluye sábados y domingos normales y traslados de aeropuerto.
- En Costa Verde, las rutas desde Barra da Tijuca y Recreio quedaron en R$530 / R$630 / R$780 para Sedán / Spin / Doblò.
- Se actualizaron las dos filas de Costa Verde en el cotizador. No se alteraron las tarifas de aeropuerto ni las demás tarifas publicadas.
- El archivo fuente se sincronizó con las 15 filas y la vigencia que ya aparecían en la versión de producción antes de este cambio, para que el siguiente build no recupere importes anteriores.
- Las copias de hospedaje y los recursos de AP805 quedan fuera del alcance.

## Verificación de producción

Leídos los tres archivos publicados desde Hostinger después de la actualización. En navegador público se comprobó que los tres avisos y las nuevas tarifas aparecen en ES/PT/EN. El cotizador mostró R$630 para Spin y R$780 para Doblò en rutas de Costa Verde. La tarifa de Galeão → Zona Sur permaneció en R$130 / R$170 / R$270.

## Protección

Se actualizó solo la huella del archivo fuente protegido y la excepción de esa ruta para conservar el control de publicación; el snapshot global de Hostinger, el guard de AP805, los archivos de AP805 y el resto del manifiesto no se modificaron.
