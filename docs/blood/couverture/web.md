# Couverture du groupe web

Tous les cas sont dans `bench/src/cases_web.blood`, et leurs enregistrements dans `bench/records/WEB/`.

| Comportement | Cas du banc, ou « test Blood » avec le test d'origine |
|---|---|
| WEB-01 | `WEB-01/sans-session` (GET, `?saved=1`, HEAD). |
| WEB-02 | `WEB-02/redirection`, `connexions-repetees`, `head`, `barres-finales`, `injoignable`, `metadonnees-en-echec-puis-retablies`. |
| WEB-03 | `WEB-03/es256`, `rs256`, `session-neuve`, `nouveau-compte`, `email-mis-a-jour`. Le nom remplacé par l'email n'est pas visible de l'extérieur : test Blood (`test_callback_creates_the_account_then_updates_its_email`). |
| WEB-04 | `WEB-04/userinfo-*`, `sans-id-token`, `state-*`, `sans-cookie`, `erreur-oauth`, `code-absent`, `retour-rejoue`, `jeton-*` (nonce, signature, algorithme, issuer, audience, `azp`, dates, `at_hash`), `token-*`, `jwks-*`. |
| WEB-05 | `WEB-05/email-pris`, `email-pris-autre-casse`, et la fin de `WEB-03/email-mis-a-jour`. |
| WEB-06 | `WEB-06/*` (compte disparu, numéro repris, `sub` absent, types, expiration aux deux bornes, date future, autre secret, falsification, autres cookies, `/v1`). Les attributs du cookie sont dans chaque réponse qui le pose. |
| WEB-07 | En-têtes de chaque page enregistrée (200, 400, 401, 403, 404, 409, 413, 502). `WEB-07/page-d-anna` et `routes-et-methodes` (404, 405, redirections de la barre finale). |
| WEB-08 | `WEB-07/page-d-anna`, `WEB-08/*` (échappement, aucune clé, clé révoquée, noms de voix, voix par défaut, aucune voix, moteur en panne, liste illisible). |
| WEB-09 | L'empreinte du style, dans chaque page enregistrée, fixe la feuille Stack UI au caractère près. Les palettes et le contraste : test Blood (`test_pages_declare_the_stack_ui_palettes_for_light_and_dark`, `test_stack_ui_muted_text_reaches_aa_contrast_in_both_themes`, `test_the_icon_has_an_outline_in_dark_mode`, `test_local_additions_are_only_what_stack_ui_does_not_cover`). |
| WEB-10 | `WEB-10/icon.svg`, `apple-touch-icon.png`, `Figtree-Variable.ttf`, `chemins-voisins`. Les dimensions 180 × 180 découlent de l'empreinte du fichier. La licence et la version copiée : test Blood (`test_the_font_licence_travels_with_the_font`, `test_the_vendored_stack_ui_names_its_version_and_points_the_font_at_the_application`). |
| WEB-11 | `WEB-11/keys`, `revoke`, `settings`, `reset-instructions`, `logout`, `jeton-ailleurs`, `corps-non-lu-sans-session`. La liste complète des routes POST : test Blood (`test_every_post_route_of_the_page_is_covered_by_the_csrf_tests`). |
| WEB-12 | `WEB-12/annonce-trop-grand`, `taille-exacte`, `morceaux`, `multipart`. |
| WEB-13 | `WEB-13/creation-usage-revocation`, `libelles`, `libelle-nettoye-et-double`, `formulaire-brut`, `cle-d-autrui-ou-inconnue`. La clé absente du cookie découle du contenu du cookie, qui n'a que `user_id`, `sub` et `csrf`. |
| WEB-14 | `WEB-14/champs-recus-seulement`, `consignes-par-defaut-rangees-vides`. La page montre les consignes par défaut que la base les range vides ou non : test Blood (`test_settings_are_saved_and_default_instructions_stay_empty`). |
| WEB-15 | `WEB-15/refus`, `bornes-acceptees`, `panne-du-moteur-de-voix`. |
| WEB-16 | `WEB-16/deconnexion`. |
| WEB-17 | `WEB-17/*`. Le 429 attend les réessais de 10 s. Deux synthèses simultanées qui échouent ne sont pas jouées : test Blood (`test_preview_cache_synthesizes_once_when_requests_overlap`, `test_voice_preview_does_not_keep_a_failure`). |
| WEB-18 | `WEB-18/plages`. |
| WEB-19 | Test Blood (`test_a_range_header_made_of_spaces_is_read_in_linear_time`). `WEB-18/plages` fixe seulement la réponse à 8000 espaces. |

Écart connu avec l'original : un jeton dont `exp` dépasse un entier de 64 bits est refusé.
