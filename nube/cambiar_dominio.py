"""Cambia el dominio de una web de kae en `datos.json` y lo vuelve a firmar (GitHub Actions, desde el móvil). 24-oct-2026.

14-dic-2026: vale para las tres webs (`animeav1`, `jkanime` —la de respaldo— y `latanime` —doblajes—), no solo AnimeAV1.
Los teléfonos consultan Cloudflare Y GitHub y se quedan con la config firmada más nueva, así que esto les llega aunque el
PC esté apagado. Cuando el PC vuelva, `publicar.py` adopta el dominio nuevo (lo lee de aquí) para no pisarlo.

    python3 nube/cambiar_dominio.py https://dominio-nuevo        (AnimeAV1, como antes)
    python3 nube/cambiar_dominio.py latanime https://dominio-nuevo [forzar]   (aunque no se lea bien desde GitHub)
"""
import re
import sys

import autocuracion
import firma
import vigia_nube


def main():
    sitio, dominio = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] != 'forzar' else ('animeav1', sys.argv[1])
    sitio, dominio = sitio.strip().lower(), dominio.strip().rstrip('/')
    if sitio not in autocuracion.DOMINIOS_POR_DEFECTO:
        sys.exit(f'web no válida: {sitio} (vale: {", ".join(autocuracion.DOMINIOS_POR_DEFECTO)})')
    if not re.fullmatch(r'https://([a-z0-9-]+\.)+[a-z]{2,}', dominio.lower()):
        sys.exit(f'dominio no válido (tiene que empezar por https://): {dominio}')
    # Un error al teclearlo en el móvil dejaba la app sin catálogo en todos los teléfonos.
    if sys.argv[-1] != 'forzar':
        if sitio == 'animeav1':
            try:
                fallos = vigia_nube.comprobar(dominio)
            except OSError as e:
                fallos = [f'sin respuesta: {e}']
        else:
            fallos = [] if autocuracion.responde(sitio, dominio) else ['no contesta o no es la misma web']
        if fallos:
            sys.exit(f'{dominio} no se lee como {sitio} ({" | ".join(fallos)}). No se cambia; marca «forzar» si es correcto.')
    cfg, cambios = autocuracion.aplicar(firma.leer_cfg(), dominios={sitio: dominio})
    firma.guardar_cfg(cfg)
    print('\n'.join(cambios) or 'sin cambios')


if __name__ == '__main__':
    main()
