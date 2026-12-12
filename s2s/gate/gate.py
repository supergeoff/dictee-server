"""Relais WebSocket devant le service conversation (speech-to-speech).

Chaque requête doit porter `Authorization: Bearer <CONVERSATION_GATE_KEY>`, sinon 401 sans corps.
Une ouverture WebSocket autorisée est relayée vers le service avec le même chemin et la même
query string. Un seul événement client est remplacé : `input_audio_buffer.clear`, que l'appel vocal d'Open WebUI
envoie à chaque coupure du micro. speech-to-speech ne le connaît pas, et le bridge le traiterait comme
une erreur fatale. Le relais ne le transmet donc pas : il envoie à sa place `MUTE_SILENCE_S` secondes de
silence, pour que le détecteur de parole du service ferme le tour. Tout le reste passe sans changement.

Les journaux ne contiennent ni en-tête, ni clé, ni chemin, ni contenu de trame.
"""

import asyncio
import base64
import hmac
import itertools
import json
import logging
import os
import sys

import aiohttp
from aiohttp import web
from yarl import URL

UPSTREAM = "ws://conversation:8765"
HOST = "0.0.0.0"
PORT = 8080
KEY_VARIABLE = "CONVERSATION_GATE_KEY"
CLEAR_TYPE = "input_audio_buffer.clear"
PCM_RATE = 24000  # Hz ; PCM 16 bits mono, le format négocié par le bridge d'Open WebUI
# Deux secondes couvrent un silence_duration_ms jusqu'à 1,8 s environ : le détecteur veut ce
# silence, plus un bloc de 32 ms et sa traîne après rééchantillonnage (voir README).
MUTE_SILENCE_S = 2  # trames d'une seconde envoyées à la place d'un clear
SILENCE_FRAME = json.dumps(
    {"type": "input_audio_buffer.append", "audio": base64.b64encode(bytes(2 * PCM_RATE)).decode("ascii")}
)
MAX_MESSAGE_SIZE = 16 * 2**20
CONNECT_TIMEOUT = 10  # secondes ; ni délai total ni délai de lecture : un appel muet ne doit jamais être coupé
# Codes qui ne se mettent jamais dans une trame Close (RFC 6455, 7.4.1).
NOT_SENDABLE = {1005, 1006, 1015}

KEY = web.AppKey("key", str)
UPSTREAM_KEY = web.AppKey("upstream", str)
SESSION = web.AppKey("session", aiohttp.ClientSession)

log = logging.getLogger("gate")
connection_ids = itertools.count(1)


def load_key(environ=None) -> str:
    key = (os.environ if environ is None else environ).get(KEY_VARIABLE, "")
    if not key:
        sys.exit(f"{KEY_VARIABLE} est requise et ne doit pas être vide : le relais refuse de démarrer.")
    return key


def is_authorized(request: web.Request, key: str) -> bool:
    received = request.headers.get("Authorization", "")
    expected = f"Bearer {key}"
    return hmac.compare_digest(
        received.encode("utf-8", "surrogateescape"), expected.encode("utf-8", "surrogateescape")
    )


def is_clear(text: str) -> bool:
    """Vrai pour l'événement à remplacer par du silence. Le test de sous-chaîne évite de lire le JSON des trames audio."""
    if CLEAR_TYPE not in text:
        return False
    try:
        event = json.loads(text)
    except (ValueError, RecursionError):
        return False
    return isinstance(event, dict) and event.get("type") == CLEAR_TYPE


def close_code(ws, default: int = 1000) -> int:
    code = ws.close_code
    if code is None or code == 1005:
        return default
    return 1011 if code in NOT_SENDABLE else code


async def client_to_upstream(client, upstream, stats: dict) -> None:
    async for msg in client:
        if msg.type == aiohttp.WSMsgType.TEXT:
            if is_clear(msg.data):
                stats["replaced"] += 1
                for _ in range(MUTE_SILENCE_S):
                    await upstream.send_str(SILENCE_FRAME)
                continue
            await upstream.send_str(msg.data)
        elif msg.type == aiohttp.WSMsgType.BINARY:
            await upstream.send_bytes(msg.data)


async def upstream_to_client(upstream, client) -> None:
    async for msg in upstream:
        if msg.type == aiohttp.WSMsgType.TEXT:
            await client.send_str(msg.data)
        elif msg.type == aiohttp.WSMsgType.BINARY:
            await client.send_bytes(msg.data)


async def relay(request: web.Request) -> web.StreamResponse:
    key = request.app[KEY]
    if not is_authorized(request, key):
        return web.Response(status=401)
    if not request.raw_path.startswith("/"):
        return web.Response(status=400)
    client = web.WebSocketResponse(max_msg_size=MAX_MESSAGE_SIZE)
    if not client.can_prepare(request).ok:
        return web.Response(status=404)
    await client.prepare(request)

    conn_id = next(connection_ids)
    stats = {"replaced": 0}
    log.info("open id=%d", conn_id)
    code = 1011
    try:
        try:
            upstream = await request.app[SESSION].ws_connect(
                URL(request.app[UPSTREAM_KEY] + request.raw_path, encoded=True),
                max_msg_size=MAX_MESSAGE_SIZE,
            )
        except (aiohttp.ClientError, OSError, asyncio.TimeoutError):
            await client.close(code=1011)
            return client
        try:
            tasks = [
                asyncio.ensure_future(client_to_upstream(client, upstream, stats)),
                asyncio.ensure_future(upstream_to_client(upstream, client)),
            ]
            try:
                await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
            if client.closed or client.close_code is not None:
                code = close_code(client)
            else:
                code = close_code(upstream, default=1011)
            await upstream.close(code=code)
            await client.close(code=code)
        finally:
            await upstream.close()
    finally:
        log.info("close id=%d code=%d replaced_clear=%d", conn_id, code, stats["replaced"])
    return client


async def open_session(app: web.Application):
    timeout = aiohttp.ClientTimeout(total=None, connect=CONNECT_TIMEOUT, sock_connect=CONNECT_TIMEOUT, sock_read=None)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        app[SESSION] = session
        yield


def create_app(key: str, upstream: str = UPSTREAM) -> web.Application:
    if not key:
        raise ValueError(f"{KEY_VARIABLE} ne doit pas être vide")
    app = web.Application()
    app[KEY] = key
    app[UPSTREAM_KEY] = upstream.rstrip("/")
    app.cleanup_ctx.append(open_session)
    app.router.add_route("*", "/{tail:.*}", relay)
    return app


def main(environ=None) -> None:
    key = load_key(environ)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    web.run_app(create_app(key), host=HOST, port=PORT, access_log=None, print=None)


if __name__ == "__main__":
    main()
