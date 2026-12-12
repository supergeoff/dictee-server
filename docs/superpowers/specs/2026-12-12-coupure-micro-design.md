# Coupure du micro en mode conversation : la phrase en cours se termine

Date : 12 décembre 2026. Périmètre : le relais `s2s/gate` et le test de compatibilité `s2s/compat_test.py`.

## Constat

Pendant un appel vocal d'Open WebUI, une question suivie d'une coupure immédiate du micro n'est jamais transcrite et ne reçoit aucune réponse. Le cas a été relevé le 12 décembre 2026 sur le service déployé : le service a détecté le début de la parole, n'a plus reçu de son, et le tour est resté ouvert jusqu'à la fin de l'appel. Le relais a compté trois `input_audio_buffer.clear` retirés pendant cet appel.

## Cause

Trois comportements s'additionnent.

1. À la coupure du micro, le client d'Open WebUI (0.14.0, `src/lib/utils/realtime.ts`, méthode `mute`) cesse d'envoyer `input_audio_buffer.append` et envoie `input_audio_buffer.clear`.
2. Le relais retire `input_audio_buffer.clear`, parce que speech-to-speech ne connaît pas cet événement, y répond par `error`, et que le bridge d'Open WebUI met alors fin à l'appel.
3. Le détecteur de parole de speech-to-speech compte le silence en échantillons reçus, sans horloge (`VAD/vad_iterator.py` : `current_sample - temp_end < min_silence_samples`). Sans son reçu, il n'atteint jamais `silence_duration_ms` (800 ms dans la session d'Open WebUI) et ne ferme pas le tour.

## Décision

Le relais remplace `input_audio_buffer.clear` par du silence. Un micro coupé équivaut, pour le service, à un micro qui n'entend plus rien : le détecteur de parole reçoit le silence qui lui manquait et ferme le tour, puis la transcription et la réponse suivent. Couper le micro juste après une question vaut donc fin de la question.

Conséquence assumée : une phrase interrompue par une coupure du micro est envoyée comme une question, alors qu'Open WebUI prévoit de l'abandonner.

Pistes écartées :

- Baisser `silence_duration_ms` : la coupure arrive environ 0,3 s après le dernier mot, et un délai plus court couperait la parole à chaque pause.
- Traduire le clear en `input_audio_buffer.commit` : speech-to-speech n'y ferme pas le tour, il vide seulement son rééchantillonneur.
- Modifier speech-to-speech : c'est une dépendance amont, hors de ce dépôt.

## Comportement attendu du relais (`s2s/gate/gate.py`)

- Côté client vers service, une trame texte dont le JSON a pour `type` `input_audio_buffer.clear` n'est jamais transmise. À sa place, le relais envoie au service `MUTE_SILENCE_S` trames texte identiques, dans la même coroutine et avant toute trame suivante du client.
- Chaque trame de silence est `{"type": "input_audio_buffer.append", "audio": "<base64>"}`, où l'audio est une seconde de PCM 16 bits mono à 24 000 Hz, soit 48 000 octets nuls. C'est le format que le bridge d'Open WebUI négocie (`session.update`, `audio.input.format.rate` à 24000) et la taille maximale qu'il accepte pour une trame du micro.
- `MUTE_SILENCE_S` vaut 2. Le détecteur de parole a besoin de `silence_duration_ms` de silence, plus un bloc de 32 ms et sa traîne après rééchantillonnage : deux secondes couvrent donc un `silence_duration_ms` jusqu'à 1,8 s environ, soit les 800 ms réglés dans Open WebUI (`turn_detection.silence_duration_ms`, dans la configuration audio de l'instance), avec de la marge. Le test de compatibilité n'envoie pas `silence_duration_ms` dans son `session.update` : il joue donc avec le délai de silence par défaut du service. Un réglage plus long demande d'augmenter `MUTE_SILENCE_S`, et le README le dit.
- La trame de silence est construite une seule fois, au chargement du module (constante `SILENCE_FRAME`), à partir de la constante `PCM_RATE = 24000`.
- Tout le reste est inchangé : les autres trames passent telles quelles et dans l'ordre, rien n'est modifié du service vers le client, et la clé, les codes de fermeture et les délais ne changent pas.
- Le journal de fermeture compte les clear remplacés : `close id=%d code=%d replaced_clear=%d`, à la place de `dropped_clear`.
- Les noms suivent le nouveau rôle : `DROPPED_TYPE` devient `CLEAR_TYPE`, `is_dropped` devient `is_clear`, et `stats["dropped"]` devient `stats["replaced"]`.

## Tests du relais (`s2s/gate/tests/test_gate.py`)

Ils sont écrits avant le code. Ils échouent sur le relais actuel, puis passent.

1. Un clear du client est remplacé par du silence. Après une trame A, un clear, puis une trame B, le service reçoit A, puis exactement `MUTE_SILENCE_S` trames `input_audio_buffer.append` dont l'audio décodé fait 48 000 octets et ne contient que des octets nuls, puis B. Il ne reçoit aucune trame de type `input_audio_buffer.clear`. Ce test remplace `test_clear_event_is_dropped_and_the_next_append_is_forwarded`.
2. Le journal de fermeture porte `replaced_clear=2` après deux clear. C'est une adaptation du test existant des journaux.
3. `is_clear` garde le comportement de `is_dropped`. C'est une adaptation du test existant sur le JSON trop profond.
4. Le test du clear venu du service et transmis au client reste vert, sans changement.

## Test de compatibilité (`s2s/compat_test.py`, point 10)

Le point 10 rejoue le cas réel contre le service déployé. Il diffuse la question entière sans silence final, puis attend `OPEN_TURN_WAIT_S` = 3 s sans rien envoyer et vérifie qu'aucune transcription, aucun `input_audio_buffer.speech_stopped` ni aucun `input_audio_buffer.committed` n'est arrivé pendant ce délai : si l'un de ces événements arrive, le tour s'est fermé sans le clear, et le point échoue car il ne prouve rien. Il envoie ensuite `input_audio_buffer.clear`, puis n'envoie plus rien. Il attend `conversation.item.input_audio_transcription.completed` avec un texte non vide sous 30 s, demande la réponse (`respond_to_input`), attend `response.done` au statut `completed` avec au moins un `response.output_audio.delta` sous 60 s, et vérifie qu'aucun `error` n'est arrivé. L'ancien scénario du point 10 (une seconde d'audio, un clear, puis une seconde question) est remplacé par celui-ci.

L'audio de synthèse peut se terminer par un silence qui fermerait le tour sans le relais. Le point retire donc ce silence final avec une fonction `trim_trailing_silence(pcm: bytes) -> bytes`. Elle retire depuis la fin les blocs de 20 ms (480 échantillons, 960 octets) dont aucun échantillon ne dépasse 500 en valeur absolue, en PCM 16 bits little-endian. Ses tests unitaires sont dans `s2s/tests/test_compat.py` :

- un silence final est retiré et la parole qui précède est gardée ;
- un audio sans silence final est rendu inchangé ;
- un audio entièrement silencieux devient vide ;
- le résultat a toujours un nombre pair d'octets.

Contre un relais qui retire le clear sans le remplacer, le point 10 échoue. Contre le relais corrigé, il passe.

## Documentation

Sont mis à jour : la section Relais et le paragraphe du point 10 de `s2s/README.md`, le docstring de `gate.py`, le docstring d'en-tête de `compat_test.py`, et toute ligne de `AGENTS.md` ou du README racine qui décrit le retrait du clear.

## Hors périmètre

Aucun changement dans dictee, dans `s2s/conversation.yaml`, dans le compose de Dokploy ni dans la configuration d'Open WebUI.

## Vérification

- `docker build --target test -t conversation-gate-check s2s/gate && docker run --rm conversation-gate-check` : tous les tests du relais passent.
- Les tests de `s2s/tests` passent.
- Le point 10 de `compat_test.py` échoue contre le service déployé avant la mise en production du relais corrigé, et passe après.
