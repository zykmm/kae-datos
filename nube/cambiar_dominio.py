"""Cambia el dominio de una web de kae en `datos.json` y lo vuelve a firmar (GitHub Actions, desde el móvil). 24-oct-2026.

14-dic-2026: vale para las tres webs (`animeav1`, `jkanime` —la de respaldo— y `latanime` —doblajes—), no solo AnimeAV1.
Los teléfonos consultan Cloudflare Y GitHub y se quedan con la config firmada más nueva, así que esto les llega aunque el
PC esté apagado. Cuando el PC vuelva, `publicar.py` adopta el dominio nuevo (lo lee de aquí) para no pisarlo.

    python3 nube/cambiar_dominio.py https://dominio-nuevo        (AnimeAV1, como antes)
    python3 nube/cambiar_dominio.py latanime https://dominio-nuevo
"""
import sys

import autocuracion
import firma


def main():
    sitio, dominio = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ('animeav1', sys.argv[1])
    sitio, dominio = sitio.strip().lower(), dominio.strip().rstrip('/')
    if sitio not in autocuracion.DOMINIOS_POR_DEFECTO:
        sys.exit(f'web no válida: {sitio} (vale: {", ".join(autocuracion.DOMINIOS_POR_DEFECTO)})')
    if not dominio.startswith('https://') or len(dominio) < 12:
        sys.exit(f'dominio no válido (tiene que empezar por https://): {dominio}')
    cfg, cambios = autocuracion.aplicar(firma.leer_cfg(), dominios={sitio: dominio})
    firma.guardar_cfg(cfg)
    print('\n'.join(cambios) or 'sin cambios')


if __name__ == '__main__':
    main()
