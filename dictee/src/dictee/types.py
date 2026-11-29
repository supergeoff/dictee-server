"""Types partagés entre les moteurs audio, la reformulation et les routes."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float
    speaker: str | None = None


@dataclass(frozen=True)
class Final:
    """Phrase finale d'une session de transcription en continu."""

    text: str
    words: tuple[Word, ...]


@dataclass(frozen=True)
class Partial:
    """Morceau de texte que le moteur produit en cours de session, avant la phrase finale de son item."""

    text: str


@dataclass(frozen=True)
class Committed:
    """Le moteur a fini la prise de parole validée par un commit : tous ses textes sont partis avant lui."""


@dataclass(frozen=True)
class Cleared:
    """Le moteur a vidé, à la demande du client, l'audio de la prise de parole en cours."""


@dataclass(frozen=True)
class Segment:
    id: str
    start: float
    end: float
    speaker: str
    text: str


@dataclass(frozen=True)
class Transcript:
    text: str
    words: tuple[Word, ...]
    duration: float
    language: str
    segments: tuple[Segment, ...] | None = None
