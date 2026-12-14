"""Firma de `datos.json` en GitHub Actions (14-dic-2026): lo comparten los workflows que cambian la config desde el móvil
y el vigía de la nube. La clave privada llega como secreto CLAVE_DATOS (el contenido de `~/.kae/clave_datos.pem`)."""
import base64
import json
import os
import pathlib
import time

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

DATOS = pathlib.Path(__file__).resolve().parent.parent / 'datos.json'


def leer_cfg():
    return json.loads(json.loads(DATOS.read_text(encoding='utf-8'))['cuerpo'])


def guardar_cfg(cfg):
    """Sube `emitido` (los teléfonos se quedan con la config firmada más nueva) y firma. Nunca publica una firma mala."""
    cfg['emitido'] = int(time.time())
    cuerpo = json.dumps(cfg, ensure_ascii=False, separators=(',', ':'))
    clave = serialization.load_pem_private_key(os.environ['CLAVE_DATOS'].encode(), password=None)
    firma = clave.sign(cuerpo.encode('utf-8'), ec.ECDSA(hashes.SHA256()))
    clave.public_key().verify(firma, cuerpo.encode('utf-8'), ec.ECDSA(hashes.SHA256()))
    DATOS.write_text(json.dumps({'cuerpo': cuerpo, 'firma': base64.b64encode(firma).decode()}), encoding='utf-8')
