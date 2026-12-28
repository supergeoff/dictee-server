# Couverture du groupe outside : GAT et OUT

Le relais se rejoue avec `GATE_BLOOD` (`bin/gate`) ou `GATE_IMAGE`, les outils avec `TOOLS_BLOOD` (`bin/tools`,
sous-commandes `compat`, `probe`, `run`, `check-crispasr`, `live-words`). Les outils lisent leur `.env` et écrivent
`.integration/` dans le dossier courant.

| Comportement | Cas du banc, ou « test Blood » avec le test d'origine |
|---|---|
| GAT-01 | `GAT-01/sans-cle`, `mauvaises-cles`, `deux-en-tetes` |
| GAT-02 | `GAT-02/cle-absente`, `cle-vide` |
| GAT-03 | `GAT-03/pas-une-websocket`, `ouverture-incomplete`, `cible-sans-barre` |
| GAT-04 | `GAT-04/chemins`, `trames`, `fragments-et-pings`, `sous-protocole`, `trame-trop-grande`, `texte-non-utf8` |
| GAT-05 | `GAT-05/remplacement`, `formes-remplacees`, `passent-tels-quels` |
| GAT-06 | `GAT-06/clear-du-service` |
| GAT-07 | `GAT-07/service-injoignable`, `service-refuse`, `service-coupe-avant-de-repondre`, `service-ferme-*`, `service-coupe-net`, `client-ferme-*`, `client-coupe-net` |
| GAT-08 | `GAT-08/connexion-muette` |
| GAT-09 | `GAT-09/journal` |
| GAT-10 | `GAT-10/client-ferme-sans-code`, `service-qui-ne-repond-pas` ; le délai de connexion de 10 s en test Blood (`test_session_has_a_bounded_connect_timeout_and_no_total_or_read_timeout`) |
| ECA-05 (`gate healthcheck`) | test Blood (comportement nouveau, sans test d'origine) |
| OUT-01 | `OUT-01/session-et-reponses`, `appel-d-outil` |
| OUT-02 | silence final dans `OUT-03/transcriptions-vides-et-silence-final` ; refus des ajouts et des découpages en test Blood (`s2s/tests/test_compat.py`) |
| OUT-03 | `OUT-03/transcriptions-vides-et-silence-final`, `micro-coupe-sans-remplacement` |
| OUT-04 | `OUT-04/*` |
| OUT-05 | `OUT-05/*` pour ce qui s'observe ; la lecture des WAV tronqués, sans `fmt`, sans `data` ou de fréquence nulle en test Blood (`s2s/tests/test_probe.py`) |
| OUT-06 | `OUT-06/*` ; la liste des 18 contrôles et l'ensemble de leurs dépendances en test Blood (`integration/run.py`, `CHECKS` et `select`) |
| OUT-07 | `OUT-07/reussite`, `mots-insuffisants`, `mauvaise-langue` |
| OUT-08 | test Blood (`integration/run.py`, `check_diarize`, qui lit le journal du conteneur) |
| OUT-09 | `OUT-09/flux` ; le flux de 11 minutes au caractère près en test Blood (`check_long_stream`) |
| OUT-10 | `OUT-10/dictee-clean` |
| OUT-11 | `OUT-11/formats`, `vitesse` ; la tâche en arrière-plan en test Blood (`check_background`) |
| OUT-12 | test Blood (`check_rejoin`, `check_hangup`, `check_stream_hangup`, `check_concurrency`) |
| OUT-13 | test Blood (`check_queued`) |
| OUT-14 | test Blood (`check_restart`) |
| OUT-15 | test Blood (`check_live`, `check_concurrency`, `Sampler`) |
| OUT-16 | `OUT-16/check-*`, `live-*` ; la commande qui s'arrête avant son premier événement (course entre deux messages) et le délai de chargement de 120 s en test Blood (`integration/live_words.py`, `stream_pass`) |
