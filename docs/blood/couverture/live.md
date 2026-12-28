# Couverture du groupe live (LIV et RT)

Les cas sont dans `bench/src/cases_live.blood`. Les tests Blood sont cités par leur fichier et leur nom.

| Comportement | Cas du banc, ou test Blood |
|---|---|
| LIV-01 | `LIV-01/ligne-de-commande-par-defaut`, `langue-regionale`, `langue-de-languages`, `langue-indeterminee`, `reglages-de-ligne-de-commande` |
| LIV-02 | `LIV-02/audio-a-8000-hz`, `16000`, `48000`, `96000`, `audio-en-petits-morceaux`. Les octets reçus à 16 kHz : `dictee/src/engine_live_tests.blood` : « une dictée passe par ffmpeg à 16 kHz et la validation écrit son silence » |
| LIV-03 | `LIV-03/mots-stables-seulement`, `casse-et-ponctuation`, `jamais-retire`, `casse-unicode-et-espaces-insecables` |
| LIV-04 | `LIV-04/fenetre-glissante`, `premier-mot-coupe`, `glissement-trop-court`, `espace-entre-deux-prises-de-parole` |
| LIV-05 | `LIV-05/les-textes-finals-attendent-le-commit`, `RT-11/textes-finals-joints` |
| LIV-06 | `LIV-06/validation-sans-parole`, `deux-validations-avant-que-le-moteur-lise`. Un même `silence` qui clôt deux validations, et le seuil de 1,8 s : `dictee/src/engine_live_tests.blood` : « un même silence qui clôt deux validations répartit les textes selon leur début », « une validation se clôt au silence daté d'au moins 1,8 s après elle », « une dictée passe par ffmpeg à 16 kHz et la validation écrit son silence » |
| LIV-07 | `LIV-07/vidage-de-la-prise-en-cours`, `vidage-apres-un-texte-final-non-valide`, `vidage-pendant-une-validation-ouverte`. L'absence de répétition : `dictee/src/engine_live_tests.blood` : « un vidage ne fait pas répéter les mots d'une validation ouverte » |
| LIV-08 | `LIV-08/troisieme-session-saturee`, `une-place-rendue-apres-chaque-panne`, `la-place-suit-l-audio-et-non-la-connexion`, et les cas `LIV-09` de lancement, joués deux fois avec une place |
| LIV-09 | `LIV-09/modele-absent`, `modele-de-voix-absent`, `binaire-absent`, `ffmpeg-absent`, `le-moteur-s-arrete-avec-succes`, `le-moteur-meurt-pendant-une-validation`, `ligne-de-plus-de-64-kio`. Échec de l'écriture vers ffmpeg : `dictee/src/engine_live_tests.blood` : « l'arrêt de ffmpeg rend la session indisponible » |
| LIV-10 | `LIV-10/au-dela-de-120-s-en-attente`, `un-seul-envoi-de-plus-de-120-s`, `120-s-acceptees-et-validation-jamais-refusee`, `LIV-11/raccroche-moteur-bloque-et-audio-en-attente`. Acceptation après une saturation : `dictee/src/engine_live_tests.blood` : « l'envoi d'audio n'attend pas un moteur bloqué, au-delà de 120 s il est refusé puis de nouveau accepté » |
| LIV-11 | `LIV-11/raccroche-en-pleine-prise-de-parole`, `raccroche-moteur-bloque-et-audio-en-attente`, `raccroche-juste-apres-le-premier-audio`, `fermeture-propre`, `RT-15`. L'annulation dans le module : `dictee/src/engine_live_tests.blood` : « fermer l'entrée ou annuler la tâche tue et attend les deux processus, même bloqués » |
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
| RT-14 | `RT-14/panne-du-moteur`, `arret-du-programme-en-pleine-session`, `LIV-08`, `LIV-09`, `LIV-10`. `idle_timeout` (30 min) et `audio_too_long` (7200 s) : `dictee/src/realtime_tests.blood` : « une session inactive ou trop longue se ferme en 1000 » |
| RT-15 | `RT-15/le-moteur-ne-s-ouvre-qu-au-premier-audio`, `RT-13/vidage-sans-audio`. Une session par prise de parole : `dictee/src/realtime_tests.blood` : « une session du moteur par prise de parole quand il n'accepte qu'un commit » |
