# Couverture du groupe tasks : familles TSK, EXE, CUT, CSP et DB

Les cas sont dans `bench/src/cases_tasks.blood`, et leurs enregistrements dans `bench/records/`.

| Comportement | Cas du banc, ou test Blood |
|---|---|
| TSK-01 | `TSK-01/en-file-en-cours-reussie`, `TSK-01/echec`, `TSK-08/annuler-en-cours-et-en-file` (cancelled) |
| TSK-02 | `TSK-02/dates-et-avancement` |
| TSK-03 | `TSK-03/sortie-par-format`, `TSK-01/echec`, `TSK-01/en-file-en-cours-reussie` |
| TSK-04 | `TSK-04/visibilite`, `TSK-04/compte-par-defaut`, `TSK-13/expiration-borne-incluse` (tâche expirée) |
| TSK-05 | `TSK-05/rendu-demande-a-la-lecture`, `TSK-05/granularites-gardees-et-format-herite` |
| TSK-06 | `TSK-06/format-incompatible-ou-inconnu`, `TSK-06/granularites-refusees` |
| TSK-07 | `TSK-07/401-et-404-avant-400` |
| TSK-08 | `TSK-08/annuler-en-cours-et-en-file`, `TSK-08/finie-inchangee-et-introuvable` |
| TSK-09 | `TSK-09/echec-502-en-synchrone`, `TSK-09/annulee-409`, `TSK-09/erreur-imprevue-500`. Le 429 `overloaded` et `interrupted` : `dictee/src/transcribe_tests.blood` : « TSK-09 : chaque fin sans résultat a son erreur », « TSK-09 et SSE-08 : un moteur saturé donne 429 à la requête qui attend comme au flux, qui ne crée pas de tâche » |
| TSK-10 | `TSK-10/rejoint-en-cours-puis-reussie`, `TSK-10/reglages-qui-separent`, `TSK-10/consignes-seulement-pour-clean` |
| TSK-11 | `TSK-11/echec-annulee-expiree-jamais-rejointes`, `TSK-11/la-plus-recente-l-emporte`, `TSK-11/decisions-rejointes-ou-non`, `TSK-11/repli-reel-refait-la-tache`, `TSK-11/cleaned-derriere-un-repli-plus-recent` |
| TSK-12 | `TSK-12/forme-et-ordre-des-identifiants` |
| TSK-13 | `TSK-13/expiration-borne-incluse` |
| TSK-14 | `TSK-14/anciennes-taches` |
| TSK-15 | `dictee/src/store_tests.blood` : « TSK-15 un horodatage hors de 48 bits est refusé pour un identifiant », « the digest and the ids keep the original's form » |
| TSK-16 | `TSK-16/premiere-fin-demarrages-et-debut`, `EXE-09/retention-fractionnaire` |
| TSK-17 | `TSK-17/empreintes-des-reglages`, `TSK-17/morceaux-en-base`, `EXE-04/reunion-recommence-au-debut` (coupes null). Les réglages de l'empreinte, les coupes vides et le remplacement d'un morceau : `dictee/src/store_tests.blood` : « TSK-17 et DB-06 : l'empreinte suit les réglages, des coupes vides diffèrent d'aucune, la voix s'efface », « a finished task keeps its first end » |
| EXE-01 | `EXE-01/textes-joints-et-instants-decales` |
| EXE-02 | `EXE-02/avancement-par-morceaux`, `EXE-02/avancement-de-reunion-qui-ne-recule-pas`, `CSP-07/avancement-plafonne-a-95-pour-cent` |
| EXE-03 | `EXE-03/quarante-secondes-un-seul-morceau`, `EXE-03/au-dela-de-quarante-secondes` |
| EXE-04 | `EXE-04/reprise-des-morceaux-manquants`, `EXE-04/reunion-recommence-au-debut` |
| EXE-05 | `EXE-05/indisponible-puis-pret`, `EXE-05/sature-puis-coupure`, `EXE-05/attente-de-la-disponibilite`, `EXE-05/reprise-d-une-reunion`. L'échec après 3 reprises et les pauses : `dictee/src/runner_tests.blood` : « EXE-05 : trois reprises, puis l'échec du moteur saturé », « EXE-05 et EXE-06 : chaque reprise attend sa pause, et un moteur jamais prêt n'en compte aucune », « EXE-05, EXE-06, EXE-12 et EXE-13 : les délais réels » |
| EXE-06 | `EXE-06/erreur-sans-reprise`, `EXE-06/morceaux-faits-gardes-apres-echec`, `EXE-06/audio-illisible-a-la-reprise`. Le moteur qui ne redevient pas prêt : `dictee/src/runner_tests.blood` : « EXE-06 : ni reprise d'une requête refusée, ni reprise sans moteur prêt, ni annulation pendant l'attente », « EXE-05 et EXE-06 : chaque reprise attend sa pause, et un moteur jamais prêt n'en compte aucune », « EXE-05, EXE-06, EXE-12 et EXE-13 : les délais réels » |
| EXE-07 | `EXE-07/longues-une-a-une-courtes-ensemble` |
| EXE-08 | `EXE-08/annuler-lance-la-suivante` |
| EXE-09 | `EXE-09/retention-depuis-la-fin`, `EXE-09/retention-fractionnaire` |
| EXE-10 | `EXE-10/reprise-dans-l-ordre-de-creation`, `EXE-10/interrompue-apres-trois-demarrages` |
| EXE-11 | `EXE-11/arret-garde-les-taches-et-l-audio`. La tâche soumise après l'arrêt : `dictee/src/runner_tests.blood` : « EXE-11 : arrêt puis redémarrage » |
| EXE-12 | `EXE-12/menage-au-demarrage`. La période de 600 s et la survie à une erreur : `dictee/src/runner_tests.blood` : « EXE-12 : le ménage efface les tâches expirées et les vieux dossiers orphelins, à sa période », « EXE-12 : le ménage survit à une erreur et reprend à la période suivante », « EXE-05, EXE-06, EXE-12 et EXE-13 : les délais réels » |
| EXE-13 | `dictee/src/runner_tests.blood` : « EXE-02 et EXE-13 : l'avancement d'une réunion monte, ne recule pas et survit à une reprise », « EXE-13 : l'avancement d'une réunion ne s'écrit pas avant sa période », « EXE-05, EXE-06, EXE-12 et EXE-13 : les délais réels » |
| CUT-01 | les cas `CUT-01/*` |
| CUT-02 | `CUT-02/maximum-de-15-s-en-flux`, `CUT-02/fenetre-de-15-s-bornes-et-absence` |
| CUT-03 | `CUT-03/plus-de-dix-minutes-bout-a-bout`. Les silences reçus dans le désordre : `dictee/src/cuts_tests.blood` : « CUT-03 l'ordre des silences reçus ne change pas les coupes » |
| CUT-04 | les cas `CUT-04/*` |
| CUT-05 | `CUT-04/silence-jusqu-a-la-fin` (silence ouvert), `EXE-06/audio-illisible-a-la-reprise`. Les lignes lues, le délai et la mort de ffmpeg : `dictee/src/cuts_tests.blood` : « seules les lignes du filtre comptent », « un fichier illisible ou une passe trop longue donnent une erreur sans chemin » |
| CSP-01 | `CSP-01/requete-d-un-morceau`, `CSP-01/adresse-cle-et-methode-reglees` |
| CSP-02 | `CSP-02/aucun-terme-du-glossaire`, `CSP-02/reunion-et-personnes` |
| CSP-03 | `CSP-03/pret-seulement-si-ok` |
| CSP-04 | `CSP-04/statuts-d-erreur`, `CSP-04/reponses-illisibles`, `CSP-04/sans-parole`, `CSP-04/connexion-coupee-pendant-la-reponse`, `EXE-05/sature-puis-coupure`. Le délai dépassé : `dictee/src/engine_file_tests.blood` : « CSP-04 une réponse qui ne vient pas avant le délai rend le moteur indisponible » |
| CSP-05 | `dictee/src/engine_file_tests.blood` : « CSP-05 et CSP-07 délai d'une réunion et avancement estimé », « CSP-05 et CSP-06 un morceau attend 600 s, et un fichier entier part du disque » |
| CSP-06 | `CSP-06/abandon-ferme-la-requete`. La lecture depuis le disque et la fermeture du fichier : `dictee/src/engine_file_tests.blood` : « CSP-05 et CSP-06 un morceau attend 600 s, et un fichier entier part du disque », « CSP-06 le fichier envoyé est refermé après une erreur du serveur comme après un abandon » |
| CSP-07 | `CSP-07/avancement-plafonne-a-95-pour-cent`, `CSP-07/quatre-fois-le-temps-ecoule` |
| CSP-08 | `CSP-08/flux-d-un-seul-morceau`, `CSP-08/flux-en-morceaux`, `CSP-08/reunion-en-flux-en-une-passe` |
| DB-01 | `DB-01/cle-creee-et-rangee-hachee` |
| DB-02 | `DB-02/dernier-usage` |
| DB-03 | `DB-03/revocation` |
| DB-04 | `DB-04/dates-iso-en-utc` |
| DB-05 | `DB-05/email-sans-casse`. La mise à jour d'un `sub` connu : `dictee/src/store_tests.blood` : « accounts, keys and settings » ; `dictee/src/app_tests.blood` : « LOG-09 une connexion réussie n'écrit que « login user=N », et WEB-03 met le compte à jour » |
| DB-06 | `DB-06/reglages-partiels-et-effaces`. L'effacement de la voix, que la page refuse : `dictee/src/store_tests.blood` : « TSK-17 et DB-06 : l'empreinte suit les réglages, des coupes vides diffèrent d'aucune, la voix s'efface » |
| DB-07 | les cas `DB-07/*` |
| DB-08 | `DB-08/dossier-cree-et-donnees-gardees` |
