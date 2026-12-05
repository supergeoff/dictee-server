# Annulation d'une réunion : dictee ferme sa requête au moteur

## Contexte

Jusqu'à la version 0.8.55, le serveur CrispASR ne voyait pas qu'un client raccrochait. Une réunion annulée dans dictee continuait donc dans le serveur jusqu'au bout et gardait un worker et sa mémoire (issue CrispStrobe/CrispASR#615, ouverte le 29 novembre 2026).

Le même jour, la PR #28 (commit `87ab547`, fusion `7a56ca4`) a contourné ce défaut. Quand une réunion est annulée, l'adaptateur `crispasr` garde ouverte la requête du fichier entier, et la file des tâches longues attend la fin de cette requête (`settled`) avant de lancer la tâche suivante. Deux réunions ne se cumulent plus dans le serveur, mais le calcul de la réunion annulée continue jusqu'au bout.

La version 0.8.56 de CrispASR, publiée le 5 décembre 2026, corrige l'issue #615 (commit amont `2a4e826`). Le serveur vérifie la connexion avant de commencer, avant chaque morceau d'un fichier long et avant la séparation des locuteurs. S'il voit que le client est parti, il s'arrête, écrit `client disconnected, stopping transcription` dans son journal et libère le worker. Un morceau ou une séparation des locuteurs déjà commencés vont jusqu'au bout.

Tant que dictee garde la requête ouverte, le serveur ne voit aucun raccroché, et ce correctif ne sert à rien. Le compose `dictee` de Dokploy déclare aujourd'hui `CRISPASR_VERSION` à 0.8.55, sans proxy entre dictee et le serveur CrispASR.

## Objectif

Quand une réunion est annulée, dictee ferme sa requête au serveur CrispASR, qui arrête le calcul à son prochain point de contrôle. La tâche longue suivante démarre aussitôt, sans attendre la réponse du serveur. Un arrêt de dictee ferme aussi ses connexions : le serveur arrête alors la réunion en cours au lieu de la finir pour personne.

## Choix

Le contournement est retiré par l'annulation du commit `87ab547` (`git revert`), qui s'applique sans conflit sur `main` (vérifié le 5 décembre 2026 sur `b0ddd6b`). Le code revient à son état d'avant le 29 novembre : à l'annulation, `_transcribe_whole` annule la requête HTTP, ce qui ferme la connexion. Le revert retire `_abandoned`, `_forget`, `_post_whole` et `settled` de l'adaptateur `crispasr`, `settled` du rôle `FileTranscriber`, le paramètre `settled` de `LongLane` et son branchement dans `create_app`, l'attribut `settling` du faux moteur, ainsi que les tests de ce mécanisme. Il rétablit les deux tests d'avant, qui vérifient la fermeture du fichier envoyé et l'absence de tâche asyncio restante après une annulation.

Un nouveau test vérifie que la requête d'une réunion annulée est coupée avant la réponse du faux serveur. Il échoue avec le contournement et passe après le revert.

La documentation décrit ensuite le nouveau comportement : le paragraphe de l'annulation dans `README.md` et dans la spec du 31 octobre, et le constat « Annulation et moteur » de la spec du 28 novembre.

dictee n'attend pas que le serveur ait fini après la fermeture, car il n'en reçoit plus aucun signal.

## Limite acceptée

Le serveur termine une séparation des locuteurs déjà commencée. Si une réunion est annulée pendant cette dernière phase et qu'une autre réunion attend en file, la seconde démarre pendant que le serveur finit la première. Pour la réunion de 118 minutes mesurée le 28 novembre, la séparation des locuteurs occupe jusqu'à 5,8 Go, et la limite de mémoire du service `crispasr` est de 8 Go. Le contournement protégeait de ce cas, au prix de tout le calcul de chaque réunion annulée. Ce cas demande une annulation pendant la séparation des locuteurs et une seconde réunion déjà en file : il est rare dans une stack à un ou deux utilisateurs, et cette spec l'accepte.

## Mise en production

Le code sans contournement ne doit pas tourner avec CrispASR 0.8.55 : chaque réunion annulée y continuerait, et la suivante s'y ajouterait. La version de CrispASR est un argument de build du compose de Dokploy, et un redéploiement construit les deux images depuis `main`. L'ordre est donc le suivant, chaque étape avec l'accord de Geoff :

1. push de la branche et ouverture de la PR ;
2. fusion de la PR sur `main` par Geoff ;
3. passage de `CRISPASR_VERSION` de 0.8.55 à 0.8.56 dans le compose `dictee` de Dokploy, puis redéploiement du compose.

La version 0.8.56 change aussi d'autres choses que l'issue #615 (VAD Silero v6.3 par défaut pour `--vad`, modèles, corrections), d'où les contrôles après déploiement.

## Vérification

- Sur la branche, `make test` passe en entier, et le nouveau test échoue avant le revert.
- `make integration` ne tourne ni sur la devbox (6 Go de mémoire) ni sur le Mac (sans Docker). La vérification réelle se fait donc en production, après le déploiement.
- Après le déploiement, `/health` répond 200, une dictée courte est transcrite, et la dictée en direct de Dictate fonctionne, car son protocole a été relevé sur la version 0.8.55.
- Une réunion lancée depuis dictee-app puis annulée en cours fait apparaître `client disconnected, stopping transcription` dans le journal du conteneur `crispasr`, et le CPU de ce conteneur retombe.

## Hors périmètre

- Aucune route d'annulation n'existe chez CrispASR : le mainteneur a fait de la fermeture de connexion le seul moyen d'annuler.
- Le chemin par morceaux (fichier sans locuteurs) et la dictée en direct ne changent pas.
- Le service `conversation`, qui appelle le serveur CrispASR sans passer par dictee, ne change pas.
