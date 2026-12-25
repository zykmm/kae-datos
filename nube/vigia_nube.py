"""Vigía EN LA NUBE (GitHub Actions; funciona con el PC de Alexis apagado). 24-oct-2026.

Comprueba que AnimeAV1 se sigue leyendo como lo lee Kae (catálogo, ficha, episodio con servidores conocidos) y que
el dominio no se mudó. Si el estado CAMBIA (deja de funcionar o vuelve) avisa al móvil por ntfy (secreto NTFY_TEMA).
El estado se guarda en `nube/estado.json` del propio repo (lo sube el workflow).

14-dic-2026, AUTOCURACIÓN (`autocuracion.py`, cada 30 min): si una web se muda (AnimeAV1, JKAnime o Latanime) firma el
dominio nuevo en `datos.json`; si AnimeAV1 cae y JKAnime contesta, pasa todas las apps a JKAnime y las devuelve cuando
AnimeAV1 vuelve. Firma con el secreto CLAVE_DATOS (`firma.py`). Sin él, solo avisa, como antes.
"""
import calendar
import json
import time
import os
import pathlib
import re
import urllib.request

import autocuracion

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36'
SERVIDORES = ('HLS', 'Voe', 'UPNShare', 'MP4Upload', 'Mp4Upload')
AQUI = pathlib.Path(__file__).resolve().parent
ESTADO = AQUI / 'estado.json'
# Lo que publican cada noche los trabajos de kae-app (repositorio privado: si se acaban sus minutos o se revoca la llave,
# dejan de correr sin que nada falle a la vista). Este repositorio es público y sigue funcionando.
NOCTURNOS = ('generos', 'portadas', 'franquicias')
DATOS_VIEJOS_DIAS = 14


def get(url, intentos=3):
    """Con reintentos (17-nov-2026: AnimeAV1 tarda a ratos más de 30 s en una página que otras veces da en 1 s)."""
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'es-419,es;q=0.9'})
    for n in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return r.geturl(), r.read().decode('utf-8', 'replace')
        except OSError:
            if n == intentos - 1:
                raise
            time.sleep(15 * (n + 1))


def dominio_actual():
    datos = json.loads((AQUI.parent / 'datos.json').read_text(encoding='utf-8'))
    return (json.loads(datos['cuerpo']).get('animeav1') or 'https://animeav1.com').rstrip('/')   # ver cambiar_dominio.py


def comprobar(base):
    fallos = []
    final, _ = get(base + '/')
    llegada = re.match(r'https?://[^/]+', final).group(0)
    if llegada.rstrip('/') != base.rstrip('/'):
        fallos.append(f'el sitio redirige a {llegada} (la app se cambia sola si es la misma web)')
    _, cat = get(llegada + '/catalogo?order=popular')
    i = cat.find('results:[')
    items = re.findall(r'\{id:"?(\d+)"?,title:"[^"]*"[^{}]*?slug:"([a-z0-9-]+)"', cat[i:]) if i >= 0 else []
    if len(items) < 10:
        return fallos + [f'catálogo: {len(items)} animes leídos (cambió el formato)']
    slug = items[0][1]
    _, ficha = get(f'{llegada}/media/{slug}')
    if 'media:{' not in ficha or 'episodes:' not in ficha:
        fallos.append(f'ficha de {slug}: no se encuentra media/episodes')
    _, ep = get(f'{llegada}/media/{slug}/1')
    if 'embeds:' not in ep:
        fallos.append(f'episodio 1 de {slug}: sin embeds')
    elif not any(f'server:"{s}"' in ep for s in SERVIDORES):
        fallos.append(f'episodio 1 de {slug}: ningún servidor conocido')
    return fallos


#: Workflow «Cambiar fuente» (25-nov-2026): el botón del aviso lo abre para pasar todas las apps a JKAnime o devolverlas.
CAMBIAR_FUENTE = 'https://github.com/zykmm/kae-datos/actions/workflows/cambiar_fuente.yml'


def avisar(titulo, texto, boton=None):
    tema = os.environ.get('NTFY_TEMA', '').strip()
    if not tema:
        return
    cabeceras = {'Title': titulo.encode('ascii', 'ignore').decode(), 'Tags': 'kae'}
    if boton:
        cabeceras['Actions'] = f'view, {boton}, {CAMBIAR_FUENTE}'
    req = urllib.request.Request(f'https://ntfy.sh/{tema}', data=texto.encode('utf-8'), headers=cabeceras)
    urllib.request.urlopen(req, timeout=20).read()


def claves(fallos):
    """Qué falla, sin lo que cambia de una vuelta a otra (el anime mirado, el texto del error): si no, avisaba cada 2 h de lo
    mismo. A dónde redirige el sitio sí importa. Igual que en vigia.py."""
    return [f if f.startswith('el sitio') else f.split()[0] for f in fallos]


def leer_estado():
    try:
        return json.loads(ESTADO.read_text(encoding='utf-8'))
    except (OSError, ValueError):   # no está o quedó ilegible: como la primera vez
        return {'fallos': []}


def dias_sin_publicar():
    """Días desde el último cambio de cualquiera de los datos nocturnos, o None si no se pudo saber."""
    fechas = []
    for carpeta in NOCTURNOS:
        try:
            _, texto = get(f'https://api.github.com/repos/zykmm/kae-datos/commits?path={carpeta}&per_page=1', intentos=1)
            commits = json.loads(texto)
            if commits:
                fechas.append(calendar.timegm(time.strptime(commits[0]['commit']['committer']['date'], '%Y-%m-%dT%H:%M:%SZ')))
        except (OSError, ValueError, KeyError, TypeError):   # sin red o sin cupo de la API: no dice nada de los datos
            return None
    return (time.time() - max(fechas)) / 86400 if fechas else None


def revisar_datos(antes):
    """Una vez al día (la vuelta de las 14 h UTC): ¿llevan semanas sin cambiar? Avisa una sola vez. Devuelve el estado con la
    marca puesta o quitada."""
    if time.gmtime().tm_hour not in (14, 15):
        return antes
    dias = dias_sin_publicar()
    if dias is None:
        return antes
    viejos = dias > DATOS_VIEJOS_DIAS
    if viejos and not antes.get('datosViejos'):
        avisar('Kae: datos sin actualizar', f'Hace {int(dias)} dias que no cambian portadas, generos ni temporadas. '
               'Mira GitHub > kae-app > Actions (y los minutos gastados en Billing).')
    estado = {k: v for k, v in antes.items() if k != 'datosViejos'}
    if viejos:
        estado['datosViejos'] = True
    if estado != antes:
        ESTADO.write_text(json.dumps(estado, ensure_ascii=False), encoding='utf-8')
    return estado
def caida_confirmada(base):
    """Sigue sin contestar al minuto y a los 3 minutos: caída, no lentitud pasajera (como el vigía del PC)."""
    for espera in (60, 120):
        time.sleep(espera)
        if autocuracion.responde('animeav1', base):
            return False
    return True


def autocurar(antes, base, caido):
    """Dominios nuevos y respaldo automático (ver autocuracion.py). Devuelve los cambios firmados (lista legible)."""
    if not os.environ.get('CLAVE_DATOS'):
        return []
    import firma
    cfg = firma.leer_cfg()
    dominios = {}
    for sitio, dominio in autocuracion.dominios_de(cfg).items():
        nuevo = autocuracion.mudanza(sitio, dominio)
        # AnimeAV1 en el dominio nuevo tiene que leerse IGUAL (catálogo, ficha, episodio): si no, solo se avisa.
        if nuevo and (sitio != 'animeav1' or not [f for f in comprobar(nuevo) if 'redirige' not in f]):
            dominios[sitio] = nuevo
    jk_bien = autocuracion.responde('jkanime', dominios.get('jkanime') or autocuracion.dominios_de(cfg)['jkanime'])
    activa = (cfg.get('fuente') or {}).get('activa', 'animeav1')
    fuente = autocuracion.decidir_respaldo(antes, activa, not caido, jk_bien, auto=cfg.get('autoRespaldo', True))
    cfg, cambios = autocuracion.aplicar(cfg, dominios=dominios, fuente=fuente)
    if cambios:
        firma.guardar_cfg(cfg)
        avisar('Kae: cambio automatico', 'El vigía de la nube cambió para todas las apps:\n' + '\n'.join(cambios),
               boton='Cambiar fuente a mano')
    return cambios


def main():
    base = dominio_actual()
    antes = revisar_datos(leer_estado())
    caido, original = False, json.dumps(antes, sort_keys=True)
    try:
        fallos = comprobar(base)
    except OSError as e:
        # Una vez sin responder es lentitud pasajera o que no quiso atender a GitHub: cuenta si sigue igual al minuto y a los 3.
        caido = caida_confirmada(base)
        if not caido:
            print(f'sin respuesta un momento (luego sí): {e}')
            return
        fallos = [f'sin respuesta de {base}: {e}']
    cambios = autocurar(antes, base, caido)
    if cambios:
        antes['cambios'] = cambios
    if claves(fallos) != claves(antes.get('fallos', [])):
        if fallos:
            avisar('Kae: AnimeAV1 cambio', '\n'.join(fallos) + '\n\nCambiar dominio: GitHub > kae-datos > Actions > Cambiar dominio',
                   boton='Cambiar a respaldo' if caido else None)
        else:
            avisar('Kae: todo bien otra vez', f'AnimeAV1 ({base}) se lee bien. Si pasaste las apps a respaldo: botón → '
                   'Run workflow → fuente: animeav1.', boton='Volver a AnimeAV1')
        antes['fallos'] = fallos
    # Solo si algo cambió: cada cambio de este archivo es un commit en el espejo.
    if json.dumps(antes, sort_keys=True) != original:
        ESTADO.write_text(json.dumps(antes, ensure_ascii=False), encoding='utf-8')
    print('OK' if not fallos else 'FALLOS: ' + ' | '.join(fallos))


if __name__ == '__main__':
    main()
