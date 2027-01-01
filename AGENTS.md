# dictee-server : règles du dépôt

Ce dépôt porte dictee, un point d'entrée audio auto-hébergé, et l'image du serveur CrispASR qui l'accompagne. Tout son code est écrit en [Blood](https://github.com/anomalyco/blood) 0.0.28, dont la version est fixée dans `workspace.blood`. Le compose de production vit hors du dépôt, qui n'en garde qu'un compose de test, `compose.integration.yaml`. Les specs en cours sont `docs/superpowers/specs/2026-10-31-dictee-server-design.md`, la référence de ce que dictee fait, `docs/superpowers/specs/2026-11-28-moteurs-audio-design.md`, qui décrit les moteurs par rôle (transcription, dictée en direct, voix) et leur bascule, et `docs/blood/SPEC.md`, qui donne l'architecture en Blood et la liste des comportements attendus.

## Principes

- dictee reste compatible avec l'API audio d'OpenAI. Une app standard doit fonctionner sans réglage particulier, et aucune route maison ne remplace une route standard.
- Chaque rôle audio (transcription de fichier, dictée en direct, voix) passe par un moteur que `STT_ENGINE`, `LIVE_ENGINE` et `TTS_ENGINE` choisissent, et les routes ne dépendent d'aucun moteur en particulier. Les fonctions natives du moteur de chaque rôle passent d'abord. dictee n'ajoute que ce que le moteur n'a pas : comptes et clés, réglages de chacun, conversion audio, reformulation, glossaire (CrispASR n'en a pas qui marche), tâches enregistrées, découpage en morceaux et traduction du Realtime d'OpenAI vers la dictée en direct du moteur.
- Rien de personnel dans le dépôt, qui est public : ni glossaire, ni consignes propres à quelqu'un, ni email. Les valeurs par défaut restent neutres, et chacun règle son espace sur la page.
- Aucun secret dans le dépôt. Le `.env` reste sur la plateforme de déploiement.
- dictee garde l'audio d'une tâche jusqu'à sa fin et son texte 24 heures après, et ses journaux n'en contiennent jamais.
- Les versions sont des tags explicites. La version de CrispASR est un argument de build du compose de production, et le dépôt ne l'écrit nulle part : l'essai d'intégration la reçoit de la variable `CRISPASR_VERSION` (`CRISPASR_VERSION=<version> blood run tools.main -- integration`). Cette valeur peut changer : on relit celle du compose avant de lancer la commande.

## Méthode

- Le travail suit le plan tâche par tâche, dans l'ordre. Chaque tâche commence par un test qui échoue, puis le code, puis le test qui passe, puis un commit.
- Une tâche ne présuppose jamais le résultat d'une tâche précédente sans l'avoir vérifié. Quand un critère d'abandon est atteint, on s'arrête et on rapporte au mainteneur.
- On n'annonce jamais qu'une tâche est terminée sans une preuve observée : test lancé, fichier relu, appel exécuté.
- Le travail se fait sur une branche, et le mainteneur fusionne lui-même sur `main`. Les images se construisent depuis `main`, donc une fusion change ce que le prochain déploiement construit, mais elle ne déploie rien et ne change pas le compose : un changement de compose se fait sur la plateforme de déploiement.
- Toute écriture dans un service de production ou sur GitHub hors du dépôt attend l'accord explicite du mainteneur. Les lectures sont libres.

## Commandes

| Commande | Effet |
|---|---|
| `blood check && blood lint && blood test` | Contrôle le code et lance les tests, avec de faux moteurs et sans réseau. |
| `S2S_REF=<ref> blood run tools.main -- s2s-check` | Construit l'image de `s2s/` (serveur speech-to-speech du mode conversation d'Open WebUI), valide `s2s/conversation.yaml` dans l'image, puis construit l'image du relais `s2s/gate`, dont la construction lance les tests. `s2s/` est la source du montage de `conversation.yaml` du compose de production, et `s2s/gate` celle de l'image du relais. |
| `blood run tools.main -- integration` | Demande les variables `CRISPASR_VERSION` (voir Principes), `PTTS_MODEL` (`hf://gradium/phonon-40m-fr@<commit>`) et `HF_TOKEN`, que la commande lit pour fabriquer le `.env`. Lance le compose de test en local avec les vrais modèles sur de courts extraits audio. Elle se joue à la demande, pas à chaque changement, et ne tourne pas dans la CI. |

## Règle des tests

- Pendant le développement : `blood test <fichier ou paquet>` sur ce qui change, puis `blood test --skip-tag verify` pour toute la suite rapide.
- Tout test qui utilise le paquet `verify` porte `@tag("verify")`. Il se joue pendant le développement, quand on touche au code qu'il protège : `blood test --tag verify --timeout 180 <fichier ou paquet>`.
- Avant la production, un seul rejeu automatique : la construction des images `dictee` et `gate` lance leurs tests rapides, et un échec arrête le déploiement.
- Un essai à la main (vrai matériel, vrais modèles, navigateur, Android simulé) reste facultatif : il ne fait pas partie des tests.
- Sur une pull request, seul le contrôle de sécurité `securite` tourne (https://github.com/supergeoff/ci). Aucun test n'y est rejoué, ni ailleurs.

## Écriture

- Documentation et messages de commit en français, en phrases complètes. Code et termes techniques en anglais.
- Les commits se terminent par les lignes d'attribution demandées par la session.
