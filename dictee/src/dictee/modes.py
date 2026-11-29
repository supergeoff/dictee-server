"""Choix du traitement d'une transcription d'après le modèle et le format demandés, et codes de langue."""

import re
from enum import Enum

from dictee.errors import ApiError

MODELS = ("dictee", "dictee-clean", "dictee-diarize")
RESPONSE_FORMATS = ("json", "text", "srt", "vtt", "verbose_json", "diarized_json")

# Une langue absente ou `auto` : aucune langue n'est imposée au moteur. La réponse la dit alors `und`, le code ISO d'une
# langue indéterminée, car les adaptateurs ne lisent pas la langue que le moteur annonce.
AUTO_LANGUAGE = "auto"
UNDETERMINED_LANGUAGE = "und"

# Les modèles qui imposent les locuteurs, quel que soit le format.
_DIARIZE_MODELS = frozenset({"dictee-diarize", "gpt-4o-transcribe-diarize"})
# La reformulation ne s'applique qu'à ces formats : un sous-titre ou un JSON détaillé garde les mots reconnus.
_CLEAN_FORMATS = frozenset({"json", "text"})
# Une langue seule (`fr`) ou une langue et sa région (`fr-FR`), dans n'importe quelle casse.
_LANGUAGE_CODE = re.compile(r"([A-Za-z]{2})(?:-([A-Za-z]{2}))?")


class Mode(Enum):
    RAW = "raw"
    CLEAN = "clean"
    DIARIZE = "diarize"


def unsupported_format(response_format: str) -> ApiError:
    """Erreur 400 d'un format de réponse inconnu, partagée par `resolve_mode` et `render`."""
    return ApiError(
        400,
        f"Unsupported response_format '{response_format}'. Use one of: {', '.join(RESPONSE_FORMATS)}.",
        param="response_format",
    )


def resolve_mode(model: str, response_format: str) -> Mode:
    """Désigne le traitement d'une transcription.

    Le format `diarized_json` et les modèles `dictee-diarize` et `gpt-4o-transcribe-diarize` donnent les locuteurs.
    `dictee-clean` reformule en `json` et `text` seulement. Tout autre nom de modèle donne la transcription brute.
    Un format inconnu lève une erreur 400.
    """
    if response_format not in RESPONSE_FORMATS:
        raise unsupported_format(response_format)
    if response_format == "diarized_json" or model in _DIARIZE_MODELS:
        return Mode.DIARIZE
    if model == "dictee-clean" and response_format in _CLEAN_FORMATS:
        return Mode.CLEAN
    return Mode.RAW


def is_auto_language(code: str | None) -> bool:
    """Vrai pour une langue absente, vide ou `auto` (dans n'importe quelle casse) : aucune n'est imposée au moteur."""
    return not code or code.lower() == AUTO_LANGUAGE


def _split_language(code: str) -> tuple[str, str | None]:
    """Sépare un code en langue (minuscules) et région (majuscules, ou `None`)."""
    match = _LANGUAGE_CODE.fullmatch(code)
    if match is None:
        raise ApiError(
            400,
            f"Unsupported language '{code}'. Send an ISO-639-1 code such as 'fr' or 'en', or 'auto'.",
            param="language",
        )
    language, region = match.groups()
    return language.lower(), region.upper() if region else None


def to_engine_language(code: str | None) -> str:
    """Code de langue qu'un moteur reçoit : le code ISO-639-1 d'un code régional ou non (`fr-FR` donne `fr`).

    Une langue absente ou `auto` donne `auto` : aucune langue n'est imposée au moteur. Tout autre texte, `und`
    compris, lève l'erreur 400 d'une langue refusée.
    """
    if is_auto_language(code):
        return AUTO_LANGUAGE
    return _split_language(code)[0]


def to_iso_language(code: str | None) -> str:
    """Convertit un code de langue, régional ou non, en code ISO-639-1 : `fr-FR` donne `fr`.

    Une langue absente, `auto` ou `und` donne `und`, la langue indéterminée.
    """
    if is_auto_language(code) or (code is not None and code.lower() == UNDETERMINED_LANGUAGE):
        return UNDETERMINED_LANGUAGE
    return _split_language(code)[0]
