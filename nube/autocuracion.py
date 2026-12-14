"""Autocuración de las fuentes de kae (14-dic-2026). La usan el vigía del PC (`tools/datos/vigia.py`) y el de la nube
(`nube/vigia_nube.py`, GitHub Actions, con el PC apagado). Pedido de Alexis: «la app nunca puede quedarse sin fuentes».

1. DOMINIO: si AnimeAV1, JKAnime o Latanime redirigen a otro dominio y lo que llega es LA MISMA web (se reconoce por
   lo que solo ella tiene en la página), ese dominio pasa a los datos firmados → todos los teléfonos lo siguen. Para
   AnimeAV1 además se comprueba que el catálogo se lee igual en el dominio nuevo.
2. RESPALDO AUTOMÁTICO: si AnimeAV1 no contesta (caída confirmada) y JKAnime sí, todas las apps pasan a JKAnime; cuando
   AnimeAV1 vuelve y contesta [VUELTAS_PARA_VOLVER] comprobaciones seguidas, vuelven solas. Solo deshace lo que hizo él:
   si Alexis cambió la fuente a mano (botón «Cambiar fuente»), no la toca. Se apaga con `"autoRespaldo": false`.

Puro salvo [pagina]: las decisiones ([decidir_respaldo], [aplicar]) se prueban sin red (`tools/datos/test_autocuracion.py`).
"""
import json
import re
import socket
import urllib.request

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36'

#: Lo que solo tiene cada web en su portada (para no seguir una redirección a un parking de dominios o a otra web).
MARCAS = {
    'animeav1': ('cdn.animeav1.com', '__sveltekit'),
    'jkanime': ('jkanime', 'cdn.jkdesa.com'),
    'latanime': ('latanime', 'Latanime'),
}
DOMINIOS_POR_DEFECTO = {
    'animeav1': 'https://animeav1.com',
    'jkanime': 'https://jkanime.net',
    'latanime': 'https://latanime.org',
}
#: Comprobaciones seguidas con AnimeAV1 bien para devolver las apps (PC: cada 10 min → ~20 min).
VUELTAS_PARA_VOLVER = 2


def usar_doh():
    """En el PC de Alexis el DNS de la operadora bloquea jkanime y latanime: se resuelven por DNS sobre HTTPS (1.1.1.1).
    En GitHub no hace falta. Si DoH falla, se usa el DNS de siempre."""
    original = socket.getaddrinfo
    cache = {}

    def resolver(host, *a, **k):
        if host in ('1.1.1.1', 'localhost') or re.match(r'^[\d.]+$', host or ''):
            return original(host, *a, **k)
        if host not in cache:
            try:
                req = urllib.request.Request(f'https://1.1.1.1/dns-query?name={host}&type=A',
                                             headers={'Accept': 'application/dns-json'})
                with urllib.request.urlopen(req, timeout=10) as r:
                    ips = [x['data'] for x in json.loads(r.read()).get('Answer', []) if x.get('type') == 1]
                cache[host] = ips[0] if ips else None
            except OSError:
                cache[host] = None
        return original(cache[host] or host, *a, **k)

    socket.getaddrinfo = resolver


def pagina(url, timeout=30):
    """(dominio al que llegó, html) o None si no contesta."""
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'es-419,es;q=0.9'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            final = re.match(r'https?://[^/]+', r.geturl()).group(0)
            return final, r.read(400_000).decode('utf-8', 'replace')
    except (OSError, ValueError):
        return None


def es_la_web(sitio, html):
    return any(m in html for m in MARCAS[sitio])


def mudanza(sitio, base):
    """Dominio nuevo si [base] redirige a otro dominio https y llega la misma web; si no, None."""
    r = pagina(base.rstrip('/') + '/')
    if not r:
        return None
    llegada, html = r
    if llegada.rstrip('/') == base.rstrip('/') or not llegada.startswith('https://') or not es_la_web(sitio, html):
        return None
    return llegada


def responde(sitio, base):
    r = pagina(base.rstrip('/') + '/')
    return bool(r and es_la_web(sitio, r[1]))


def decidir_respaldo(est, cfg_fuente, animeav1_bien, jk_bien, auto=True):
    """Fuente que deben tener las apps ('jkanime' / 'animeav1') o None = no tocar. Actualiza [est] (estado del vigía).

    [cfg_fuente] = la activa ahora en los datos. [animeav1_bien] = AnimeAV1 contesta (False solo con la caída CONFIRMADA).
    """
    if not auto:
        return None
    if not animeav1_bien:
        est['vueltasBien'] = 0
        if cfg_fuente != 'jkanime' and jk_bien:
            est['respaldoAuto'] = True
            return 'jkanime'
        return None
    if est.get('respaldoAuto') and cfg_fuente == 'jkanime':
        est['vueltasBien'] = est.get('vueltasBien', 0) + 1
        if est['vueltasBien'] >= VUELTAS_PARA_VOLVER:
            est.pop('respaldoAuto', None)
            est['vueltasBien'] = 0
            return 'animeav1'
        return None
    if cfg_fuente != 'jkanime':   # se volvió a mano (o nunca se cambió): ya no es cosa del vigía
        est.pop('respaldoAuto', None)
    return None


def aplicar(cfg, dominios=None, fuente=None):
    """[cfg] (cuerpo de datos.json o config_base.json) con los cambios: [dominios] {sitio: https://…}, [fuente]
    'jkanime'/'animeav1'. Devuelve (cfg nuevo, lista de cambios legibles). Puro."""
    cfg = json.loads(json.dumps(cfg))
    cambios = []
    for sitio, dominio in (dominios or {}).items():
        if sitio == 'animeav1':
            if cfg.get('animeav1') != dominio:
                cambios.append(f'AnimeAV1 → {dominio}')
                cfg['animeav1'] = dominio
        elif sitio == 'jkanime':
            f = cfg.setdefault('fuente', {})
            if f.get('jkanime') != dominio:
                cambios.append(f'JKAnime → {dominio}')
                f['jkanime'] = dominio
        else:   # webs de doblaje: `"doblajes": {"fuentes": {sitio: {"dominio", "activa"}}}` (datos y config_base igual)
            web = cfg.setdefault('doblajes', {}).setdefault('fuentes', {}).setdefault(sitio, {'activa': True})
            if web.get('dominio') != dominio:
                cambios.append(f'{sitio} → {dominio}')
                web['dominio'] = dominio
    if fuente:
        f = {k: v for k, v in (cfg.get('fuente') or {}).items() if k != 'activa' and v}
        actual = (cfg.get('fuente') or {}).get('activa', 'animeav1')
        if fuente != actual:
            cambios.append(f'fuente de todas las apps: {actual} → {fuente}')
        if fuente != 'animeav1':
            f['activa'] = fuente
        if f:
            cfg['fuente'] = f
        else:
            cfg.pop('fuente', None)
    return cfg, cambios


def dominios_de(cfg):
    """Dominio en uso de cada web según [cfg] (datos o config_base)."""
    dob = (cfg.get('doblajes') or {}).get('fuentes') or {}
    return {
        'animeav1': cfg.get('animeav1') or DOMINIOS_POR_DEFECTO['animeav1'],
        'jkanime': (cfg.get('fuente') or {}).get('jkanime') or DOMINIOS_POR_DEFECTO['jkanime'],
        'latanime': ((dob.get('latanime') or {}).get('dominio')) or DOMINIOS_POR_DEFECTO['latanime'],
    }
