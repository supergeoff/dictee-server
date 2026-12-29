# Couverture du groupe outside : GAT et OUT

Le relais se rejoue avec `GATE_BLOOD` (`bin/gate`) ou `GATE_IMAGE`, les outils avec `TOOLS_BLOOD` (`bin/tools`,
sous-commandes `compat`, `probe`, `run`, `check-crispasr`, `live-words`). Les outils lisent leur `.env` et écrivent
`.integration/` dans le dossier courant.

| Comportement | Cas du banc, ou test Blood |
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
| GAT-10 | `GAT-10/client-ferme-sans-code`, `service-qui-ne-repond-pas` ; le délai de connexion de 10 s : `s2s/gate/src/gate_tests.blood` : « CPL-07 et GAT-10 : le port du relais, l'adresse du service et le délai de connexion ». L'absence de délai total ou de lecture n'a pas de test. |
| ECA-05 (`gate healthcheck`) | `s2s/gate/src/gate_tests.blood` : « ECA-05 : healthcheck ne réussit que si le relais local refuse par un 401 » |
| OUT-01 | `OUT-01/session-et-reponses`, `appel-d-outil` |
| OUT-02 | silence final dans `OUT-03/transcriptions-vides-et-silence-final` ; refus des ajouts et des découpages : `tools/src/compat_tests.blood` : « un ajout d'audio porte le PCM en base64, et un morceau impair, vide ou trop grand est refusé », « un morceau dure de 20 à 100 ms » |
| OUT-03 | `OUT-03/transcriptions-vides-et-silence-final`, `micro-coupe-sans-remplacement` |
| OUT-04 | `OUT-04/*` |
| OUT-05 | `OUT-05/*` pour ce qui s'observe ; la lecture des WAV illisibles : `tools/src/wav_tests.blood` : « un WAV illisible est refusé », « la taille déclarée est bornée par les octets présents » |
| OUT-06 | `OUT-06/*` ; la liste des 18 contrôles et leurs dépendances : `tools/src/run_tests.blood` : « the eighteen checks run in order, restart last », « a selection pulls the checks it depends on » |
| OUT-07 | `OUT-07/reussite`, `mots-insuffisants`, `mauvaise-langue` |
| OUT-08 | Sans preuve : le contrôle `diarize` lit le journal d'un conteneur avec `docker`, qu'aucun test ni cas ne simule. |
| OUT-09 | `OUT-09/flux`. La comparaison au caractère près du flux de 11 minutes : `tools/src/run_tests.blood` : « the first differing character of two texts » ; le contrôle complet n'a pas de preuve sans la stack. |
| OUT-10 | `OUT-10/dictee-clean` |
| OUT-11 | `OUT-11/formats`, `vitesse`. La tâche en arrière-plan est sans preuve : le contrôle demande la stack entière. |
| OUT-12 | Sans preuve : `rejoin`, `hangup`, `stream-hangup` et `concurrency` demandent `docker` et la stack. Seules leurs lectures le sont : `tools/src/run_tests.blood` : « the journal tells which task each request served », « the status of a cut request comes from the first line ». |
| OUT-13 | Sans preuve : le contrôle `queued` demande la stack. Sa lecture de l'objet tâche : `tools/src/run_tests.blood` : « a task object and its final states ». |
| OUT-14 | Sans preuve : le contrôle `restart` redémarre un conteneur. |
| OUT-15 | Sans preuve : `live`, `concurrency` et le relevé de mémoire demandent `docker`. Seules leurs lectures le sont : `tools/src/run_tests.blood` : « memory sizes and peaks ». |
| OUT-16 | `OUT-16/check-*`, `live-*` ; la commande qui s'arrête avant son premier événement et le délai de chargement de 120 s : `tools/src/run_tests.blood` : « an engine that stops before its first event is reported », « the loading delay is two minutes » |
