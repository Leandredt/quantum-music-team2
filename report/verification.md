# Vérification : chaque affirmation, sa preuve, son état

**Date : 13 décembre 2026.** Python 3.12.14, Qiskit 2.3.1, Qiskit Aer 0.17.2.
Pour tout relancer : `pytest` (moins d'une minute) puis les scripts de `experiments/`
(environ 5 minutes en tout). Chaque script écrit ses critères et son verdict dans
`results/<nom>.json`.

## 1. Tests automatiques : 86 tests, tous passent

| Affirmation | Preuve | État |
|---|---|---|
| Ordre des bits : le qubit 0 est à droite ; colonne `int(bits, 2)` | `tests/test_conventions.py` (3 tests) | vérifié |
| Les fonctions respectent les signatures du document de rôles (arguments convenus en premier, ajouts optionnels) | `tests/test_interfaces.py` (10 tests) | vérifié |
| Règle de Born : P(0) = cos²(θ/2) sur 41 angles | `test_circuits.py::test_regle_de_born_un_qubit` | vérifié |
| Étape B : θ = 2 arccos √0,8 donne P(Do) = 0,8 | `test_circuits.py` | vérifié |
| Mesures simulées : 4 000 tirs dans ±4σ ; même graine, mêmes mesures | `test_circuits.py` | vérifié |
| Toutes les chaînes de bits sont présentes et leurs probabilités somment à 1 | `test_circuits.py` | vérifié |
| Sans CNOT, P(q₁q₀) = p₁(q₁)·p₀(q₀) (état produit) | `test_circuits.py` (5 tirages) | vérifié |
| Table, angles 0 ou π : Frère Jacques reproduit avec probabilité 1 | `test_circuits.py` | vérifié |
| RY(π/2) puis CNOT donne exactement 50 % 00, 50 % 11 | `test_circuits.py` | vérifié |
| Sans CNOT, distance à cette cible ≥ √2 − 1 (grille 37 × 37) | `test_circuits.py` | vérifié |
| Deux RY successives = une seule RY ; une RZ intercalée l'empêche | `test_circuits.py` (2 tests) | vérifié |
| Nombre de paramètres : table 2T, reupload 2·n·L | `test_circuits.py` | vérifié |
| Règle du décalage exacte (écart aux différences finies < 10⁻⁷) pour les 4 variantes | `test_circuits.py::test_regle_du_decalage_exacte` | vérifié |
| L'exemple de gradient de l'entropie croisée du guide (section 4 de `circuits.md`) est juste | `test_circuits.py::test_gradient_de_l_entropie_croisee_du_guide` | vérifié |
| Messages d'erreur explicites (famille inconnue, mauvais nombre d'angles, t hors limites, tirs < 1) | `test_circuits.py` | vérifié |
| Les circuits restent utilisables depuis un autre fil d'exécution | `test_circuits.py::test_utilisable_depuis_un_autre_fil` | vérifié |
| Qiskit ne plante pas quand on l'utilise dans des fils successifs (défaut de la 2.6.2) | `tests/test_environnement.py` (processus séparé) | vérifié |
| L'application démarre, affiche ses 4 onglets, et supporte un changement d'ansatz | `tests/test_app.py` (2 tests) | vérifié |
| Le notebook de l'étape A s'exécute de bout en bout | `tests/test_notebooks.py` | vérifié |

## 2. Expériences reproductibles

| Affirmation | Script → résultat | Critères | État |
|---|---|---|---|
| Étape A : calcul exact = cos²(θ/2) ; mesures à 100 et 1 000 tirs dans ±3σ ; 10 000 tirs à θ_B donnent 0,8039 | `etape_a.py` → `results/etape_a.json` | 5 critères | vérifié |
| Intrication : distance minimale sans CNOT 0,4173 sur 181 × 181 angles (borne √2 − 1 = 0,4142) ; 0 avec CNOT | `intrication.py` → `results/intrication.json` | 3 critères | vérifié |
| Encodage 2πt/T meilleur que πt/T : 100 % de notes justes dès L = 3 contre L = 4 (Frère Jacques), dès L = 4 contre jamais jusqu'à L = 4 (Au clair de la lune) | `encodage_position.py` → `results/encodage_position.json` | 2 critères | vérifié |
| Table : P(cible) = 1 pour les deux mélodies ; reupload : 100 % avec moins de 2T paramètres ; vote majoritaire juste avec le nombre de tirs prévu par la marge | `capacite.py` → `results/capacite.json` | 6 critères | vérifié |
| Schémas des circuits | `schemas_circuits.py` → `figures/circuit_*.png` | relecture visuelle | vérifié |

## 3. Vérifications manuelles

| Vérification | Comment | État |
|---|---|---|
| Application réelle : les 4 onglets s'affichent ; changement d'ansatz, rechargement de la page et nouvelle session sans plantage du serveur | navigateur, serveur Streamlit local, 13 décembre 2026 | vérifié |
| Figures lisibles : pas de chevauchement, titres exacts | relecture des 6 images de `figures/` | vérifié |
| Intégration continue GitHub (Ubuntu, Python 3.12) : ruff propre, 86 tests passent | exécution n° 49137524849, 13 décembre 2026 | vérifié |

## 4. Écarts constatés et corrigés (pour mémoire)

| Problème | Cause | Correction |
|---|---|---|
| L'application plantait au deuxième clic (erreur de segmentation) | défaut de Qiskit 2.6.2 avec les fils d'exécution, reproduit hors de Streamlit | Qiskit fixé en 2.3.1 ; test `test_environnement.py` |
| Critère « vote majoritaire juste à 200 tirs » non tenu pour un modèle (Au clair de la lune, L = 4, CNOT) | toutes les notes sont justes, mais la marge entre la note cible et sa rivale n'est que de 0,006 : il faut environ 139 000 tirs | critère remplacé par « vote juste avec le nombre de tirs prévu par la marge », N ≈ 9(p₁ + p₂)/m² ; le résultat à 200 tirs reste enregistré (`vote_200_tirs_correct`) et l'écart est expliqué dans `circuits.md` |
| `import quantum_music` échouait parfois sur macOS | le fichier de lien `.pth` de l'environnement virtuel est marqué « caché » par macOS, et Python 3.12 l'ignore | `pythonpath = ["src"]` dans la configuration de pytest ; `PYTHONPATH=src` documenté dans le README |

## 5. Ce qui n'est pas vérifié

- Comportement sur une vraie machine quantique ou avec un modèle de bruit.
- Démonstration analytique que le minimum sans CNOT vaut exactement √2 − 1 (trouvé
  numériquement ; l'impossibilité d'atteindre 0 est, elle, démontrée).
- Généralisation à d'autres mélodies, à plus de 11 notes, ou à 3 qubits.
- Onglet audio de l'application : il attend le module de Thomas.
