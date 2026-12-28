# Couverture du groupe speech

Les cas sont dans `bench/src/cases_speech*.blood` et leurs enregistrements dans `bench/records/`. Un nom suivi de `*` désigne tous les cas qui commencent ainsi. « Test Blood » désigne un test du module porté, avec le test d'origine à reprendre.

| Comportement | Cas du banc, ou « test Blood » avec le test d'origine |
|---|---|
| CPL-01 | `CPL-01/toutes-les-adresses-sans-journal-d-acces` |
| CPL-02 | `CPL-02/head-*` |
| CPL-03 | `CPL-03/icone`, `CPL-03/icone-tactile`, `CPL-03/police` |
| CPL-04 | `CPL-04/journal-sur-la-sortie-d-erreur-et-CPL-05/sigterm` (seules les lignes de `dictee` sont comparées, pas celles d'uvicorn) |
| CPL-05 | `CPL-05/erreur-de-configuration`, `CPL-04/journal-sur-la-sortie-d-erreur-et-CPL-05/sigterm`, `CFG-01/*` |
| CPL-06 | `CPL-06/duree-du-cookie`, `CPL-06/session-de-13-jours`, `CPL-06/session-de-15-jours` |
| CPL-07 | Test Blood du relais, d'après les tests de `s2s/gate` |
| CPL-08 | Test Blood des scripts `crispasr` (aucun test d'origine) |
| CPL-09 | Test Blood, d'après `scripts/sync-stack-ui.sh` (aucun test d'origine) |
| CPL-10 | Test Blood, d'après `integration/make-env.sh` (aucun test d'origine) |
| CFG-01 | `CFG-01/*` |
| CFG-02 | `CFG-02/*` |
| CFG-03 | `CFG-03/*` |
| CFG-04 | `CFG-04/*` pour la conservation, la limite d'envoi, la méthode de séparation, le modèle de reformulation et la voix. Test Blood (`test_settings.py`) pour LONG_AUDIO_SECONDS, MAX_QUEUED_LONG, DB_PATH et CRISPASR_URL |
| CFG-05 | `CFG-05/*` pour la fréquence de la voix et les arguments de la dictée en direct. Test Blood (`test_settings.py`) pour LIVE_COMMAND, les chemins des modèles, LIVE_MAX_SESSIONS et TTS_URL |
| CFG-06 | `CFG-06/*` |
| CFG-07 | `CFG-07/*` |
| CFG-08 | `CFG-08/dossier-des-taches-a-cote-de-la-base` |
| CFG-09 | `CFG-09/arguments-decoupes-comme-un-shell`, `CFG-09/guillemet-non-ferme`. Test Blood (`test_engines.py`) pour le découpage exact, car le faux moteur joint les arguments par des espaces |
| CFG-10 | Test Blood (`test_settings.py`) |
| CFG-11 | Test Blood (`test_engines.py`) |
| AUTH-01 | `AUTH-01/*` |
| AUTH-02 | `AUTH-02/*` |
| AUTH-03 | `AUTH-03/*` |
| AUTH-04 | `AUTH-04/*` |
| AUTH-05 | `AUTH-05/*` |
| AUTH-06 | `AUTH-06/*` |
| AUTH-07 | `AUTH-07/cookie-de-session-sur-v1` |
| AUTH-08 | `AUTH-08/quatre-champs`, et le corps de chaque cas d'erreur |
| AUTH-09 | `AUTH-09/*` |
| AUTH-10 | `AUTH-10/erreur-imprevue`. Test Blood (`test_errors.py`, `test_app.py`) pour les autres sources d'exception |
| AUTH-11 | `AUTH-11/*`, `TTS-15/*` |
| AUTH-12 | `AUTH-12/*` |
| AUTH-13 | `AUTH-13/modeles` |
| GLO-01 | `GLO-01/lecture-du-glossaire` |
| GLO-02 | `GLO-02/longues-suites-d-espaces`, et test Blood (`test_profile.py`) pour le temps de lecture |
| GLO-03 | `GLO-03/*` |
| GLO-04 | `GLO-04/*` |
| GLO-05 | `GLO-05/*` |
| GLO-06 | `GLO-06/*` |
| GLO-07 | `GLO-07/*` |
| GLO-08 | `GLO-08/*` |
| GLO-09 | `GLO-09/*` |
| GLO-10 | `GLO-10/*` |
| GLO-11 | Test Blood (`test_glossary.py`) |
| CLN-01 | `CLN-01/requete-au-llm`. Le délai de 12 s est observé par `CLN-06/delai-depasse` |
| CLN-02 | `CLN-02/*` |
| CLN-03 | `CLN-03/*` |
| CLN-04 | `CLN-04/*` |
| CLN-05 | `CLN-05/*` |
| CLN-06 | `CLN-06/*` |
| ENV-01 | `ENV-01/*`, `CFG-04/limite-d-envoi-de-300-mo` |
| ENV-02 | `ENV-02/*` |
| ENV-03 | `ENV-03/*` |
| ENV-04 | `ENV-04/*` |
| ENV-05 | `ENV-05/*` |
| ENV-06 | `ENV-06/*` |
| ENV-07 | `ENV-07/stereo-44100-ramene-a-16-khz-mono` |
| ENV-08 | `ENV-08/*` |
| ENV-09 | `ENV-09/*` |
| ENV-10 | `ENV-10/client-qui-raccroche-pendant-l-envoi` |
| ENV-11 | `ENV-11/envoi-refuse-pendant-qu-un-long-tourne`, et les dossiers vérifiés par `ENV-02`, `ENV-04`, `ENV-05` et `ENV-08`. Test Blood (`test_transcriptions.py`) pour le dossier temporaire impossible à effacer |
| ENV-12 | `ENV-12/wav-de-la-tache` |
| ENV-13 | Test Blood (`test_audio.py`) |
| TTS-01 | `TTS-01/mp3-par-defaut` |
| TTS-02 | `TTS-02/*` |
| TTS-03 | `TTS-03/*` |
| TTS-04 | `TTS-04/*` |
| TTS-05 | `TTS-05/*` |
| TTS-06 | `TTS-06/*` |
| TTS-07 | `TTS-07/champs-ignores` |
| TTS-08 | `TTS-08/*` |
| TTS-09 | `TTS-09/liste-des-voix-gardee-apres-reussite` |
| TTS-10 | `TTS-10/*` |
| TTS-11 | `TTS-11/premier-son-avant-la-deuxieme-phrase` |
| TTS-12 | `TTS-12/*` |
| TTS-13 | `TTS-13/*` pour la synthèse et le journal. Test Blood (`test_speech.py`, `test_audio.py`) pour l'arrêt de ffmpeg |
| TTS-14 | `TTS-14/requete-au-serveur-de-voix` |
| TTS-15 | `TTS-15/*` |
| TTS-16 | Test Blood (`test_speech.py`, `test_audio.py`) |
| LOG-01 | `LOG-01/*` |
| LOG-02 | `LOG-02/*` |
| LOG-03 | `LOG-03/*` |
| LOG-04 | `LOG-04/*` |
| LOG-05 | `LOG-05/cle-fausse`, `LOG-05/session-fermee-par-le-client`, `LOG-08/*` pour `upstream_error`. Test Blood (`test_live.py`) pour `idle`, `limit`, `overloaded` et `server_error` |
| LOG-06 | `LOG-06/*` |
| LOG-07 | `LOG-07/phrases-qui-contredisent` pour `0` et `-`. Test Blood (`test_transcriptions.py`) pour un compte non nul, que l'adaptateur CrispASR ne peut pas produire |
| LOG-08 | `AUTH-10/erreur-imprevue`, `LOG-08/moteur-en-direct-qui-ecrit-une-ligne-trop-longue`. Test Blood (`test_engine_crispasr_stream.py`) pour « write stopped » |
| LOG-09 | `LOG-09/aucun-contenu-au-journal`. Test Blood (`test_web.py`) pour « login user=N » |
| LOG-10 | Test Blood (`test_lifecycle.py`, `test_main.py`) |
| RUN-01 | `RUN-01/requete-en-cours-finie-avant-l-arret`. Test Blood (`test_main.py`) pour la limite de 20 s |
| RUN-02 | `RUN-02/reprise-d-une-tache-non-finie` |
| RUN-03 | Test Blood (`test_app.py`, `test_imports.py`) |
