"""Apaga o enciende un servidor de vídeo para TODAS las apps (GitHub Actions, desde el móvil). 14-dic-2026.

Un servidor apagado (trozo de su nombre o de su dominio: `voe`, `mp4upload`, `filemoon`…) ni se lista ni se prueba en
ningún teléfono (`HostPolicy.remoteDisabled`): sirve cuando uno cae o empieza a dar vídeos rotos. Toca
`servidoresApagados` en `datos.json` y lo vuelve a firmar; `publicar.py` lo adopta al volver el PC.

    python3 nube/cambiar_servidor.py voe apagar|encender
"""
import sys

import firma


def con_servidor(cfg, servidor, apagado):
    """[cfg] con [servidor] en la lista de apagados (o fuera de ella). Puro."""
    cfg = dict(cfg)
    lista = [s for s in cfg.get('servidoresApagados', []) if s != servidor]
    cfg['servidoresApagados'] = sorted(lista + [servidor]) if apagado else lista
    return cfg


def main():
    servidor, accion = sys.argv[1].strip().lower(), sys.argv[2].strip().lower()
    if accion not in ('apagar', 'encender') or len(servidor) < 3:
        sys.exit('uso: cambiar_servidor.py <servidor (3+ letras)> apagar|encender')
    firma.guardar_cfg(con_servidor(firma.leer_cfg(), servidor, accion == 'apagar'))
    print(f'{servidor}: {accion}')


if __name__ == '__main__':
    main()
