# s2s : service conversation

Ce dossier porte le serveur speech-to-speech de Hugging Face qui sert le mode appel vocal d'Open WebUI. Il enchaîne VAD, transcription, LLM et synthèse vocale. La transcription appelle directement le serveur CrispASR du compose (`http://crispasr:8080/v1`), la synthèse appelle directement le serveur de voix (`http://phonon:8880/v1`), et seul le LLM passe par LiteLLM. Ni l'une ni l'autre ne passe par dictee : le glossaire et les réglages d'un compte dictee ne s'appliquent donc pas à un appel.

- `Dockerfile` construit l'image. La référence de speech-to-speech (commit, branche ou tag de `huggingface/speech-to-speech`, installée depuis l'archive GitHub) est l'argument de build `S2S_REF`, sans valeur par défaut. Dokploy construit depuis `#main:s2s`.
- `conversation.yaml` est la configuration du pipeline, montée dans `/config/conversation.yaml`. Ce dossier en est la source. Le taux d'échantillonnage de la synthèse (24000) est celui du PCM que rend le serveur de voix (phonon, type `audio/pcm`, 16 bits mono).
- `gate/` est le relais devant le service : c'est un petit serveur Python (`gate/gate.py`, `aiohttp` en version exacte dans `gate/requirements.txt`) qui écoute sur le port 8080 du service `conversation-gate`. Dokploy construit son image depuis `#main:s2s/gate`.
- Variables : `LITELLM_URL` et `CONVERSATION_LITELLM_KEY` pour le LLM, `CRISPASR_API_KEY` pour la transcription (la clé que dictee présente déjà au serveur CrispASR), `CONVERSATION_GATE_KEY` pour le relais. Le serveur de voix ne demande pas de clé : le champ `openai_tts_api_key` porte une valeur factice, parce que le client en lirait une dans `OPENAI_API_KEY` sans elle.
- `mounts-conversation.json` décrit le montage de fichier Dokploy de `conversation.yaml` dans le compose `dictee`. Après une modification de `conversation.yaml`, on écrit le montage avec `python3 ../dokployconfig/deploy/mounts.py --catalog s2s/mounts-conversation.json --apply` (variables `DOKPLOY_URL` et `DOKPLOY_API_KEY`), puis on redémarre le service. Quand le compose tourne sur un serveur distant de Dokploy, cet outil ne trouve pas le conteneur, parce qu'il n'envoie pas le serveur : l'écriture passe alors par l'API de Dokploy (`mounts.update`), et un redémarrage du seul conteneur `conversation` suffit à prendre le nouveau fichier. Le relais n'a aucun montage : sa seule configuration est la variable `CONVERSATION_GATE_KEY`.

Vérification : `S2S_REF=4d067e7977f05920daa13c089adc396b51a27384 make s2s-check` construit l'image, valide la configuration dedans, puis construit l'image du relais et y lance ses tests.

La sonde `probe_litellm.py` mesure ce que LiteLLM renvoie pour les alias hébergés de transcription et de synthèse, que le service n'utilise plus mais que le test de compatibilité emploie encore pour fabriquer son audio d'entrée. Ses tests sont dans `tests/test_probe.py`.

`openai_tts_voice_override` impose la voix `Lucien` au serveur, quelle que soit la voix qu'Open WebUI envoie dans `session.update`. `openai_tts_voice` reste la voix par défaut.

`openai_stt_language: fr` envoie `language=fr` à chaque transcription, pour que le moteur ne devine pas la langue sur une voix faible.

`openai_stt_model` n'a pas d'effet : le serveur CrispASR ne charge que le modèle de son `.env` (`ASR_MODEL_URL`) et ignore le nom reçu. Le champ porte le nom du modèle chargé pour que le fichier dise ce qui tourne.

`openai_stt_max_window_s: 6` borne à 6 secondes l'audio envoyé à chaque transcription. Sans ce réglage, le service renvoie tout l'audio du tour de parole à chaque transcription partielle, et sur un moteur sans carte graphique le délai monte avec la durée de la prise de parole (2,6 s pour un tour d'environ 15 s). Avec lui, le service coupe le tour au creux le plus calme de la dernière seconde et demie de chaque fenêtre, transcrit chaque fenêtre close une seule fois et ne retranscrit que la fin : sur un tour de 25 s, la transcription finale prend 0,5 s et aucune requête ne dépasse 1,4 s. Une coupe peut tomber dans un mot quand la parole ne marque pas de pause, et la ponctuation change aux coupes ; une fenêtre de 8 secondes coupe moins souvent, pour 0,15 s de plus.

Mesuré sur le serveur visé à travers le relais, le délai entre la fin de l'audio et le premier son de la réponse est de 2,8 s à la médiane (2,2 à 3,2 s). Une transcription courte prend 0,3 s, le premier son de la voix arrive en 0,1 s, et le LLM met 0,7 à 3,1 s : c'est lui qui fait le délai d'un tour.

## Relais

Le relais sert à deux choses. Il protège le service par une clé, et il retire un événement que speech-to-speech ne connaît pas.

- Toute requête doit porter `Authorization: Bearer <CONVERSATION_GATE_KEY>`, comparée à temps constant. Sans cet en-tête ou avec une autre valeur, la réponse est 401 sans corps.
- `CONVERSATION_GATE_KEY` doit être une valeur aléatoire non vide. Le relais refuse de démarrer si elle manque ou si elle est vide. Aucun autre caractère n'est interdit : la clé est comparée telle quelle, sans motif ni joker.
- Une ouverture WebSocket autorisée est relayée vers `ws://conversation:8765` avec le même chemin et la même query string. Une requête autorisée qui n'est pas une ouverture WebSocket reçoit 404. Une cible qui ne commence pas par `/` reçoit 400 avant toute connexion au service. La connexion vers le service a un délai de 10 s, sans délai total ni délai de lecture : un appel muet n'est jamais coupé.
- Côté client vers serveur, une trame texte dont le JSON a pour `type` `input_audio_buffer.clear` est retirée. Open WebUI l'envoie à chaque coupure du micro, speech-to-speech y répond par un `error` et le bridge d'Open WebUI met fin à l'appel. Toute autre trame, texte ou binaire, passe sans changement et dans l'ordre. Côté serveur vers client, tout passe sans changement. On retire ce filtre quand speech-to-speech gérera l'événement.
- Une fermeture d'un côté ferme l'autre avec le même code. Si le service est injoignable, le client est fermé avec le code 1011.
- Les journaux ont une ligne par ouverture et une par fermeture, avec le nombre d'événements `clear` retirés. Ils ne contiennent ni en-tête, ni clé, ni chemin, ni contenu de trame.
- Le conteneur écoute sur `0.0.0.0:8080` et tourne sous un utilisateur sans privilège. Il n'a aucun volume. Son contrôle de santé est une simple connexion TCP au port 8080, parce que toute requête HTTP sans la clé reçoit 401.

Les tests sont dans `gate/tests/test_gate.py` et tournent dans l'étape `test` de `gate/Dockerfile` (`docker build --target test`), que `make s2s-check` lance. L'étape finale, `runtime`, est celle que Dokploy construit.

Le test de compatibilité `compat_test.py` rejoue les événements du bridge d'Open WebUI contre le service déployé, à travers le gardien. Il lit `CONVERSATION_URL`, `CONVERSATION_GATE_KEY`, `LITELLM_URL` et `LITELLM_KEY`, affiche `PASS` ou `FAIL` pour chacun des dix points de la spec et sort avec le code 1 si l'un échoue. Le point 10 (micro coupé) envoie `input_audio_buffer.clear` après de l'audio, puis vérifie que la session reste ouverte et répond à une question parlée : sans le relais il échoue, même avec `--skip-gate`. Le serveur n'a qu'une place de session : le script ferme chaque session avant d'en ouvrir une autre. Avec `--skip-gate`, il vise un service local sans gardien (`CONVERSATION_URL=ws://127.0.0.1:8765/v1/realtime`) : le point 1 est affiché `SKIP`, non applicable en local, et `CONVERSATION_GATE_KEY` n'est plus requise. Ses tests sont dans `tests/test_compat.py`.
