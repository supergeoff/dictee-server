# dictee-server : interdits propres au dépôt

Ce fichier ne garde que ce que la lecture du dépôt ne montre pas.

- N'ajoute aucune route maison qui remplace une route de l'API audio d'OpenAI : une application standard doit fonctionner sans réglage particulier.
- Ne rends aucune route dépendante d'un moteur précis, et n'écris pas ce que le moteur sait déjà faire.
- Ne mets ni glossaire ni consigne personnelle dans les valeurs par défaut : chacun règle son espace sur la page.
- Ne change pas le commit de blood-stt sans rejouer les tests `models`.
- Ne modifie pas `conversation.yaml` sur la plateforme de déploiement : `s2s/conversation.yaml` est sa source.
- N'annonce pas un déploiement après une fusion : elle change seulement ce que le prochain déploiement construira.
