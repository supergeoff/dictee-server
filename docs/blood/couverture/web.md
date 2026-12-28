# Couverture du groupe web

Tous les cas sont dans `bench/src/cases_web.blood`, et leurs enregistrements dans `bench/records/WEB/`.

| Comportement | Cas du banc, ou test Blood |
|---|---|
| WEB-01 | `WEB-01/sans-session` (GET, `?saved=1`, HEAD). |
| WEB-02 | `WEB-02/redirection`, `connexions-repetees`, `head`, `barres-finales`, `injoignable`, `metadonnees-en-echec-puis-retablies`. |
| WEB-03 | `WEB-03/es256`, `rs256`, `session-neuve`, `nouveau-compte`, `email-mis-a-jour`. Le nom remplacé par l'email n'est pas visible de l'extérieur : `dictee/src/web_tests.blood` : « le nom du compte est remplacé par l'email quand il manque, et un compte sans sub ni email est refusé ». La mise à jour du compte à la connexion suivante : `dictee/src/app_tests.blood` : « LOG-09 une connexion réussie n'écrit que « login user=N », et WEB-03 met le compte à jour ». |
| WEB-04 | `WEB-04/userinfo-*`, `sans-id-token`, `state-*`, `sans-cookie`, `erreur-oauth`, `code-absent`, `retour-rejoue`, `jeton-*` (nonce, signature, algorithme, issuer, audience, `azp`, dates, `at_hash`), `token-*`, `jwks-*`. |
| WEB-05 | `WEB-05/email-pris`, `email-pris-autre-casse`, et la fin de `WEB-03/email-mis-a-jour`. |
| WEB-06 | `WEB-06/*` (compte disparu, numéro repris, `sub` absent, types, expiration aux deux bornes, date future, autre secret, falsification, autres cookies, `/v1`). Les attributs du cookie sont dans chaque réponse qui le pose. |
| WEB-07 | En-têtes de chaque page enregistrée (200, 400, 401, 403, 404, 409, 413, 502). `WEB-07/page-d-anna` et `routes-et-methodes` (404, 405, redirections de la barre finale). |
| WEB-08 | `WEB-07/page-d-anna`, `WEB-08/*` (échappement, aucune clé, clé révoquée, noms de voix, voix par défaut, aucune voix, moteur en panne, liste illisible). |
| WEB-09 | L'empreinte du style, dans chaque page enregistrée, fixe la feuille Stack UI au caractère près. Les palettes et le contraste : `dictee/src/web_tests.blood` : « l'habillage porte les deux thèmes de Stack UI, au contraste AA, et ne charge rien d'ailleurs ». |
| WEB-10 | `WEB-10/icon.svg`, `apple-touch-icon.png`, `Figtree-Variable.ttf`, `chemins-voisins`. Les dimensions 180 × 180, la licence et la version copiée : `dictee/src/web_tests.blood` : « les fichiers embarqués sont ceux de dictee/assets ». |
| WEB-11 | `WEB-11/keys`, `revoke`, `settings`, `reset-instructions`, `logout`, `jeton-ailleurs`, `corps-non-lu-sans-session`. La liste des routes POST : `dictee/src/web_routes_tests.blood` : « aucun POST n'agit sans le jeton de sa propre session ». Ce test vérifie que chaque cible est une route POST, mais ne peut pas énumérer les routes : une route ajoutée à `page_of` doit être ajoutée à sa liste. |
| WEB-12 | `WEB-12/annonce-trop-grand`, `taille-exacte`, `morceaux`, `multipart`. |
| WEB-13 | `WEB-13/creation-usage-revocation`, `libelles`, `libelle-nettoye-et-double`, `formulaire-brut`, `cle-d-autrui-ou-inconnue`. La clé absente du cookie découle du contenu du cookie, qui n'a que `user_id`, `sub` et `csrf`. |
| WEB-14 | `WEB-14/champs-recus-seulement`, `consignes-par-defaut-rangees-vides`. La page montre les consignes par défaut : `dictee/src/web_routes_tests.blood` : « WEB-14 les consignes par défaut sont rangées vides et la page les montre dans les deux cas ». |
| WEB-15 | `WEB-15/refus`, `bornes-acceptees`, `panne-du-moteur-de-voix`. |
| WEB-16 | `WEB-16/deconnexion`. |
| WEB-17 | `WEB-17/*`. Le 429 attend les réessais de 10 s. Deux synthèses simultanées et un échec : `dictee/src/web_tests.blood` : « un aperçu n'est fabriqué que par une requête à la fois, et un échec n'est pas gardé ». |
| WEB-18 | `WEB-18/plages`. |
| WEB-19 | `dictee/src/web_tests.blood` : « une plage faite d'espaces se lit en temps linéaire, et sa forme est celle de l'original ». `WEB-18/plages` fixe seulement la réponse à 8000 espaces. |

Écart connu avec l'original : un jeton dont `exp` dépasse un entier de 64 bits est refusé.
