# Couverture du groupe speech

Les cas sont dans `bench/src/cases_speech*.blood` et leurs enregistrements dans `bench/records/`. Un nom suivi de `*` désigne tous les cas qui commencent ainsi. Un « test Blood » est cité par son fichier et son nom.

| Comportement | Cas du banc, ou test Blood |
|---|---|
| CPL-01 | `CPL-01/toutes-les-adresses-sans-journal-d-acces` |
| CPL-02 | `CPL-02/head-*` |
| CPL-03 | `CPL-03/icone`, `CPL-03/icone-tactile`, `CPL-03/police` |
| CPL-04 | `CPL-04/journal-sur-la-sortie-d-erreur-et-CPL-05/sigterm` (seules les lignes de `dictee` sont comparées, pas celles d'uvicorn) |
| CPL-05 | `CPL-05/erreur-de-configuration`, `CPL-04/journal-sur-la-sortie-d-erreur-et-CPL-05/sigterm`, `CFG-01/*` |
| CPL-06 | `CPL-06/duree-du-cookie`, `CPL-06/session-de-13-jours`, `CPL-06/session-de-15-jours` |
| CPL-07 | `s2s/gate/src/gate_tests.blood` : « CPL-07 et GAT-10 : le port du relais, l'adresse du service et le délai de connexion » |
| CPL-08 | `crispasr/src/pull_tests.blood` : « le nom des scripts choisit la commande », « un modèle n'est installé qu'une fois vérifié », « CPL-08 : un fichier conforme n'est pas retéléchargé » |
| CPL-09 | `tools/src/stackui_tests.blood` : « la copie de Stack UI vient d'un commit, et le binaire l'embarque », « une feuille sans l'URL de la police est refusée » |
| CPL-10 | `tools/src/run_tests.blood` : « the test env file carries the given values and one engine key twice », « CPL-10 : sans HF_TOKEN ou PTTS_MODEL, rien n'est produit et la variable est nommée » |
| CFG-01 | `CFG-01/*` |
| CFG-02 | `CFG-02/*` |
| CFG-03 | `CFG-03/*` |
| CFG-04 | `CFG-04/*` pour la conservation, la limite d'envoi, la méthode de séparation, le modèle de reformulation et la voix. `dictee/src/settings_tests.blood` : « CFG-04 et CFG-05 chaque variable remplace sa valeur par défaut », « CFG-04 les variables obligatoires sont lues, et toutes les absentes sont nommées à la fois » |
| CFG-05 | `CFG-05/*` pour la fréquence de la voix et les arguments de la dictée en direct. `dictee/src/settings_tests.blood` : « CFG-04 et CFG-05 chaque variable remplace sa valeur par défaut » |
| CFG-06 | `CFG-06/*` |
| CFG-07 | `CFG-07/*` |
| CFG-08 | `CFG-08/dossier-des-taches-a-cote-de-la-base` |
| CFG-09 | `CFG-09/arguments-decoupes-comme-un-shell`, `CFG-09/guillemet-non-ferme`. Le découpage exact : `dictee/src/settings_tests.blood` : « LIVE_STREAM_ARGS se découpe comme une ligne de shell », « CFG-04 et CFG-05 chaque variable remplace sa valeur par défaut » |
| CFG-10 | Sans test : les réglages sont passés par emprunt, et le compilateur refuse de les modifier. |
| CFG-11 | Les noms de moteur inconnus : `dictee/src/settings_tests.blood` : « CFG-04 les variables obligatoires sont lues, et toutes les absentes sont nommées à la fois ». Le reste est sans test : chaque rôle n'a qu'un moteur, donc le refus d'un moteur qui ne sépare pas les personnes ne peut pas se produire. |
| AUTH-01 | `AUTH-01/*` |
| AUTH-02 | `AUTH-02/*` |
| AUTH-03 | `AUTH-03/*` |
| AUTH-04 | `AUTH-04/*` |
| AUTH-05 | `AUTH-05/*` |
| AUTH-06 | `AUTH-06/*` |
| AUTH-07 | `AUTH-07/cookie-de-session-sur-v1` |
| AUTH-08 | `AUTH-08/quatre-champs`, et le corps de chaque cas d'erreur |
| AUTH-09 | `AUTH-09/*` |
| AUTH-10 | `AUTH-10/erreur-imprevue`. Les autres sources : `dictee/src/app_tests.blood` : « AUTH-10 et LOG-08 une base illisible donne un 500 qui ne dit rien de sa cause », « SSE-08 une panne imprévue d'un flux est un 500 avant le premier delta, un événement après, sans rien dire » |
| AUTH-11 | `AUTH-11/*`, `TTS-15/*` |
| AUTH-12 | `AUTH-12/*` |
| AUTH-13 | `AUTH-13/modeles` |
| GLO-01 | `GLO-01/lecture-du-glossaire` |
| GLO-02 | `GLO-02/longues-suites-d-espaces`, et pour le temps de lecture `dictee/src/profile_tests.blood` : « de longues suites d'espaces ou de parenthèses se lisent vite » |
| GLO-03 | `GLO-03/*` |
| GLO-04 | `GLO-04/*` |
| GLO-05 | `GLO-05/*` |
| GLO-06 | `GLO-06/*` |
| GLO-07 | `GLO-07/*` |
| GLO-08 | `GLO-08/*` |
| GLO-09 | `GLO-09/*` |
| GLO-10 | `GLO-10/*` |
| GLO-11 | `dictee/src/glossary_tests.blood` : « GLO-11 un mot qui ne porte aucune variante n'essaie aucun des motifs », « mille mots sans variante s'écartent vite devant deux cents variantes » |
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
| ENV-11 | `ENV-11/envoi-refuse-pendant-qu-un-long-tourne`, et les dossiers vérifiés par `ENV-02`, `ENV-04`, `ENV-05` et `ENV-08`. Le dossier temporaire impossible à effacer : `dictee/src/app_tests.blood` : « ENV-11 un dossier temporaire impossible à effacer ne change ni la réponse ni le journal » |
| ENV-12 | `ENV-12/wav-de-la-tache` |
| ENV-13 | `dictee/src/media_tests.blood` : « la durée maximale, le rappel de l'audio long et le délai » |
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
| TTS-13 | `TTS-13/*` pour la synthèse et le journal. L'arrêt de ffmpeg : `dictee/src/speech_tests.blood` : « TTS-13 un client qui part arrête la synthèse en cours et ffmpeg » ; `dictee/src/media_tests.blood` : « l'annulation d'un encodage tue ffmpeg » |
| TTS-14 | `TTS-14/requete-au-serveur-de-voix` |
| TTS-15 | `TTS-15/*` |
| TTS-16 | `dictee/src/speech_tests.blood` : « TTS-16 une longue suite de signes se découpe en temps linéaire » ; `dictee/src/media_tests.blood` : « le premier son sort avant la fin de l'entrée » |
| LOG-01 | `LOG-01/*` |
| LOG-02 | `LOG-02/*` |
| LOG-03 | `LOG-03/*` |
| LOG-04 | `LOG-04/*` |
| LOG-05 | `LOG-05/cle-fausse`, `LOG-05/session-fermee-par-le-client`, `LOG-08/*` pour `upstream_error`. Les autres issues : `dictee/src/realtime_tests.blood` : « une session inactive ou trop longue se ferme en 1000 », « une panne ou une saturation du moteur ferme en 1011 et rend la session », « un identifiant avec un substitut isolé ne peut pas revenir dans une erreur » |
| LOG-06 | `LOG-06/*` |
| LOG-07 | `LOG-07/phrases-qui-contredisent` pour `0` et `-`. Un compte non nul : `dictee/src/transcribe_tests.blood` : « SSE-04 et LOG-07 : une phrase qui contredit les deltas n'ajoute rien, et aucune espace ne double », « LOG-10 et LOG-07 : une requête sans statut fixé est journalisée 500, et les contradictions se comptent » |
| LOG-08 | `AUTH-10/erreur-imprevue`, `LOG-08/moteur-en-direct-qui-ecrit-une-ligne-trop-longue`. La ligne « write stopped » est sans objet : l'original ne l'écrit que pour une exception imprévue de sa tâche d'écriture, que le module porté ne peut pas lever. |
| LOG-09 | `LOG-09/aucun-contenu-au-journal`. « login user=N » : `dictee/src/app_tests.blood` : « LOG-09 une connexion réussie n'écrit que « login user=N », et WEB-03 met le compte à jour » |
| LOG-10 | `dictee/src/transcribe_tests.blood` : « LOG-10 et LOG-07 : une requête sans statut fixé est journalisée 500, et les contradictions se comptent » ; `dictee/src/app_tests.blood` : « ENV-11 un dossier temporaire impossible à effacer ne change ni la réponse ni le journal » |
| RUN-01 | `RUN-01/requete-en-cours-finie-avant-l-arret`. La limite de 20 s : `dictee/src/app_tests.blood` : « RUN-01 l'arrêt laisse 20 s aux requêtes en cours » |
| RUN-02 | `RUN-02/reprise-d-une-tache-non-finie` |
| RUN-03 | Sans test : les modules d'un programme Blood ne s'exécutent pas à l'import et n'ont pas de client HTTP global. |
