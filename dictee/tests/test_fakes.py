"""Faux moteur : ses appels par morceaux et sa disponibilité font ce que sa docstring dit."""

import asyncio
import io
import wave
from dataclasses import replace

import anyio
import pytest
from fakes import FINALS, FakeEngine

from dictee.engines.ports import EngineUnavailable
from dictee.types import Final

pytestmark = pytest.mark.anyio


def wav_of(seconds: float) -> bytes:
    """WAV PCM16 mono 16 kHz de silence, de `seconds` secondes."""
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(bytes(2 * int(16000 * seconds)))
    return out.getvalue()


async def chunk(engine: FakeEngine, seconds: float = 1.0) -> Final:
    return await engine.transcribe_chunk(wav_of(seconds), language="fr", phrases=[])


async def test_a_chunk_is_noted_with_its_settings_and_its_seconds():
    engine = FakeEngine()
    await engine.transcribe_chunk(wav_of(2.5), language="fr", phrases=["Nemotron"])
    assert engine.chunk_calls == [{"chunk": True, "language": "fr", "phrases": ["Nemotron"], "seconds": 2.5}]
    assert engine.calls == engine.chunk_calls


async def test_a_chunk_gives_the_four_words_of_the_finals_without_a_speaker_by_default():
    final = await chunk(FakeEngine())
    assert final.text == "Bonjour à tous. Salut."
    assert [word.text for word in final.words] == ["Bonjour", "à", "tous.", "Salut."]
    assert final.words == tuple(replace(word, speaker=None) for each in FINALS for word in each.words)


async def test_the_chunks_come_in_turn_and_the_last_one_repeats():
    engine = FakeEngine(chunks=[Final("un", ()), Final("deux", ())])
    assert [(await chunk(engine)).text for _ in range(3)] == ["un", "deux", "deux"]


async def test_a_chunk_that_is_an_exception_is_raised_in_its_turn():
    engine = FakeEngine(chunks=[Final("un", ()), EngineUnavailable("down"), Final("trois", ())])
    assert (await chunk(engine)).text == "un"
    with pytest.raises(EngineUnavailable, match="down"):
        await chunk(engine)
    assert (await chunk(engine)).text == "trois"


async def test_release_holds_the_first_chunk_only():
    release = anyio.Event()
    engine = FakeEngine(chunks=[Final("un", ()), Final("deux", ())], release=release)
    first = asyncio.create_task(chunk(engine))
    await asyncio.sleep(0.05)
    assert len(engine.chunk_calls) == 1 and not first.done()
    assert (await asyncio.wait_for(chunk(engine), 1)).text == "deux"
    assert not first.done()
    release.set()
    assert (await asyncio.wait_for(first, 1)).text == "un"


async def test_release_stays_in_place_and_a_new_event_holds_the_next_transcription():
    release = anyio.Event()
    engine = FakeEngine(release=release)
    held = asyncio.create_task(chunk(engine))
    await asyncio.sleep(0.05)
    # La transcription retenue a pris l'événement : le test le retrouve dans `release` pour le poser.
    assert engine.release is release and not held.done()
    engine.release.set()
    await asyncio.wait_for(held, 1)
    engine.release = anyio.Event()
    again = asyncio.create_task(chunk(engine))
    await asyncio.sleep(0.05)
    assert not again.done()
    engine.release.set()
    await asyncio.wait_for(again, 1)


async def test_release_goes_to_the_first_transcription_of_either_kind(tmp_path):
    release = anyio.Event()
    engine = FakeEngine(finals=FINALS, release=release)
    path = tmp_path / "audio.wav"
    path.write_bytes(wav_of(1.0))

    async def transcribe() -> list:
        return [event async for event in engine.transcribe(path, language="fr", phrases=[])]

    held = asyncio.create_task(transcribe())
    await asyncio.sleep(0.05)
    assert not held.done()
    await asyncio.wait_for(chunk(engine), 1)
    release.set()
    assert await asyncio.wait_for(held, 1)


async def test_ready_is_noted_and_true_by_default():
    engine = FakeEngine()
    assert await engine.ready() is True
    assert engine.ready_calls == [{"ready": True}]
    assert engine.calls == engine.ready_calls


async def test_the_ready_answers_come_in_turn_and_the_last_one_repeats():
    engine = FakeEngine(ready_answers=[False, False, True])
    assert [await engine.ready() for _ in range(4)] == [False, False, True, True]


async def session(engine: FakeEngine, path) -> list:
    """Les événements d'une session de `transcribe` sur le WAV `path`."""
    return [event async for event in engine.transcribe(path, language="fr", phrases=[])]


@pytest.fixture
def wav_path(tmp_path):
    path = tmp_path / "audio.wav"
    path.write_bytes(wav_of(1.0))
    return path


async def test_the_transcribe_errors_come_one_per_call_and_none_is_a_call_without_error(wav_path):
    engine = FakeEngine(finals=FINALS, transcribe_errors=[EngineUnavailable("lost"), None])
    with pytest.raises(EngineUnavailable, match="lost"):
        await session(engine, wav_path)
    assert len(await session(engine, wav_path)) == len(FINALS)
    assert len(await session(engine, wav_path)) == len(FINALS)
    assert len(engine.transcribe_calls) == 3
    assert engine.sessions_closed == 3


async def test_the_error_applies_again_once_the_transcribe_errors_are_used_up(wav_path):
    engine = FakeEngine(finals=FINALS, error=EngineUnavailable("down"), transcribe_errors=[None])
    assert len(await session(engine, wav_path)) == len(FINALS)
    with pytest.raises(EngineUnavailable, match="down"):
        await session(engine, wav_path)


async def test_the_error_alone_still_fails_every_session(wav_path):
    engine = FakeEngine(finals=FINALS, error=EngineUnavailable("down"))
    for _ in range(2):
        with pytest.raises(EngineUnavailable, match="down"):
            await session(engine, wav_path)


async def test_on_chunk_is_called_first_in_every_chunk():
    seen = []
    engine = FakeEngine()
    engine.on_chunk = lambda: seen.append(len(engine.chunk_calls))
    await chunk(engine)
    await chunk(engine)
    assert seen == [0, 1]
