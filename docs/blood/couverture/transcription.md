# Couverture du groupe transcription (TRX, FMT, SSE)

| Comportement | Cas du banc, ou test Blood |
|---|---|
| TRX-01 | `TRX-01/*` (modèles, casse, `diarized_json` forcé, sans modèle, envois mp3 et ogg) |
| TRX-02 | `TRX-02/{json,text,srt,vtt,verbose-json}`, `TRX-01/diarized-json-sur-clean` |
| TRX-03 | `TRX-03/*` (inconnu, casse, vide, champ répété, priorités entre erreurs, champs autour du fichier, fichier absent) |
| TRX-04 | `TRX-04/*` |
| TRX-05 | `TRX-05/refusees` |
| TRX-06 | `TRX-06/*`. Sans test pour la demande de textes partiels : le moteur de fichiers porté n'en rend aucun et son interface ne permet pas d'en demander. |
| TRX-07 | `TRX-07/*` pour le glossaire de la correction et de la reformulation. CrispASR ne reçoit aucun terme : `dictee/src/engine_file_tests.blood` : « CSP-01 un morceau part en multipart avec la clé, sans aucun terme » ; le complément du glossaire par le prompt : `dictee/src/profile_tests.blood` : « le prompt complète le glossaire sans doublon ». |
| TRX-08 | `TRX-08/*` |
| TRX-09 | `TRX-09/*`, `SSE-04/morceaux-vides` |
| TRX-10 | `TRX-10/sans-personne` |
| TRX-11 | `TRX-11/*` |
| TRX-12 | `TRX-12/*`, `SSE-09/silence-*` |
| TRX-13 | `TRX-13/champs-ignores` |
| TRX-14 | `TRX-14/file-des-longues`, `TRX-14/seuil-exclu` |
| TRX-15 | `TRX-15/client-qui-raccroche`, `TRX-15/background` |
| FMT-01 | `FMT-01/*` |
| FMT-02 | `FMT-02/*` |
| FMT-03 | `FMT-03/*` |
| FMT-04 | `FMT-04/*` |
| FMT-05 | `FMT-05/srt-avec-personnes`, `FMT-01/srt` |
| FMT-06 | `FMT-06/*`. Les mots sans personne avec des segments : `dictee/src/formats_tests.blood` : « srt, avec et sans personnes » |
| FMT-07 | `FMT-07/*` |
| FMT-08 | `FMT-08/*`, `TRX-11/*` |
| FMT-09 | `FMT-09/*` (ECA-07 : le message est comparé, sans le SDK) |
| FMT-10 | `FMT-10/*` |
| FMT-11 | `FMT-11/diarized-json` |
| FMT-12 | `FMT-12/*` |
| FMT-13 | `FMT-13/*` |
| FMT-14 | `FMT-14/regroupement` |
| FMT-15 | `dictee/src/speakers_tests.blood` : « grouper des mots sans personne échoue » |
| SSE-01 | `SSE-01/echappements` |
| SSE-02 | `SSE-02/*`, et tout le groupe SSE (aucun `[DONE]`) |
| SSE-03 | `SSE-03/un-delta-par-phrase` sans texte partiel. Avec des textes partiels : `dictee/src/transcribe_tests.blood` : « SSE-03 : chaque texte partiel part, puis le reste de sa phrase finale » |
| SSE-04 | `SSE-04/morceaux-vides` pour les espaces. La contradiction : `dictee/src/transcribe_tests.blood` : « SSE-04 et LOG-07 : une phrase qui contredit les deltas n'ajoute rien, et aucune espace ne double » |
| SSE-05 | `SSE-05/glossaire` sans texte partiel. Après des partiels : `dictee/src/transcribe_tests.blood` : « SSE-05 : le glossaire corrige la phrase sans partiel, et le reste après des partiels vient du texte du moteur » |
| SSE-06 | `SSE-06/*`. Les textes partiels en chemin sont sans objet : le moteur de fichiers porté n'en rend aucun. |
| SSE-07 | `SSE-07/ouvre-avant-la-fin` (première phrase finale). L'ouverture au premier texte partiel est sans objet : le moteur de fichiers porté n'en rend aucun. |
| SSE-08 | `SSE-08/*`. L'erreur imprévue, avant ou après le premier delta : `dictee/src/app_tests.blood` : « SSE-08 une panne imprévue d'un flux est un 500 avant le premier delta, un événement après, sans rien dire » |
| SSE-09 | `SSE-09/*` |
| SSE-10 | `SSE-10/*` |
