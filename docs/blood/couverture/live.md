# Couverture du groupe live (LIV et RT)

Les cas sont dans `bench/src/cases_live.blood`. Les tests Blood sont cités par leur fichier et leur nom.

| Comportement | Cas du banc, ou test Blood |
|---|---|
| LIV-12 | `dictee/src/engine_blood_live_tests.blood` : « un mot parti et révisé n'est pas renvoyé, et Final corrige », « une graphie qui change sur un mot parti ne retient pas les mots suivants » |
| LIV-13 | `dictee/src/engine_blood_live_tests.blood` : « une langue qu'aucun modèle ne connaît échoue, et rend sa place ». Le français par défaut est choisi par `wanted_language`, vérifié par le test marqué `models` « deux dictées en direct simultanées rendent leur texte final en moins d'une seconde ». |
| LIV-05 | `RT-11/textes-finals-joints`. `dictee/src/engine_blood_live_tests.blood` : « chaque mot stable part une seule fois, puis Commit rend le texte entier », « deux Commit rendent deux textes dans l'ordre, sans mot de l'un dans l'autre », « Commit sans aucun mot rend un texte vide », « la fin du rééchantillonnage va à l'oreille avant la fin de la prise » |
| LIV-07 | `dictee/src/engine_blood_live_tests.blood` : « Clear jette la prise en cours, entendue ou encore en attente » |
| LIV-08 | `dictee/src/engine_blood_live_tests.blood` : « une session de trop est refusée, et la place se libère à la fin d'une autre » |
| LIV-10 | `dictee/src/engine_blood_live_tests.blood` : « au-delà de 120 s en attente le son est refusé, et la session continue » |
| RT-01 | `RT-01/session-creee`, `sous-protocoles-du-navigateur`, `cle-personnelle-et-intention-encodee`, `http-sans-upgrade`, `autres-chemins`, `poignee-de-main-incomplete`, `ping`. Le SDK d'OpenAI n'est pas rejoué (ECA-07) |
| RT-02 | `RT-02/sans-cle`, `mauvaises-cles`, `cle-dans-l-adresse-ou-le-sous-protocole`, `cle-avant-l-intention`, `sans-intention`, `modeles-refuses`, `modeles-acceptes` |
| RT-03 | `RT-03/event-id-du-client`, `messages-qui-ne-sont-pas-des-objets`, `types-inconnus`, `message-fragmente`, `json-tres-imbrique`, `texte-qui-n-est-pas-de-l-utf-8`, `trame-non-masquee`, `opcode-reserve`, `message-trop-grand`, `fermeture-par-le-client-avec-raison` |
| RT-04 | `RT-04/reglages-renvoyes-et-gardes` |
| RT-05 | `RT-05/debits-acceptes`, `langues-annoncees` |
| RT-06 | `RT-06/session-qui-n-est-pas-un-objet`, `format-et-debit`, `langue-refusee`, `mots-cles-et-prompt`, `bornes-du-prompt`, `la-session-reste-inchangee` |
| RT-07 | `RT-07/glossaire-du-compte-et-du-prompt`, `glossaire-par-l-email-d-openwebui`, `sans-compte-pas-de-glossaire`, `prompt-garde-par-une-mise-a-jour-sans-prompt`. Les termes reçus par le moteur, sans doublon : `dictee/src/realtime_tests.blood` : « le moteur reçoit les réglages, les termes sans doublon et l'audio ; le journal n'a aucun texte » |
| RT-08 | `RT-08/detection-de-tour-refusee`. `server_vad` accepté et ses 500 ms : `dictee/src/realtime_tests.blood` : « server_vad suit le moteur, avec 500 ms par défaut, et semantic_vad est toujours refusé » |
| RT-09 | `RT-09/audio-refuse`, `audio-avec-un-caractere-non-ascii`, `base64-au-remplissage-excedentaire`, `nombre-impair-non-compte` |
| RT-10 | `RT-10/commits-chaines` |
| RT-11 | `RT-11/duree-arrondie`, `textes-finals-joints`, `deltas-portent-l-item-a-venir`, `glossaire-du-compte` |
| RT-12 | `RT-12/commit-sans-audio`, `reglages-apres-le-debut-de-l-audio` |
| RT-13 | `RT-13/vidage-sans-audio`, `vidage-puis-commit` |
| RT-14 | `RT-14/panne-du-moteur`, `arret-du-programme-en-pleine-session`, `LIV-08`, `LIV-10`. `idle_timeout` (30 min) et `audio_too_long` (7200 s) : `dictee/src/realtime_tests.blood` : « une session inactive ou trop longue se ferme en 1000 » |
| RT-15 | `RT-15/le-moteur-ne-s-ouvre-qu-au-premier-audio`, `RT-13/vidage-sans-audio`. Une session par prise de parole : `dictee/src/realtime_tests.blood` : « une session du moteur par prise de parole quand il n'accepte qu'un commit » |
