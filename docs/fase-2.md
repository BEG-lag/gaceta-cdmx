# Fase 2: leyes locales en Markdown versionado

Decisión del 14 de diciembre de 2026: **la fase 2 va en un repositorio aparte, `leyes-cdmx`**, con
el formato de [`leyes-mx`](https://github.com/BEG-lag/leyes-mx). Este repo (`gaceta-cdmx`) se queda
con el índice de la Gaceta.

Leyes de arranque:

| Ley | Por qué |
| --- | --- |
| Código Civil para el Distrito Federal | arrendamiento, contratos, sucesiones |
| Ley del Notariado para la Ciudad de México | función notarial |
| Ley Registral para la Ciudad de México | Registro Público de la Propiedad y de Comercio |
| Ley de Cultura Cívica de la Ciudad de México | faltas cívicas, juzgados cívicos |

## Por qué separarlo

1. **En `leyes-mx` el historial de git es el producto.** Cada reforma es un commit fechado el día de
   su publicación, de modo que `git log`, `git diff` y `git blame` sobre `leyes/ccdf.md` cuentan la
   historia de la ley. Aquí el robot hace hasta dos commits de datos al día; mezclados, el historial
   de cada ley quedaría enterrado entre miles de commits del índice.
2. **Otra fuente y otro ritmo.** Los textos vigentes no salen del buscador de la Gaceta sino de los
   portales de leyes (Congreso de la Ciudad de México y Consejería Jurídica), en Word o PDF [SUPUESTO: falta confirmarlo ley por ley]. Cambian
   sólo cuando hay reforma, no dos veces al día.
3. **Otro esquema, otras pruebas, otra revisión de términos.** Un archivo por ley con metadatos de
   reformas no se parece a un archivo por día con entradas de índice. Cada fuente lleva su propia
   revisión de términos y `robots.txt`, como `docs/terminos.md` aquí.
4. **Es el mismo par que ya funciona en federal.** `dof-diario` archiva el sumario y `leyes-mx`
   versiona las leyes. `gaceta-cdmx` y `leyes-cdmx` repiten esa división para la Ciudad de México,
   así que quien conoce uno entiende el otro.

## Cómo se conectan

`gaceta-cdmx` sirve de detector: cuando el índice trae un decreto que reforma una de las cuatro
leyes, `leyes-cdmx` sabe qué Gaceta revisar y con qué fecha fechar el commit. Por ejemplo, la
búsqueda `"Código Civil"` en el sitio lista los decretos que lo tocan, con liga a la página del PDF.

## Pendiente para `leyes-cdmx`

- Revisar términos y `robots.txt` del Congreso de la Ciudad de México y de la Consejería antes de
  descargar nada. [BRECHA DE DATO]: aún no revisados.
- Elegir la fuente de cada ley y si hay versiones anteriores archivadas para reconstruir historia.
- Copiar el molde de `leyes-mx`: uv, catálogo, render a Markdown, pruebas, CI, README en inglés y
  español, MIT, logo PIVOTEK, advertencia de que no constituye opinión legal y de que la versión
  oficial es la publicada en la Gaceta Oficial de la Ciudad de México.
