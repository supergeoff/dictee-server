"""Relais WebSocket devant le service conversation (speech-to-speech).

Chaque requête doit porter `Authorization: Bearer <CONVERSATION_GATE_KEY>`, sinon 401 sans corps.
Une ouverture WebSocket autorisée est relayée vers le service avec le même chemin et la même
query string. Un seul événement client est remplacé : `input_audio_buffer.clear`, que l'appel vocal d'Open WebUI
envoie à chaque coupure du micro. speech-to-speech ne le connaît pas, et le bridge le traiterait comme
une erreur fatale. Le relais ne le transmet donc pas : il envoie à sa place `MUTE_SILENCE_S` secondes de
silence, pour que le détecteur de parole du service ferme le tour. Tout le reste passe sans changement.

Les journaux ne contiennent ni en-tête, ni clé, ni chemin, ni contenu de trame.

Une exception : `POST /v1/realtime/calls`, la négociation WebRTC. Le relais ne fait pas de média
WebRTC, et speech-to-speech n'en fait pas non plus. Les applications OpenCode essaient pourtant
WebRTC d'abord, et elles ne retombent en WebSocket que lorsque la connexion WebRTC échoue, jamais
sur un refus du serveur. Le relais répond donc à l'offre SDP transmise par le serveur OpenCode avec
une réponse SDP sans correspondant joignable (port 9 sur 127.0.0.1) : la connexion WebRTC échoue
côté client, et l'application démarre l'appel en WebSocket, qui est relayé comme les autres.
"""

import asyncio
import base64
import hmac
import itertools
import json
import logging
import os
import secrets
import string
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


def _random_token(alphabet: str, length: int) -> str:
    return "".join(secrets.choice(alphabet) for _ in range(length))


def sdp_answer(offer: str) -> str:
    """Construit la réponse SDP d'une offre WebRTC, sans aucun correspondant joignable.

    Les sections `m=` de l'offre sont reprises une pour une, avec le port 9, un candidat unique sur
    127.0.0.1, des valeurs ICE et une empreinte aléatoires. Aucun média ne peut donc être établi :
    c'est voulu, voir le docstring du module. Les codecs proposés dans l'offre sont repris tels quels.
    """
    sections: list[list[str]] = []
    for line in offer.replace("\r\n", "\n").split("\n"):
        if line.startswith("m="):
            sections.append([line])
        elif sections:
            sections[-1].append(line)
    if not sections:
        raise ValueError("offre SDP sans section m=")

    def attribute(section: list[str], prefix: str) -> str | None:
        for line in section:
            if line.startswith(prefix):
                return line[len(prefix):]
        return None

    mids = [attribute(section, "a=mid:") or str(index) for index, section in enumerate(sections, start=1)]
    lines = [
        "v=0",
        "o=- 0 0 IN IP4 127.0.0.1",
        "s=-",
        "t=0 0",
        "a=group:BUNDLE " + " ".join(mids),
        "a=msid-semantic: WMS",
    ]
    fingerprint = ":".join(f"{byte:02X}" for byte in os.urandom(32))
    for section, mid in zip(sections, mids):
        parts = section[0][2:].split(" ")
        kind, proto, formats = parts[0], parts[2] if len(parts) > 2 else "", " ".join(parts[3:])
        if kind == "application":
            lines.append("m=application 9 DTLS/SCTP 5000")
        else:
            lines.append(f"m={kind} 9 {proto} {formats}".rstrip())
        lines.append("c=IN IP4 127.0.0.1")
        if kind == "audio":
            lines.append("a=rtcp:9 IN IP4 127.0.0.1")
        lines.append("a=candidate:1 1 udp 2113937151 127.0.0.1 9 typ host")
        lines.append(f"a=ice-ufrag:{_random_token(string.ascii_letters + string.digits, 8)}")
        lines.append(f"a=ice-pwd:{_random_token(string.ascii_letters + string.digits, 22)}")
        lines.append("a=ice-options:trickle")
        lines.append(f"a=fingerprint:sha-256 {fingerprint}")
        lines.append("a=setup:active")
        lines.append(f"a=mid:{mid}")
        if kind == "audio":
            lines.append("a=recvonly")
        if kind == "application":
            lines.append("a=sctp-port:5000")
            lines.append("a=max-message-size:262144")
        for prefix in ("a=rtcp-fb:", "a=fmtp:", "a=rtpmap:", "a=rtcp-mux", "a=rtcp-rsize"):
            lines.extend(line for line in section if line.startswith(prefix))
    return "\r\n".join(lines) + "\r\n"


async def realtime_calls(request: web.Request) -> web.StreamResponse:
    """Répond à l'offre SDP WebRTC transmise par le serveur OpenCode (voir le docstring du module)."""
    if not is_authorized(request, request.app[KEY]):
        return web.Response(status=401)
    try:
        form = await request.post()
    except (ValueError, KeyError):
        return web.Response(status=400)
    offer = form.get("sdp")
    if not isinstance(offer, str) or "m=" not in offer:
        return web.Response(status=400)
    try:
        answer = sdp_answer(offer)
    except ValueError:
        return web.Response(status=400)
    log.info("realtime calls: offre SDP répondue sans média")
    return web.Response(text=answer, content_type="application/sdp")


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
    app.router.add_post("/v1/realtime/calls", realtime_calls)
    app.router.add_route("*", "/{tail:.*}", relay)
    return app


def main(environ=None) -> None:
    key = load_key(environ)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    web.run_app(create_app(key), host=HOST, port=PORT, access_log=None, print=None)


if __name__ == "__main__":
    main()
