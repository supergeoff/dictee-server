import asyncio
import base64
import json
import logging
import os
from types import SimpleNamespace
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import aiohttp
import pytest
from aiohttp import web
from multidict import CIMultiDict

GATE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GATE_DIR))

import gate  # noqa: E402

KEY = "cle-de-test-0123456789"
AUTH = {"Authorization": f"Bearer {KEY}"}
CLEAR = json.dumps({"type": "input_audio_buffer.clear"})
APPEND = json.dumps({"type": "input_audio_buffer.append", "audio": "AAAA"})


class FakeUpstream:
    """Serveur WebSocket de remplacement : renvoie chaque trame telle quelle et note ce qu'il reçoit."""

    def __init__(self):
        self.received: list[tuple[str, object]] = []
        self.path_qs: list[str] = []
        self.close_code: int | None = None
        self.closed = asyncio.Event()

    async def handler(self, request: web.Request) -> web.StreamResponse:
        ws = web.WebSocketResponse(max_msg_size=0)
        await ws.prepare(request)
        self.path_qs.append(request.path_qs)
        async for msg in ws:
            if msg.type == aiohttp.WSMsgType.TEXT:
                self.received.append(("text", msg.data))
                if msg.data == "ferme-moi":
                    await ws.close(code=4001)
                    break
                if msg.data == "coupe-net":
                    request.transport.abort()
                    break
                if msg.data == "emets-clear":
                    await ws.send_str(CLEAR)
                    continue
                await ws.send_str(msg.data)
            elif msg.type == aiohttp.WSMsgType.BINARY:
                self.received.append(("binary", msg.data))
                await ws.send_bytes(msg.data)
        self.close_code = ws.close_code
        self.closed.set()
        return ws


async def start(app: web.Application) -> tuple[web.AppRunner, int]:
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    return runner, site._server.sockets[0].getsockname()[1]


@asynccontextmanager
async def stack(key: str = KEY, upstream_up: bool = True):
    fake = FakeUpstream()
    fake_app = web.Application()
    fake_app.router.add_route("*", "/{tail:.*}", fake.handler)
    fake_runner, fake_port = await start(fake_app)
    if not upstream_up:
        await fake_runner.cleanup()
    gate_runner, gate_port = await start(gate.create_app(key, upstream=f"ws://127.0.0.1:{fake_port}"))
    try:
        yield f"127.0.0.1:{gate_port}", fake
    finally:
        await gate_runner.cleanup()
        if upstream_up:
            await fake_runner.cleanup()


async def wait_for_log(caplog, prefix: str, timeout: float = 5) -> None:
    async def poll():
        while not any(r.getMessage().startswith(prefix) for r in caplog.records if r.name == "gate"):
            await asyncio.sleep(0.02)

    await asyncio.wait_for(poll(), timeout)


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 20))


def test_request_without_key_gets_401_with_empty_body():
    async def go():
        async with stack() as (addr, _), aiohttp.ClientSession() as http:
            async with http.get(f"http://{addr}/v1/realtime") as resp:
                assert resp.status == 401
                assert await resp.read() == b""
            with pytest.raises(aiohttp.WSServerHandshakeError) as err:
                await http.ws_connect(f"http://{addr}/v1/realtime")
            assert err.value.status == 401

    run(go())


@pytest.mark.parametrize(
    "header",
    [
        f"Bearer {KEY}x",
        f"Bearer {KEY[:-1]}",
        "Bearer autre",
        f"bearer {KEY}",
        KEY,
        "Bearer ",
        f"Basic {KEY}",
    ],
)
def test_wrong_key_gets_401(header):
    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            headers = {"Authorization": header}
            async with http.get(f"http://{addr}/", headers=headers) as resp:
                assert resp.status == 401
                assert await resp.read() == b""
            with pytest.raises(aiohttp.WSServerHandshakeError) as err:
                await http.ws_connect(f"http://{addr}/v1/realtime", headers=headers)
            assert err.value.status == 401
            assert fake.path_qs == []

    run(go())


def test_startup_is_refused_without_key():
    for env in ({}, {"CONVERSATION_GATE_KEY": ""}):
        with pytest.raises(SystemExit) as err:
            gate.load_key(env)
        assert err.value.code not in (0, None)
    assert gate.load_key({"CONVERSATION_GATE_KEY": KEY}) == KEY
    with pytest.raises(ValueError):
        gate.create_app("")


def test_process_exits_with_an_error_without_key():
    env = {k: v for k, v in os.environ.items() if k != "CONVERSATION_GATE_KEY"}
    for extra in ({}, {"CONVERSATION_GATE_KEY": ""}):
        proc = subprocess.run(
            [sys.executable, str(GATE_DIR / "gate.py")],
            env={**env, **extra},
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert proc.returncode != 0
        assert "CONVERSATION_GATE_KEY" in proc.stderr


def test_text_and_binary_frames_go_both_ways_unchanged_and_in_order():
    frames = [
        ("text", "premier"),
        ("binary", b"\x00\x01\xff\xfe"),
        ("text", json.dumps({"type": "session.update", "session": {"a": [1, 2]}}, indent=3)),
        ("binary", b""),
        ("text", "é 日本語"),
        ("binary", bytes(range(256)) * 40),
    ]

    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime", headers=AUTH) as ws:
                for kind, data in frames:
                    await (ws.send_str(data) if kind == "text" else ws.send_bytes(data))
                echoes = []
                for _ in frames:
                    msg = await ws.receive()
                    kind = "text" if msg.type == aiohttp.WSMsgType.TEXT else "binary"
                    echoes.append((kind, msg.data))
            assert fake.received == frames
            assert echoes == frames

    run(go())


def assert_silence_frame(text: str) -> None:
    event = json.loads(text)
    assert event["type"] == "input_audio_buffer.append"
    assert base64.b64decode(event["audio"]) == bytes(48_000)


def test_clear_event_is_replaced_by_two_seconds_of_silence_before_the_next_frame():
    later = json.dumps({"type": "input_audio_buffer.append", "audio": "BBBB"})

    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime", headers=AUTH) as ws:
                await ws.send_str(APPEND)
                await ws.send_str(CLEAR)
                await ws.send_str(later)
                while True:
                    msg = await ws.receive()
                    assert msg.type == aiohttp.WSMsgType.TEXT
                    if msg.data == later:
                        break
            assert len(fake.received) == 4
            assert fake.received[0] == ("text", APPEND)
            assert fake.received[3] == ("text", later)
            for kind, data in fake.received[1:3]:
                assert kind == "text"
                assert_silence_frame(data)

    run(go())


def test_only_the_exact_clear_event_is_replaced_and_other_frames_pass_unchanged():
    other = json.dumps({"type": "conversation.item.create", "item": {"text": "input_audio_buffer.clear"}})
    spaced = '{ "type" :  "input_audio_buffer.clear" , "event_id": "x" }'
    plain = "pas du json input_audio_buffer.clear"
    bracket = '["input_audio_buffer.clear"]'

    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime", headers=AUTH) as ws:
                for frame in (CLEAR, spaced, APPEND, other, plain, bracket):
                    await ws.send_str(frame)
                while True:
                    msg = await ws.receive()
                    assert msg.type == aiohttp.WSMsgType.TEXT
                    if msg.data == bracket:
                        break
            assert len(fake.received) == 8
            for _, data in fake.received[:4]:
                assert_silence_frame(data)
            assert fake.received[4:] == [("text", APPEND), ("text", other), ("text", plain), ("text", bracket)]

    run(go())


def test_clear_event_from_the_server_is_forwarded_to_the_client():
    async def go():
        async with stack() as (addr, _), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime", headers=AUTH) as ws:
                await ws.send_str("emets-clear")
                msg = await ws.receive()
                assert (msg.type, msg.data) == (aiohttp.WSMsgType.TEXT, CLEAR)

    run(go())


def test_path_and_query_are_preserved():
    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            for target in ("/v1/realtime?model=medium&x=a%20b", "/autre/chemin", "/"):
                async with http.ws_connect(f"http://{addr}{target}", headers=AUTH) as ws:
                    await ws.send_str("ping")
                    await ws.receive()
            assert fake.path_qs == ["/v1/realtime?model=medium&x=a%20b", "/autre/chemin", "/"]

    run(go())


def test_upstream_down_closes_the_client_with_1011():
    async def go():
        async with stack(upstream_up=False) as (addr, _), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime", headers=AUTH) as ws:
                msg = await ws.receive()
                assert msg.type == aiohttp.WSMsgType.CLOSE
                assert msg.data == 1011

    run(go())


def test_authorized_request_that_is_not_a_websocket_gets_404():
    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.get(f"http://{addr}/v1/realtime", headers=AUTH) as resp:
                assert resp.status == 404
            async with http.post(f"http://{addr}/", headers=AUTH, data=b"x") as resp:
                assert resp.status == 404
            assert fake.path_qs == []

    run(go())


def test_client_close_code_reaches_the_upstream():
    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime", headers=AUTH) as ws:
                await ws.send_str("ping")
                await ws.receive()
                await ws.close(code=4002)
            await asyncio.wait_for(fake.closed.wait(), 5)
            assert fake.close_code == 4002

    run(go())


@pytest.mark.parametrize(
    ("frame", "code"),
    [
        pytest.param("ferme-moi", 4001, id="code-du-service-transmis-au-client"),
        pytest.param("coupe-net", 1011, id="coupure-sans-code-donne-1011"),
    ],
)
def test_upstream_close_reaches_the_client(frame, code):
    async def go():
        async with stack() as (addr, _), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime", headers=AUTH) as ws:
                await ws.send_str(frame)
                msg = await ws.receive()
                assert msg.type == aiohttp.WSMsgType.CLOSE
                assert msg.data == code

    run(go())


def test_logs_one_line_per_open_and_close_with_the_replaced_count_and_no_secret(caplog):
    secret_frame = "contenu-de-trame-secret"

    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime?model=medium", headers=AUTH) as ws:
                await ws.send_str(CLEAR)
                await ws.send_str(CLEAR)
                await ws.send_str(secret_frame)
                await ws.receive()
            await asyncio.wait_for(fake.closed.wait(), 5)
            await wait_for_log(caplog, "close ")

    with caplog.at_level(logging.DEBUG, logger="gate"):
        run(go())
    lines = [r.getMessage() for r in caplog.records if r.name == "gate"]
    assert len([m for m in lines if m.startswith("open ")]) == 1
    closes = [m for m in lines if m.startswith("close ")]
    assert len(closes) == 1
    assert "replaced_clear=2" in closes[0]
    text = "\n".join(lines)
    for forbidden in (KEY, secret_frame, "Bearer", "model=medium", "input_audio_buffer"):
        assert forbidden not in text


def test_large_text_and_binary_frames_are_relayed_unchanged():
    text = json.dumps({"type": "input_audio_buffer.append", "audio": "A" * 60_000})
    binary = os.urandom(5 * 2**20)

    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime", headers=AUTH, max_msg_size=0) as ws:
                await ws.send_str(text)
                await ws.send_bytes(binary)
                first = await ws.receive()
                second = await ws.receive()
            assert (first.type, first.data) == (aiohttp.WSMsgType.TEXT, text)
            assert (second.type, second.data) == (aiohttp.WSMsgType.BINARY, binary)
            assert fake.received == [("text", text), ("binary", binary)]

    run(go())


@pytest.mark.parametrize("method", ["HEAD", "OPTIONS"])
def test_head_and_options_without_key_get_401(method):
    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.request(method, f"http://{addr}/v1/realtime") as resp:
                assert resp.status == 401
                assert await resp.read() == b""
            assert fake.path_qs == []

    run(go())


def test_two_authorization_headers_with_a_wrong_first_one_get_401():
    headers = CIMultiDict([("Authorization", "Bearer faux"), ("Authorization", f"Bearer {KEY}")])

    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.get(f"http://{addr}/", headers=headers) as resp:
                assert resp.status == 401
            with pytest.raises(aiohttp.WSServerHandshakeError) as err:
                await http.ws_connect(f"http://{addr}/v1/realtime", headers=headers)
            assert err.value.status == 401
            assert fake.path_qs == []

    run(go())


def test_idle_connection_stays_open_for_three_seconds():
    async def go():
        async with stack() as (addr, _), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime", headers=AUTH) as ws:
                await asyncio.sleep(3)
                assert not ws.closed
                await ws.send_str("toujours la")
                msg = await ws.receive()
                assert (msg.type, msg.data) == (aiohttp.WSMsgType.TEXT, "toujours la")

    run(go())


@pytest.mark.parametrize("code", [None, 1005, 1006, 1015])
def test_upstream_close_without_a_usable_code_maps_to_1011(code):
    assert gate.close_code(SimpleNamespace(close_code=code), default=1011) == 1011


def test_client_close_without_a_code_maps_to_1000():
    assert gate.close_code(SimpleNamespace(close_code=None)) == 1000
    assert gate.close_code(SimpleNamespace(close_code=1005)) == 1000
    assert gate.close_code(SimpleNamespace(close_code=4002)) == 4002


def test_a_frame_that_makes_the_json_parser_recurse_too_deep_is_forwarded():
    deep = "[" * 200_000 + "input_audio_buffer.clear"
    with pytest.raises(RecursionError):
        json.loads(deep)
    assert gate.is_clear(deep) is False
    assert gate.is_clear(CLEAR) is True

    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.ws_connect(f"http://{addr}/v1/realtime", headers=AUTH) as ws:
                await ws.send_str(deep)
                msg = await ws.receive()
                assert msg.data == deep
            assert fake.received == [("text", deep)]

    run(go())


def test_target_that_does_not_start_with_a_slash_gets_400_before_any_upstream_connection():
    async def go():
        async with stack() as (addr, fake):
            host, port = addr.split(":")
            reader, writer = await asyncio.open_connection(host, int(port))
            writer.write(
                (
                    f"GET http://exemple.invalid/v1/realtime HTTP/1.1\r\nHost: {addr}\r\n"
                    f"Authorization: Bearer {KEY}\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n"
                    "Sec-WebSocket-Version: 13\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n\r\n"
                ).encode()
            )
            await writer.drain()
            status = (await asyncio.wait_for(reader.readline(), 5)).decode()
            writer.close()
            assert " 400 " in status, status
            assert fake.path_qs == []

    run(go())


OFFER = "\r\n".join(
    [
        "v=0",
        "o=- 461... 2 IN IP4 127.0.0.1",
        "s=-",
        "t=0 0",
        "a=group:BUNDLE 0 1",
        "a=extmap-allow-mixed",
        "a=msid-semantic: WMS microphone*",
        "m=audio 9 UDP/TLS/RTP/SAVPF 111 126",
        "c=IN IP4 0.0.0.0",
        "a=rtcp:9 IN IP4 0.0.0.0",
        "a=ice-ufrag:offreufrag",
        "a=ice-pwd:offrepwd123456789012",
        "a=ice-options:trickle",
        "a=fingerprint:sha-256 AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99",
        "a=setup:actpass",
        "a=mid:0",
        "a=extmap:1 urn:ietf:params:rtp-hdrext:ssrc-audio-level",
        "a=sendonly",
        "a=rtcp-mux",
        "a=rtcp-rsize",
        "a=rtpmap:111 opus/48000/2",
        "a=rtcp-fb:111 transport-cc",
        "a=fmtp:111 minptime=10;useinbandfec=1",
        "a=rtpmap:126 telephone-event/8000",
        "a=fmtp:126 0-13",
        "a=candidate:1 1 udp 2113937151 192.168.1.10 53421 typ host",
        "m=application 9 DTLS/SCTP 5000",
        "c=IN IP4 0.0.0.0",
        "a=ice-ufrag:offreufrag",
        "a=ice-pwd:offrepwd123456789012",
        "a=ice-options:trickle",
        "a=fingerprint:sha-256 AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99",
        "a=setup:actpass",
        "a=mid:1",
        "a=sctp-port:5000",
        "a=max-message-size:262144",
        "",
    ]
)


def test_sdp_answer_rebuilds_each_offer_section_on_port_9_without_any_reachable_candidate():
    answer = gate.sdp_answer(OFFER)
    lines = answer.split("\r\n")
    assert lines[0] == "v=0"
    assert "a=group:BUNDLE 0 1" in lines
    assert "m=audio 9 UDP/TLS/RTP/SAVPF 111 126" in lines
    assert "m=application 9 DTLS/SCTP 5000" in lines
    assert lines.count("a=setup:active") == 2
    assert "a=mid:0" in lines and "a=mid:1" in lines
    assert "a=recvonly" in lines
    assert "a=rtpmap:111 opus/48000/2" in lines
    assert "a=sctp-port:5000" in lines
    candidates = [line for line in lines if line.startswith("a=candidate:")]
    assert len(candidates) == 2
    assert all("127.0.0.1 9 typ host" in candidate for candidate in candidates)
    fingerprints = [line for line in lines if line.startswith("a=fingerprint:sha-256 ")]
    assert len(fingerprints) == 2
    assert all(line.count(":") == 32 for line in fingerprints)
    assert "offreufrag" not in answer
    assert "192.168.1.10" not in answer


def test_sdp_answer_without_media_section_is_refused():
    with pytest.raises(ValueError):
        gate.sdp_answer("v=0\r\no=- 0 0 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\n")


def test_realtime_calls_without_key_gets_401_and_with_key_answers_the_offer():
    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            async with http.post(f"http://{addr}/v1/realtime/calls", data={"sdp": OFFER, "session": "{}"}) as resp:
                assert resp.status == 401
                assert await resp.read() == b""
            async with http.post(
                f"http://{addr}/v1/realtime/calls", data={"sdp": OFFER, "session": "{}"}, headers=AUTH
            ) as resp:
                assert resp.status == 200
                assert resp.content_type == "application/sdp"
                body = await resp.text()
            assert body.startswith("v=0\r\n")
            assert "m=audio 9 UDP/TLS/RTP/SAVPF 111 126" in body
            assert "m=application 9 DTLS/SCTP 5000" in body
            assert fake.path_qs == []

    run(go())


def test_realtime_calls_without_a_usable_offer_gets_400():
    async def go():
        async with stack() as (addr, fake), aiohttp.ClientSession() as http:
            for data in ({}, {"session": "{}"}, {"sdp": "v=0\r\n"}, {"sdp": ""}):
                async with http.post(f"http://{addr}/v1/realtime/calls", data=data, headers=AUTH) as resp:
                    assert resp.status == 400
            assert fake.path_qs == []

    run(go())


def test_session_has_a_bounded_connect_timeout_and_no_total_or_read_timeout():
    async def go():
        runner, _ = await start(gate.create_app(KEY, upstream="ws://127.0.0.1:1"))
        try:
            timeout = runner.app[gate.SESSION].timeout
            assert timeout.connect == 10
            assert timeout.sock_connect == 10
            assert timeout.total is None
            assert timeout.sock_read is None
        finally:
            await runner.cleanup()

    run(go())
