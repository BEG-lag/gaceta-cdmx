# Términos de uso y robots.txt de la fuente

Revisión hecha el 14 de diciembre de 2026, antes de escribir el archivador (Paso 0). Aplica a
`data.consejeria.cdmx.gob.mx`, donde la Consejería Jurídica y de Servicios Legales de la Ciudad de
México publica la Gaceta Oficial de la Ciudad de México.

Esta nota describe lo que dicen el sitio y su `robots.txt`; no constituye opinión legal. Si el uso
que vas a darle a los datos depende de esta interpretación, valídalo con la Consejería Jurídica.

## Resultado

**Sin restricción para este proyecto.** El `robots.txt` no bloquea las rutas que usa el archivador
y los términos del sitio otorgan sus contenidos y datos bajo una licencia abierta que permite
copiarlos, transformarlos y redistribuirlos, incluso con fines comerciales, con la obligación de
atribuir el origen al Gobierno de la Ciudad de México.

## robots.txt

`https://data.consejeria.cdmx.gob.mx/robots.txt` es el archivo por defecto de Joomla:

```text
User-agent: *
Disallow: /administrator/
Disallow: /cache/
Disallow: /cli/
Disallow: /components/
Disallow: /images/
Disallow: /includes/
Disallow: /installation/
Disallow: /language/
Disallow: /libraries/
Disallow: /logs/
Disallow: /media/
Disallow: /modules/
Disallow: /plugins/
Disallow: /templates/
Disallow: /tmp/
```

El archivador sólo usa dos rutas, ninguna bloqueada:

| Ruta | Para qué | ¿Bloqueada? |
| --- | --- | --- |
| `/BusquedaGaceta/` (`operation/BusquedaGaceta.zul` y `zkau`) | buscador oficial: qué PDF se publicó cada día | No |
| `/portal_old/uploads/gacetas/*.pdf` | el PDF de cada Gaceta, para leer su índice | No |

`www.consejeria.cdmx.gob.mx/robots.txt` responde vacío (200 sin contenido), así que tampoco
restringe nada.

## Términos y condiciones

Página: <https://www.consejeria.cdmx.gob.mx/terminos-y-condiciones> (versión 1.0, "actualizado al 1
de septiembre de 2016"). Lo relevante, en paráfrasis:

- **Información pública.** Con base en el artículo segundo de la Ley de Transparencia, Acceso a la
  Información Pública y Rendición de Cuentas de la Ciudad de México, la información generada o en
  posesión de los sujetos obligados es pública y un bien común de dominio público.
- **Licencia.** Todos los contenidos y datos del sitio se otorgan bajo la *Licencia de Gobierno
  Abierto de la Ciudad de México* (LGACDMX), que el propio texto califica de licencia abierta y
  equipara, para efectos internacionales, a Creative Commons Attribution 4.0.
- **Permite** usar los datos para fines públicos o privados; copiarlos, modificarlos, hacer
  trabajos derivados, publicarlos y transformarlos a cualquier formato; compartirlos y
  distribuirlos por cualquier medio; y explotarlos, incluso con carácter comercial.
- **Obliga** a atribuir el origen de los contenidos y datos al Gobierno de la Ciudad de México y,
  cuando sea posible, a enlazar la licencia.
- **Prohíbe** falsear o manipular maliciosamente la información y usarla para transgredir leyes o
  derechos de terceros.
- **Datos personales.** Quedan fuera de la licencia los datos que identifiquen a una persona, en
  términos de la ley local de protección de datos personales.

Además, el artículo 14, fracción VIII, de la Ley Federal del Derecho de Autor excluye de la
protección los textos legislativos, reglamentarios, administrativos y judiciales.

## Cómo cumple el proyecto

- **Atribución.** README, `DATA-LICENSE.md` y el pie del sitio dicen que los datos vienen de la
  Gaceta Oficial de la Ciudad de México, publicada por la Consejería Jurídica y de Servicios
  Legales del Gobierno de la Ciudad de México, y enlazan los términos y la licencia. Por eso los
  datos **no** se dedican al dominio público (CC0) como en `dof-diario`: se redistribuyen bajo la
  LGACDMX con atribución, y sólo lo que agrega el proyecto (esquema, índices, estadísticas) va en
  CC0.
- **Sin manipulación.** Se guardan los títulos tal como los imprime el índice de cada Gaceta y cada
  renglón liga al PDF oficial y a su página. Las diferencias detectadas entre el buscador y el PDF
  (por ejemplo, el número de ejemplar) se conservan las dos, sin elegir en silencio.
- **Datos personales.** Sólo se archiva el índice (dependencia, título, página), no el contenido
  de los PDF. Los índices de *Edictos* y de la *Sección de avisos* pueden nombrar a particulares,
  personas morales o expedientes, porque así se publicaron en la Gaceta; no se agregan datos de
  ninguna otra fuente.
- **Cortesía con el servidor.** Una petición a la vez, al menos un segundo entre peticiones,
  reintentos con espera exponencial, un `User-Agent` que identifica al proyecto, y cada PDF se
  descarga una sola vez (las corridas siguientes reutilizan lo ya leído). Los anexos no se
  descargan.

## Un detalle técnico del sitio

El servidor envía su certificado con un intermedio equivocado (manda el de RapidSSL en lugar del
de Let's Encrypt que lo firmó). Los navegadores lo reparan solos; Python no. El archivador no
desactiva la verificación: incluye los intermedios públicos de Let's Encrypt (`certs/`) y, si
hiciera falta otro, lo descarga de la liga AIA del propio certificado, que debe encadenar a una
raíz de confianza.
