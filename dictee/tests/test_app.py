import asyncio
import logging
import time
from pathlib import Path

import anyio
import httpx
from conftest import audio_task
from fakes import engines_of
from starlette.routing import WebSocketRoute
from starlette.testclient import TestClient

from dictee.app import create_app
from dictee.db import Database
from dictee.errors import ApiError
from dictee.modes import MODELS, Mode
from dictee.processing import task_dir
from dictee.runner import LongLane, TaskRunner
from dictee.taskstore import TaskStatus, TaskStore


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_models_lists_the_three_transcription_models(client, service_headers):
    body = client.get("/v1/models", headers=service_headers).json()
    assert body["object"] == "list"
    assert {m["id"] for m in body["data"]} == {"dictee", "dictee-clean", "dictee-diarize"}


def test_models_follow_the_openai_model_shape(client, service_headers):
    for model in client.get("/v1/models", headers=service_headers).json()["data"]:
        assert model["object"] == "model"
        assert model["created"] == 0
        assert model["owned_by"] == "dictee"


def test_v1_routes_require_a_key(client, service_headers):
    assert client.get("/v1/models").status_code == 401
    assert client.get("/v1/models", headers=service_headers).status_code == 200


def test_every_v1_route_refuses_a_call_without_a_key(client):
    # Garde pour les routes à venir : toute route /v1 ajoutée à l'app doit exiger une clé
    # avant de lire le corps de la requête. Une route WebSocket répond par l'erreur d'OpenAI avant tout événement.
    v1_routes = [route for route in client.app.routes if route.path.startswith("/v1/")]
    assert v1_routes
    for route in v1_routes:
        if isinstance(route, WebSocketRoute):
            with client.websocket_connect(route.path) as ws:
                assert ws.receive_json()["error"]["code"] == "invalid_api_key", f"{route.path} opened without a key"
            continue
        for method in route.methods - {"HEAD"}:
            r = client.request(method, route.path)
            assert r.status_code == 401, f"{method} {route.path} answered {r.status_code} without a key"


def test_refused_key_uses_the_openai_envelope(client):
    r = client.get("/v1/models", headers={"Authorization": "Bearer dk_unknown"})
    assert r.status_code == 401
    error = r.json()["error"]
    assert error["type"] == "invalid_request_error"
    assert error["code"] == "invalid_api_key"
    assert error["param"] is None
    assert "dk_unknown" not in error["message"]


def test_personal_key_opens_the_v1_routes_until_it_is_revoked(client, db):
    uid = db.upsert_user("sub-1", "a@example.org", "A")
    key = db.create_key(uid, "Android")
    headers = {"Authorization": f"Bearer {key}"}
    assert client.get("/v1/models", headers=headers).status_code == 200
    db.revoke_key(uid, db.list_keys(uid)[0].id)
    assert client.get("/v1/models", headers=headers).status_code == 401


def test_unknown_route_uses_the_openai_envelope(client):
    r = client.get("/v1/nope")
    assert r.status_code == 404
    assert r.json()["error"]["type"] == "invalid_request_error"


def test_envelope_always_carries_the_four_openai_fields(client):
    error = client.get("/v1/nope").json()["error"]
    assert error == {
        "message": "Not Found",
        "type": "invalid_request_error",
        "param": None,
        "code": None,
    }


def test_method_not_allowed_keeps_its_allow_header(client):
    r = client.post("/health")
    assert r.status_code == 405
    assert r.json()["error"]["message"] == "Method Not Allowed"
    assert "GET" in r.headers["allow"]


async def _raise_api_error(request):
    raise ApiError(400, "input must not be empty", param="input", code="empty_input")


def test_api_error_is_rendered_in_the_openai_envelope(settings):
    app = create_app(settings)
    app.add_route("/boom", _raise_api_error)
    with TestClient(app) as test_client:
        r = test_client.get("/boom")
    assert r.status_code == 400
    assert r.json() == {
        "error": {
            "message": "input must not be empty",
            "type": "invalid_request_error",
            "param": "input",
            "code": "empty_input",
        }
    }


def test_app_keeps_settings_and_creates_its_own_http_client(settings):
    app = create_app(settings)
    assert app.state.settings is settings
    assert app.state.engines is None
    with TestClient(app):
        http = app.state.http
        assert isinstance(http, httpx.AsyncClient)
        assert not http.is_closed
    assert http.is_closed


def test_models_route_lists_the_models_of_the_modes_module(client, service_headers):
    body = client.get("/v1/models", headers=service_headers).json()
    assert tuple(model["id"] for model in body["data"]) == MODELS


def test_app_builds_the_engine_client_at_startup_over_its_own_http_client(settings, monkeypatch):
    built = []
    monkeypatch.setattr("dictee.app.build_engines", lambda *args: built.append(args) or "engines")
    app = create_app(settings)
    assert app.state.engines is None
    with TestClient(app):
        assert app.state.engines == "engines"
        assert built == [(settings, app.state.http)]


def test_app_builds_the_engine_client_over_an_injected_http_client(settings, monkeypatch):
    built = []
    monkeypatch.setattr("dictee.app.build_engines", lambda *args: built.append(args) or "engines")
    http = httpx.AsyncClient()
    with TestClient(create_app(settings, http=http)):
        assert built == [(settings, http)]
    anyio.run(http.aclose)


def test_app_starts_its_task_runner_and_creates_the_task_folder(settings):
    app = create_app(settings)
    assert isinstance(app.state.store, TaskStore)
    assert isinstance(app.state.lane, LongLane)
    assert not hasattr(app.state, "gate")  # la file des tâches longues sert aussi les flux : plus de porte à part
    assert not settings.tasks_dir.exists()
    with TestClient(app):
        assert isinstance(app.state.runner, TaskRunner)
        assert settings.tasks_dir.is_dir()
        # Une place pour la tâche qui tourne, `max_queued_long` pour celles qui attendent.
        places = [app.state.lane.reserve() for _ in range(settings.max_queued_long + 1)]
        assert app.state.lane.full and len(places) == settings.max_queued_long + 1


def test_the_long_lane_waits_for_the_file_engine_to_settle(settings, fake_engine, fake_llm):
    # La file des tâches longues attend que le moteur de transcription ait fini les requêtes abandonnées.
    app = create_app(settings, engines=engines_of(fake_engine), http=fake_llm.http)

    async def waits_then_enters() -> bool:
        fake_engine.settling = anyio.Event()

        async def take_a_turn() -> None:
            async with app.state.lane.reserve().turn():
                pass

        entering = asyncio.create_task(take_a_turn())
        await asyncio.sleep(0.05)
        waited = not entering.done()
        fake_engine.settling.set()
        with anyio.fail_after(2):
            await entering
        return waited

    assert anyio.run(waits_then_enters)


def test_app_resumes_an_unfinished_task_at_startup_with_its_own_clients(settings, services, fake_engine, fake_llm):
    task = audio_task(services, 3.0, mode=Mode.CLEAN)
    app = create_app(settings, engines=engines_of(fake_engine), http=fake_llm.http)
    with TestClient(app):
        deadline = time.monotonic() + 5.0
        while app.state.store.get(task.id).status is not TaskStatus.COMPLETED and time.monotonic() < deadline:
            time.sleep(0.01)
        done = app.state.store.get(task.id)
    assert done.status is TaskStatus.COMPLETED
    assert (done.result.text, done.result.cleaned) == ("Bonjour à tous. Salut.", fake_llm.reply)
    assert not task_dir(settings, task.id).exists()


def test_app_stops_its_task_runner_at_shutdown_and_leaves_the_task_to_resume(settings, services, fake_engine, fake_llm):
    task = audio_task(services, 3.0)
    held = anyio.Event()
    fake_engine.release = held
    app = create_app(settings, engines=engines_of(fake_engine), http=fake_llm.http)
    with TestClient(app):
        deadline = time.monotonic() + 5.0
        while not fake_engine.chunk_calls and time.monotonic() < deadline:
            time.sleep(0.01)
        assert fake_engine.chunk_calls
    assert services.store.get(task.id).status is TaskStatus.IN_PROGRESS
    assert (task_dir(settings, task.id) / "audio.wav").exists()


async def _fail(request):
    raise RuntimeError("secret transcript text")


def test_unexpected_error_is_a_generic_500_in_the_openai_envelope(settings, caplog):
    app = create_app(settings)
    app.add_route("/boom", _fail)
    caplog.set_level(logging.INFO)
    with TestClient(app, raise_server_exceptions=False) as test_client:
        r = test_client.get("/boom")
    assert r.status_code == 500
    assert r.json() == {
        "error": {
            "message": "The server failed to process the request.",
            "type": "server_error",
            "param": None,
            "code": None,
        }
    }
    assert "RuntimeError" in caplog.text
    assert "secret transcript text" not in caplog.text
    assert "secret transcript text" not in r.text


def test_app_opens_the_database_at_the_configured_path(settings):
    app = create_app(settings)
    assert isinstance(app.state.db, Database)
    assert Path(settings.db_path).exists()


def test_injected_clients_are_used_and_left_open(settings):
    engines = object()
    http = httpx.AsyncClient()
    app = create_app(settings, engines=engines, http=http)
    with TestClient(app):
        assert app.state.engines is engines
        assert app.state.http is http
    assert not http.is_closed
    anyio.run(http.aclose)
