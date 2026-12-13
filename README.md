# Quantum Music — Team 2

Projet ESILV A5, encadré par Mehdi Arfaoui (CEA).

**Mélodie cible → circuit quantique entraîné → mélodie reconstruite.** On part d'une mélodie
(par exemple Do, Ré, Mi, Do), on règle les angles d'un circuit quantique paramétré pour qu'à
chaque position t la mesure donne la bonne note, puis on reconstruit et on joue la mélodie.

![Ansatz à ré-injection de la position, 2 couches, avec CNOT](figures/circuit_reupload.png)

## Résultats vérifiés (13 décembre 2026)

| Résultat | Preuve |
|---|---|
| Étape A : le circuit suit P(Do) = cos²(θ/2) ; les mesures restent dans la marge statistique | `experiments/etape_a.py`, figure `figures/etape_a_probabilites.png` |
| Étape B : θ = 2 arccos √0,8 ≈ 0,927 rad donne exactement 80 % Do / 20 % Ré | `tests/test_circuits.py` |
| Sans intrication, la cible « 50 % Do / 50 % Fa » est inatteignable (écart minimal √2 − 1 ≈ 0,414) ; avec une CNOT, elle est atteinte exactement | `experiments/intrication.py` |
| Avec des paramètres partagés, Frère Jacques (8 notes) et Au clair de la lune (11 notes) sont représentés sans erreur, avec moins de paramètres qu'une table de notes | `experiments/capacite.py` |
| La règle du décalage de paramètre est exacte pour tous les ansatz (base de l'entraînement) | `tests/test_circuits.py` |

Détails, choix justifiés et limites : [report/circuits.md](report/circuits.md).
Correspondance entre chaque affirmation et sa vérification : [report/verification.md](report/verification.md).

## Équipe

| Membre | Rôle | Fichiers | État |
|---|---|---|---|
| Eva | Physique théorique et validation | `report/`, valeurs de référence des tests | à faire |
| Léandre | Circuits quantiques, application web, mise en forme | `circuits.py`, `app/`, `experiments/` | circuits, étape A, application (version 1) |
| Valentine | Apprentissage automatique et tests | `training.py`, `tests/` | à faire |
| Thomas | Musique : encodage, audio, reconstruction | `encoding.py`, `audio.py`, `reconstruct.py` | à faire |

## Installation

Python 3.11 ou plus récent (l'équipe utilise 3.12).

```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

Qiskit est fixé en version 2.3.1 : la version 2.6.2 fait planter l'application Streamlit
(voir `tests/test_environnement.py`). Ne changez pas cette version sans relancer tous les tests.

## Commandes

```bash
pytest                                     # tous les tests (circuits, notebooks, application)
ruff check .                               # style du code
streamlit run app/streamlit_app.py         # application web
python experiments/etape_a.py              # régénère une figure et son fichier de résultats
```

Si `import quantum_music` échoue sur macOS alors que l'installation s'est bien passée, préfixez
les commandes par `PYTHONPATH=src` (macOS peut masquer le fichier de lien vers `src/` dans
`.venv`, et Python ignore alors ce fichier).

## Utiliser les circuits (pour Valentine, Thomas et Eva)

```python
from quantum_music.circuits import Ansatz, n_params, probabilities, probability_table, sample

ansatz = Ansatz("reupload", n_positions=8, n_layers=3, entangle=True)
w = [0.1] * n_params(2, ansatz)                 # 12 angles
probabilities(w, t=0, n_qubits=2, ansatz=ansatz)            # exact : {'00': ..., '01': ..., ...}
probabilities(w, 0, 2, ansatz, shots=1000, seed=0)          # 1 000 mesures simulées
probability_table(w, 2, ansatz)                 # tableau (8 positions, 4 notes), pour le coût
sample(w, 0, 2, ansatz, shots=16, seed=0)       # ['01', '00', ...] : suite de mesures
```

Le guide complet (formats, conventions, gradient) est dans [report/circuits.md](report/circuits.md#4-guide-pour-léquipe).

## Structure

```text
src/quantum_music/
├── circuits.py      # ansatz paramétrés, calcul exact et mesures     (Léandre)
├── encoding.py      # notes <-> chaînes de bits                      (Thomas)
├── training.py      # coût, optimiseurs, entraînement                (Valentine)
├── reconstruct.py   # reconstruction par vote, score                 (Thomas)
└── audio.py         # synthèse WAV                                   (Thomas)
experiments/         # un script par résultat : figure + fichier JSON (Léandre)
results/             # résultats chiffrés, avec versions et critères de vérification
figures/             # figures du rapport
notebooks/           # étape A pas à pas
tests/               # tests automatiques
app/                 # application Streamlit                         (Léandre)
report/              # rapports
```

## Conventions

- Chaînes de bits dans l'ordre de Qiskit : **le qubit 0 est à droite** (`tests/test_conventions.py`).
- Deux qubits : `00` → Do, `01` → Ré, `10` → Mi, `11` → Fa ; colonne `int(bits, 2)` des tableaux.
- Angles en radians ; position encodée par x_t = 2πt/T ; audio à 44 100 Hz.
- Toute mesure aléatoire accepte une graine (`seed`) pour être reproductible.

## Travail avec Git

1. Une branche par tâche : `git switch -c valentine/etape-b`.
2. Avant de pousser : `pytest` et `ruff check .` doivent passer (la CI GitHub le vérifie aussi).
3. Demande de fusion (pull request) relue par un autre membre avant d'aller sur `main`.
