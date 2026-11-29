"""Les trois rôles du moteur audio : fabrique, choix par réglage et capacités déclarées."""

from dataclasses import replace

import anyio
import httpx
import pytest
from conftest import REQUIRED_ENV
from fakes import FakeEngine

from dictee.engines import Engines
from dictee.engines.crispasr import CrispasrTranscriber
from dictee.engines.crispasr_stream import CrispasrLive
from dictee.engines.factory import _check, build_engines
from dictee.engines.openai_tts import OpenAISpeech
from dictee.settings import ENGINE_NAMES, Settings


def _settings(**env: str) -> Settings:
    return Settings.from_env({**REQUIRED_ENV, **env})


@pytest.fixture
def http():
    client = httpx.AsyncClient()
    yield client
    anyio.run(client.aclose)


def test_build_engines_defaults_to_crispasr_and_openai(http):
    engines = build_engines(_settings(), http)

    assert isinstance(engines.stt, CrispasrTranscriber)
    assert isinstance(engines.live, CrispasrLive)
    assert isinstance(engines.tts, OpenAISpeech)


@pytest.mark.parametrize("variable", ["STT_ENGINE", "LIVE_ENGINE", "TTS_ENGINE"])
def test_unknown_engine_names_the_variable(variable, http):
    # `Settings.from_env` refuse déjà ce nom : la fabrique garde sa propre garde pour des réglages construits autrement.
    settings = replace(_settings(), **{variable.lower(): "foo"})
    with pytest.raises(ValueError, match=rf"{variable}.*foo"):
        build_engines(settings, http)


@pytest.mark.parametrize(
    ("variable", "name"), [(variable, name) for variable, names in ENGINE_NAMES.items() for name in names]
)
def test_the_factory_builds_every_accepted_engine_name(variable, name, http):
    # La table des fabriques et `ENGINE_NAMES` sont écrites à part : un nom accepté que la fabrique ne saurait pas
    # construire passerait la garde puis lèverait `KeyError` au démarrage.
    engines = build_engines(replace(_settings(), **{variable.lower(): name}), http)

    assert {"STT_ENGINE": engines.stt, "LIVE_ENGINE": engines.live, "TTS_ENGINE": engines.tts}[variable] is not None


def test_crispasr_receives_its_address_its_key_and_the_diarization_method(http, monkeypatch):
    created = []
    monkeypatch.setattr(
        "dictee.engines.factory.CrispasrTranscriber",
        lambda *args, **kwargs: created.append((args, kwargs)) or FakeEngine(),
    )

    build_engines(_settings(CRISPASR_API_KEY="key", DIAR_METHOD="pyannote"), http)

    assert created == [(("http://crispasr:8080", "key", http), {"diar_method": "pyannote"})]


def test_each_role_has_its_own_adapter(http):
    engines = build_engines(_settings(), http)

    assert len({id(engines.stt), id(engines.live), id(engines.tts)}) == 3


def test_engine_without_speakers_is_refused_at_startup():
    fake = FakeEngine()
    fake.speakers = False

    with pytest.raises(ValueError, match="STT_ENGINE.*dictee-diarize"):
        _check(Engines(stt=fake, live=fake, tts=fake))


def test_openai_speech_receives_its_address_and_its_sample_rate(http):
    engines = build_engines(_settings(TTS_URL="http://phonon.test:8880", TTS_SAMPLE_RATE="16000"), http)

    assert isinstance(engines.tts, OpenAISpeech)
    assert engines.tts.sample_rate == 16000


def test_crispasr_stream_receives_its_settings_with_split_stream_args(http, monkeypatch):
    created = []
    monkeypatch.setattr(
        "dictee.engines.factory.CrispasrLive", lambda *args, **kwargs: created.append((args, kwargs)) or FakeEngine()
    )

    build_engines(
        _settings(
            LIVE_COMMAND="/opt/crispasr/crispasr",
            LIVE_MODEL_PATH="/models/live.gguf",
            LIVE_VAD_MODEL_PATH="/models/vad.bin",
            LIVE_MAX_SESSIONS="3",
            LIVE_THREADS="2",
            LIVE_STREAM_ARGS="--stream-length 8000 --keep 'a b'",
        ),
        http,
    )

    assert created == [
        (
            ("/opt/crispasr/crispasr", "/models/live.gguf"),
            {
                "vad_model_path": "/models/vad.bin",
                "max_sessions": 3,
                "threads": 2,
                "stream_args": ["--stream-length", "8000", "--keep", "a b"],
            },
        )
    ]
