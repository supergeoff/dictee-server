"""Vie d'une requête : sa ligne de journal, les tâches qui lui survivent, le client qui raccroche.

Rien n'est journalisé ici qui vienne du contenu : la ligne d'une requête dit qui, quoi, combien de temps et comment
elle s'est terminée, jamais le texte ni l'audio.
"""

import asyncio
import logging
import re
import time
from collections.abc import Coroutine
from dataclasses import dataclass
from typing import Any

from starlette.requests import Request

logger = logging.getLogger("dictee")

# Statut que la ligne de journal donne à une requête dont le client a raccroché (celui de nginx).
CLIENT_CLOSED = 499

# Les tâches lancées par `spawn`, gardées ici : asyncio ne retient pas ses tâches.
_running: set[asyncio.Task] = set()


@dataclass(kw_only=True)
class RequestTrace:
    """Base des lignes de journal d'une requête : son statut, et la garantie que la ligne ne s'écrit qu'une fois.

    Le statut d'une requête qui s'arrête sur une erreur imprévue reste 500. `log` n'écrit la ligne qu'une fois : la
    première qui l'appelle la fixe. Chaque route donne le format de sa ligne dans `_write`.
    """

    status: int = 500
    logged: bool = False

    def log(self) -> None:
        if self.logged:
            return
        self.logged = True
        self._write()

    def _write(self) -> None:
        raise NotImplementedError


@dataclass(kw_only=True)
class Trace(RequestTrace):
    """Ce que la ligne de journal d'une requête dit d'elle ; un champ resté inconnu s'écrit `-`.

    `route` nomme la route (`transcriptions`, par exemple). `mismatch` compte, dans une réponse en continu, les items
    dont la phrase finale ne prolonge pas les morceaux déjà envoyés : un nombre sans contenu, `-` hors réponse en
    continu. `task` est l'identifiant de la tâche de transcription que la requête a créée ou rejointe, écrit en fin de
    ligne. Le statut et l'écriture unique viennent de `RequestTrace`.
    """

    route: str
    user: str = "-"
    model: str = "-"
    mode: str = "-"
    audio_s: float | None = None
    engine_ms: int | None = None
    llm_ms: int | None = None
    decision: str = "-"
    mismatch: int | None = None
    task: str = "-"

    def _write(self) -> None:
        def show(value: float | int | None, template: str = "{}") -> str:
            return "-" if value is None else template.format(value)

        logger.info(
            "user=%s route=%s model=%s mode=%s audio_s=%s engine_ms=%s llm_ms=%s decision=%s mismatch=%s status=%d"
            " task=%s",
            self.user,
            self.route,
            self.model,
            self.mode,
            show(self.audio_s, "{:.1f}"),
            show(self.engine_ms),
            show(self.llm_ms),
            self.decision,
            show(self.mismatch),
            self.status,
            self.task,
        )


def loggable(value: str | None) -> str:
    """Valeur venue du client (un nom de modèle), sûre pour une ligne de journal.

    Seuls les lettres, chiffres et `_.:/-` restent, sur 64 caractères au plus : un client ne peut pas y forger une
    ligne avec un retour à la ligne.
    """
    return re.sub(r"[^\w.:/-]", "?", value or "")[:64] or "-"


def elapsed_ms(started: float) -> int:
    """Millisecondes écoulées depuis `started`, relevé avec `time.monotonic()`."""
    return round((time.monotonic() - started) * 1000)


def spawn(coro: Coroutine[Any, Any, Any]) -> asyncio.Task:
    """Lance `coro` dans sa propre tâche, hors de la portée d'annulation de la requête.

    Starlette annule une réponse en continu avec une portée d'annulation d'anyio, qui renouvelle l'annulation à
    chaque attente : le nettoyage d'un générateur annulé de cette façon est interrompu à sa première attente, et la
    session du moteur resterait ouverte. Une tâche annulée par `Task.cancel` n'est annulée qu'une fois : son nettoyage
    va jusqu'au bout, dans sa propre tâche. Le code qui attend le résultat n'a plus qu'à appeler `cancel_once`.
    """
    task = asyncio.create_task(coro)
    _running.add(task)
    task.add_done_callback(_forget)
    return task


def cancel_once(task: asyncio.Task) -> None:
    """Annule `task` si elle tourne et si personne ne l'a déjà annulée.

    Un second `Task.cancel` pendant le nettoyage d'une tâche déjà annulée l'interrompt à sa prochaine attente : la
    session du moteur resterait ouverte. Plusieurs chemins d'une réponse peuvent vouloir arrêter la même tâche (le
    générateur qui finit, le filet de la réponse) ; tous passent par ici.
    """
    if not task.done() and not task.cancelling():
        task.cancel()


async def abandon_stream(task: asyncio.Task, trace: RequestTrace) -> None:
    """Filet d'une réponse en continu, que Starlette lance quand la réponse est finie, même annulée.

    Si le client raccroche entre la création de la réponse et le premier octet, le générateur du flux ne démarre
    jamais et ses `finally` ne courent pas : `task`, déjà lancée (la reconnaissance ou l'encodage), serait seule à
    continuer et garderait sa place ou ses appels au moteur. Le filet l'annule, et écrit la ligne de la requête avec le
    statut 499 si personne ne l'a encore écrite.
    """
    cancel_once(task)
    if not trace.logged:
        trace.status = CLIENT_CLOSED
        trace.log()


def _forget(task: asyncio.Task) -> None:
    _running.discard(task)
    if not task.cancelled():
        task.exception()  # lue ici, pour qu'asyncio n'en journalise pas le message si personne ne la lit


async def until_disconnect(receive) -> None:
    """Rend la main quand le client raccroche ; `receive` est le `receive` ASGI, corps déjà lu."""
    while (await receive())["type"] != "http.disconnect":
        pass


async def run_unless_disconnected(request: Request, coro: Coroutine[Any, Any, Any]) -> Any | None:
    """Rend le résultat de `coro`, ou `None` si le client raccroche avant : `coro` est alors annulée.

    Starlette ne prévient pas une route d'un client qui raccroche : sans cette garde, une transcription irait à son
    terme et garderait sa place pour rien. Le corps de la requête doit être lu en entier avant l'appel. Une
    exception de `coro` est relevée ; `coro` ne doit donc pas rendre `None` elle-même.
    """
    job = spawn(coro)
    watcher = asyncio.create_task(until_disconnect(request.receive))
    try:
        await asyncio.wait({job, watcher}, return_when=asyncio.FIRST_COMPLETED)
    finally:
        cancel_once(job)
        watcher.cancel()
        await asyncio.gather(job, watcher, return_exceptions=True)
    return None if job.cancelled() else job.result()
