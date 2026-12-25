"""Cambia cada 6 h el número del aviso de mudanza que lee la app vieja (GitHub Actions, sin el PC). 7-nov-2026.

La 3.6.1 calla el aviso por número de versión al tocar «Más tarde»: con otro número, vuelve a salir. Los teléfonos consultan
Cloudflare Y GitHub y se quedan con la config firmada más nueva, así que basta con firmarla aquí; publicar.py usa el mismo
cálculo, de modo que nunca baja el número. Si el aviso no está activo no toca nada.

`emitido` sube solo 1 s, no a la hora actual: esto vuelve a firmar lo que haya en el espejo y, si está atrasado (falló su
subida), con la hora actual ganaría a lo más nuevo de Cloudflare y devolvería a los teléfonos saltos y dominio viejos. Con +1
gana a su misma copia de Cloudflare (en un empate se quedan con la primera) y nunca a una publicación posterior.
"""
import time

import firma

AVISO_CADA_S = 6 * 3600


def main():
    cfg = firma.leer_cfg()
    app = cfg.get('app') or {}
    if not app.get('avisoRotativo'):
        print('aviso no activo: no se toca nada')
        return
    tanda = int(time.time() // AVISO_CADA_S)
    if app.get('versionCode', 0) >= tanda:
        print(f'el número ya es {app.get("versionCode")}')
        return
    app['versionCode'] = tanda
    firma.guardar_cfg(cfg, emitido=cfg.get('emitido', 0) + 1)
    print(f'número del aviso: {tanda}')


if __name__ == '__main__':
    main()
