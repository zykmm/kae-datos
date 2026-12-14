"""Enciende o apaga una web de doblaje para TODAS las apps (GitHub Actions, desde el móvil). 14-dic-2026.

Si Latanime cae o empieza a servir basura, apagarla hace que los teléfonos dejen de pedirle nada (solo queda el doblaje
de AnimeAV1); encenderla la devuelve. Toca `doblajes.fuentes.{web}.activa` en `datos.json` y lo vuelve a firmar.
`publicar.py` lo adopta al volver el PC.

    python3 nube/cambiar_doblaje.py latanime apagar|encender
"""
import sys

import firma


def con_doblaje(cfg, web, activa):
    """[cfg] con la web de doblaje encendida/apagada. Puro."""
    cfg = dict(cfg)
    dob = dict(cfg.get('doblajes') or {})
    fuentes = dict(dob.get('fuentes') or {})
    fuentes[web] = {**(fuentes.get(web) or {}), 'activa': activa}
    dob['fuentes'] = fuentes
    cfg['doblajes'] = dob
    return cfg


def main():
    web, accion = sys.argv[1].strip().lower(), sys.argv[2].strip().lower()
    if accion not in ('apagar', 'encender'):
        sys.exit('acción no válida (vale: apagar, encender)')
    firma.guardar_cfg(con_doblaje(firma.leer_cfg(), web, accion == 'encender'))
    print(f'{web}: {accion}')


if __name__ == '__main__':
    main()
