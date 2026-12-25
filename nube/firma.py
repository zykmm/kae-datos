"""Firma de `datos.json` en GitHub Actions (14-dic-2026): lo comparten los workflows que cambian la config desde el móvil
y el vigía de la nube. La clave privada llega como secreto CLAVE_DATOS (el contenido de `~/.kae/clave_datos.pem`)."""
import base64
import json
import os
import pathlib
import sys
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

DATOS = pathlib.Path(__file__).resolve().parent.parent / 'datos.json'


# La misma que lleva la app (RemoteData.PUBLIC_KEY) y tools/datos/firma.py de kae-app. Es pública: solo sirve para comprobar.
CLAVE_PUBLICA = ('MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEOY/SG0wIRUoMHmgTfzvIxYJ3uCx3SDQoXCyVBm6a4i/rXfcrOS8VC9QYPB837gP9rcyEuK13'
                 '/C2n+pHuPEzjDQ==')


def leer_cfg(publica=None):
    """La config, solo si su firma es buena (24-dic-2026): si no, quien pudiera escribir en este repositorio metía lo que
    quisiera y el siguiente flujo se lo firmaba con la llave buena para todos los teléfonos."""
    clave = serialization.load_der_public_key(base64.b64decode(publica or CLAVE_PUBLICA))
    try:
        sobre = json.loads(DATOS.read_text(encoding='utf-8'))
        clave.verify(base64.b64decode(sobre['firma']), sobre['cuerpo'].encode('utf-8'), ec.ECDSA(hashes.SHA256()))
        return json.loads(sobre['cuerpo'])
    except (InvalidSignature, ValueError, KeyError, TypeError) as e:
        sys.exit(f'la firma de datos.json no es buena ({type(e).__name__}): alguien lo cambió sin la llave. No se firma nada')


def guardar_cfg(cfg, emitido=None):
    """Sube `emitido` (los teléfonos se quedan con la config firmada más nueva) y firma. Nunca publica una firma mala."""
    # Nunca por debajo de lo publicado: si una vez se firmó con el reloj adelantado, la app no aceptaría nada más.
    cfg['emitido'] = emitido or max(int(time.time()), cfg.get('emitido', 0) + 1)
    cuerpo = json.dumps(cfg, ensure_ascii=False, separators=(',', ':'))
    clave = serialization.load_pem_private_key(os.environ['CLAVE_DATOS'].encode(), password=None)
    firma = clave.sign(cuerpo.encode('utf-8'), ec.ECDSA(hashes.SHA256()))
    clave.public_key().verify(firma, cuerpo.encode('utf-8'), ec.ECDSA(hashes.SHA256()))
    DATOS.write_text(json.dumps({'cuerpo': cuerpo, 'firma': base64.b64encode(firma).decode()}), encoding='utf-8')
