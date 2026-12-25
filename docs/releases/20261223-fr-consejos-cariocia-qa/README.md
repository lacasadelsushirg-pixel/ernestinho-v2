# Continuación FR Consejos — 23 diciembre 2026 (Río)

Se recuperan 3 candidatas de PR #127 desde las vistas previas reales en Hostinger, comparando el texto español vigente con el francés sin resumir. No desplegar la rama histórica ni alterar páginas protegidas. Producción fuente: 1196 ES, 1196 PT, 1196 EN en sitemap raíz; 190 FR en sitemap separado, 1006 equivalentes ausentes (no es conteo de indexación Google). Experiencias 27 rutas y transportes 13 rutas FR ya figuran en sitemap.

## Cambios nuevos
- Maletas, rodízio, souvenirs: se restaura el widget Carioc-IA íntegro de la ficha FR de helicóptero (publicada), bootstrap FR y valores data-ec-* de atributos traducidos. Se conserva noindex mientras no se supere QA.
- Imagen hero de maletas Cloudinary HTTP 401: en la candidata se utiliza la foto de maletas original ya presente en el artículo (HTTP 200). No se cambia ningún archivo de foto, ni página española ni recurso global.
- Todos los CSS/JS e imágenes inline comprobados por HEAD HTTP 200, excepto hero original 401; se conservan enlaces a ES donde todavía no hay versión FR pública. 9 versiones hermanas ES/PT/EN: HTTP 200. No se altera la información comercial ni se añade contenido inventado.
- Candidatas subidas a ruta nueva, sin overwrite: https://www.ernestinhocarioca.com.br/fr-qa-consejos-cariocia-20261223/fr/consejos/{maletas-rio,rodizio,souvenirs}/ . Las 3 devuelven HTTP 200 y SHA-256 exacto frente al archivo en Hostinger, con noindex, lang FR y widget presente. No están aún en la ruta pública definitiva ni en sitemap.
- El navegador remoto falló con ERR_HTTP2_PROTOCOL_ERROR y el entorno local devuelve HTTP 503 en acceso directo. No afirmar QA visual/responsive ni widget funcional; el runtime común de conocimiento aún anuncia ES/PT/EN (confirmar comportamiento FR antes de promoción). No se enviaron mensajes a clientes ni se modificó el asistente compartido.

## Próxima acción
Verificar rendering real a 390/1440, selector/WhatsApp/widget sin envío, fotos y enlaces, y conseguir aprobación específica si resulta necesario modificar las fichas hermanas protegidas (maletas y rodizio ES están en snapshot). Preparar alta incremental reversible de las tres rutas FR, enlaces del índice Consejos y sitemap FR cuando se confirme QA. No modificar el guard/manifiestos ni hacer build/deploy global. Mantener la ruta QA noindex; para la definitiva usar index,follow solo cuando sea apta. Verificar alternantes recíprocos sin tocar páginas protegidas sin autorización; no confundir sitemap con indexación real de Google.

## Reproducibilidad
plan.json contiene hashes de previews y candidatas. prepare.py usa los 3 HTML de QA previo y el widget FR de la ficha helicóptero del servidor como inputs; los HTML candidatos exactos se conservan en este directorio. No ejecutar como despliegue.
