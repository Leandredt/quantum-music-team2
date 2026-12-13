# Circuits quantiques de Quantum Music — rapport technique

**Auteur : Léandre** (rôle : circuits quantiques, application web, mise en forme).
**Date : 13 décembre 2026.** Versions : Python 3.12, Qiskit 2.3.1, Qiskit Aer 0.17.2.

## En bref

1. Le module `src/quantum_music/circuits.py` fournit deux familles de circuits (« ansatz ») :
   une **table** (un jeu d'angles par note) et un ansatz **à ré-injection** de la position,
   dont les paramètres sont partagés par toutes les notes.
2. **Étape A vérifiée :** le circuit suit P(Do) = cos²(θ/2) sur 61 angles, et 100 % des
   mesures simulées (100 et 1 000 tirs) restent dans ±3 écarts types de la théorie.
3. **L'intrication est nécessaire pour certaines cibles :** sans CNOT, la cible « 50 % Do,
   50 % Fa » reste hors d'atteinte (distance minimale 0,417 sur 181 × 181 réglages, borne
   √2 − 1 ≈ 0,414) ; avec une CNOT, elle est atteinte exactement. La simulation confirme
   l'impossibilité démontrée en théorie.
4. **Les paramètres partagés suffisent pour de vraies mélodies :** Frère Jacques (8 notes)
   est représenté sans erreur avec 12 paramètres, contre 16 pour une table ; Au clair de la
   lune (11 notes) avec 16 paramètres, contre 22.
5. **Ce sur quoi s'appuie l'équipe est testé :** interface commune, ordre des bits, règle du
   décalage de paramètre exacte (gradient de Valentine), format des mesures (Thomas).
   86 tests automatiques passent.

## 1. Périmètre

| Livrable | Fichier | Utilisé par |
|---|---|---|
| Ansatz, calcul exact, mesures simulées | `src/quantum_music/circuits.py` | Valentine (entraînement), Thomas (reconstruction), application |
| Tests de conformité à la théorie | `tests/test_circuits.py` | Eva (valeurs de référence), toute l'équipe |
| Expériences reproductibles | `experiments/*.py` → `results/*.json`, `figures/*.png` | rapport commun |
| Étape A pas à pas | `notebooks/A_un_qubit.ipynb` | toute l'équipe |
| Application web, version 1 | `app/streamlit_app.py` | démonstration |
| Dépôt, environnement, intégration continue | `pyproject.toml`, `requirements.txt`, `.github/` | toute l'équipe |

Hors de mon périmètre et laissés aux responsables : l'entraînement (optimiseurs, effet des
tirs sur la convergence) pour Valentine ; l'encodage, l'audio et la reconstruction pour
Thomas ; la fiche d'équations pour Eva. Les expériences de la section 3.3 utilisent un
optimiseur standard uniquement pour prouver qu'un réglage existe, pas pour étudier
l'entraînement.

## 2. Choix de conception et justifications

### 2.1 Deux familles d'ansatz

**Table** (`Ansatz("table", T)`) : à la position t, une porte RY par qubit, d'angle
θ[t, q]. C'est le circuit proposé par le sujet ; il couvre les étapes A, B et C.
Il compte 2T paramètres pour 2 qubits : il **mémorise** la mélodie note par note, sans rien
partager. Avec `entangle=True`, une CNOT suit les RY, ce qui permet les cibles corrélées.

**Ré-injection** (`Ansatz("reupload", T, L, entangle)`) : les mêmes angles servent à toutes
les positions ; la position entre dans le circuit par l'angle x_t. Chaque couche applique,
sur chaque qubit, RY(x_t) puis RZ(β) puis RY(α), puis une chaîne de CNOT si `entangle`.
Elle compte 4L paramètres pour 2 qubits, quelle que soit la longueur de la mélodie.

![Ansatz à ré-injection, 2 couches](../figures/circuit_reupload.png)

Pourquoi cette structure :

- **Une RZ entre les RY.** Deux RY successives sur un même qubit se fondent en une seule :
  RY(b)·RY(a) = RY(a + b). Empiler des couches de RY seules n'ajoute donc aucune capacité.
  La RZ intercalée empêche cette fusion. Les deux propriétés sont testées
  (`test_deux_ry_successives_ne_font_qu_une_rotation`, `test_rz_intercalee_empeche_la_fusion`).
- **La position ré-injectée à chaque couche** (technique dite de *data re-uploading*,
  Pérez-Salinas et al., 2020). Un circuit qui reçoit x L fois produit des probabilités qui sont
  des séries de Fourier en x, de fréquence croissante avec L (Schuld, Sweke et Meyer, 2021) :
  plus de couches permettent de distinguer plus de positions.
- **Encodage x_t = 2πt/T plutôt que πt/T.** À budget égal (L = 1 à 4, avec et sans CNOT,
  3 départs aléatoires), 2πt/T donne 100 % de notes justes dès L = 3 pour Frère Jacques
  (πt/T : L = 4) et dès L = 4 pour Au clair de la lune (πt/T : jamais jusqu'à L = 4)
  (`experiments/encodage_position.py`). Raison : 2πt/T répartit les positions sur tout le
  cercle et les écarte au maximum, alors que πt/T les serre sur un demi-cercle.
- **Une seule porte par paramètre.** Chaque paramètre entraînable apparaît dans une seule
  rotation (RY ou RZ). La règle du décalage de paramètre
  ∂P/∂θ = ½ [P(θ + π/2) − P(θ − π/2)] est alors **exacte**, ce que vérifie
  `test_regle_du_decalage_exacte` (écart à la dérivée numérique < 10⁻⁷, pour les quatre
  variantes). C'est la base du gradient de Valentine.

### 2.2 Deux modes de calcul

- `shots=None` : probabilités exactes par le vecteur d'état (`Statevector`). Rapide et sans
  bruit : adapté à l'entraînement et aux tests.
- `shots=N` : N mesures simulées par Qiskit Aer. C'est ce que ferait une vraie machine :
  adapté à la reconstruction, avec une graine `seed` pour rendre les mesures reproductibles.

Coût mesuré (Mac de développement) : un tableau exact de 8 positions pour L = 3 prend
environ 2 ms ; un pas de gradient par décalage (24 tableaux) environ 0,05 s. Un entraînement
de quelques centaines de pas tient donc en moins d'une minute.

### 2.3 Interface

- Les arguments convenus dans le document de rôles viennent en premier, dans l'ordre ; les
  ajouts (`seed`) sont optionnels. `tests/test_interfaces.py` le garantit.
- `ansatz` est un objet `Ansatz` plutôt qu'une chaîne : il porte le nombre de positions T et
  de couches L, nécessaires pour compter les paramètres et encoder t, et il refuse les
  combinaisons invalides avec un message clair.
- `probabilities` renvoie **toutes** les chaînes de bits, même de probabilité nulle : un coût
  en logarithme ne tombe jamais sur une clé absente.
- `probability_table` renvoie le tableau (T, 2ⁿ) dont la colonne `int(bits, 2)` correspond à
  la chaîne `bits` : c'est la forme la plus directe pour calculer une entropie croisée.

### 2.4 Outils et environnement

- **Qiskit et Qiskit Aer** : bibliothèque de référence, avec un simulateur de mesures et de
  bruit (utile pour le lien avec la Team 1).
- **Qiskit fixé en 2.3.1.** Avec Qiskit 2.6.2, importer Qiskit dans un fil d'exécution qui se
  termine, puis créer un circuit dans un autre fil, fait planter Python. Streamlit exécute
  chaque passage du script dans un nouveau fil : l'application plantait au deuxième clic.
  Reproduit hors de Streamlit en 8 lignes, absent en 2.3.1 ; `tests/test_environnement.py`
  détecte le retour du défaut.
- **Un cache de circuits par fil d'exécution** : chaque session Streamlit garde ses propres
  objets Qiskit, sans partage entre fils.

## 3. Résultats

Chaque résultat est produit par un script de `experiments/`, qui écrit ses chiffres, les
versions utilisées et ses critères de vérification dans `results/<nom>.json`.

### 3.1 Étape A : un qubit

![Étape A](../figures/etape_a_probabilites.png)

- Calcul exact : écart à cos²(θ/2) nul à la précision machine, sur 61 angles.
- Mesures : 100 % des points restent dans ±3σ, σ = √(p(1 − p)/N), à 100 et à 1 000 tirs.
- θ_B = 2 arccos √0,8 = 0,9273 rad donne P(Do) = 0,8 exactement ; sur 10 000 tirs, la
  fréquence observée vaut 0,8039, dans la marge de ±0,012.

### 3.2 Intrication : la cible « 50 % Do, 50 % Fa »

![Intrication](../figures/intrication_bell.png)

Sans CNOT, l'état est un produit, donc P(01) = p₀(1)·p₁(0) ne peut pas s'annuler quand P(00)
et P(11) valent ½ (preuve dans le document de préparation). Sur une grille de 181 × 181
angles, la distance de variation totale minimale vaut 0,4173, jamais sous la borne
√2 − 1 = 0,4142. Avec RY(π/2) suivie d'une CNOT, la cible est atteinte exactement (distance
inférieure à 10⁻¹²).

### 3.3 Capacité : quelles mélodies, avec combien de paramètres ?

Question : existe-t-il des angles qui reproduisent la mélodie ? Méthode : optimiseur SciPy
L-BFGS-B sur l'entropie croisée exacte, 5 départs aléatoires, meilleur résultat retenu.

![Capacité](../figures/capacite_ansatz.png)

| Mélodie | Ansatz | Paramètres | Notes justes | P(cible) min | Marge min | Tirs conseillés | Départs à 100 % |
|---|---|---|---|---|---|---|---|
| Frère Jacques | table | 16 | 100 % | 1,000 | — | 1 | — |
| Frère Jacques | reupload L = 3, sans CNOT | 12 | 100 % | 0,357 | 0,034 | 7 965 | 5/5 |
| Frère Jacques | reupload L = 4, sans CNOT | 16 | 100 % | 0,729 | 0,604 | 22 | 5/5 |
| Frère Jacques | reupload L = 5, sans CNOT | 20 | 100 % | 0,683 | 0,436 | 44 | 5/5 |
| Frère Jacques | reupload L = 3, avec CNOT | 12 | 100 % | 0,462 | 0,188 | 187 | 5/5 |
| Frère Jacques | reupload L = 4, avec CNOT | 16 | 100 % | 0,678 | 0,489 | 34 | 5/5 |
| Frère Jacques | reupload L = 5, avec CNOT | 20 | 100 % | 0,845 | 0,713 | 18 | 5/5 |
| Au clair de la lune | table | 22 | 100 % | 1,000 | — | 1 | — |
| Au clair de la lune | reupload L = 3, sans CNOT | 12 | 64 % | 0,111 | — | — | 0/5 |
| Au clair de la lune | reupload L = 4, sans CNOT | 16 | 91 % | 0,336 | — | — | 0/5 |
| Au clair de la lune | reupload L = 5, sans CNOT | 20 | 100 % | 0,510 | 0,299 | 73 | 5/5 |
| Au clair de la lune | reupload L = 3, avec CNOT | 12 | 82 % | 0,199 | — | — | 0/5 |
| Au clair de la lune | reupload L = 4, avec CNOT | 16 | 100 % | 0,321 | 0,006 | 138 963 | 3/5 |
| Au clair de la lune | reupload L = 5, avec CNOT | 20 | 100 % | 0,672 | 0,436 | 43 | 5/5 |

Lignes L = 1 et L = 2 omises (aucune n'atteint 100 % ; détail dans `results/capacite.json`).
*P(cible) min* : probabilité de la note juste à la pire position. *Marge min* : plus petit
écart entre la note juste et la meilleure autre note. *Tirs conseillés* : 9(p₁ + p₂)/m² à la
pire position, pour un vote majoritaire juste à 3 écarts types. *Départs à 100 %* : parmi
les 5 départs aléatoires, ceux qui atteignent 100 % de notes justes.

Constats :

- **La table** reproduit les deux mélodies avec certitude (probabilité 1 à chaque note), mais
  avec 2T paramètres : 16 et 22.
- **L'ansatz à ré-injection** reproduit Frère Jacques sans erreur dès L = 3 (12 paramètres) et
  Au clair de la lune dès L = 4 avec CNOT (16 paramètres) : moins de paramètres que la
  table (16 et 22).
- **La CNOT n'aide pas toujours.** Sur Frère Jacques à L = 3, elle multiplie la marge par
  5,6 (0,188 contre 0,034) ; à L = 4, elle la réduit (0,489 contre 0,604). Sur Au clair de
  la lune, elle donne 100 % de notes justes dès L = 4 au lieu de L = 5. Pour une mélodie à
  une seule note par position, l'intrication n'est donc pas indispensable ; elle le devient
  pour les cibles corrélées (3.2).
- **Une note juste ne suffit pas : il faut une marge.** Le vote majoritaire reconstruit la
  bonne note si sa probabilité dépasse nettement celle de la note suivante. Pour une marge m,
  il faut environ N ≈ 9(p₁ + p₂)/m² tirs. Le modèle « Au clair de la lune, L = 4, CNOT » a
  toutes ses notes justes, mais une marge de 0,006 seulement : le vote à 200 tirs se trompe,
  il en faudrait environ 139 000. Avec ce nombre de tirs, le vote est juste (vérifié). À
  L = 5, la marge monte à 0,44 et 43 tirs suffisent. De même, Frère Jacques à L = 3 sans
  CNOT (marge 0,034) demande environ 8 000 tirs : le vote à 200 tirs y était juste, mais
  sans garantie. Conséquence pour l'entraînement : viser une marge, pas seulement
  l'exactitude.

## 4. Guide pour l'équipe

### Valentine (entraînement)

```python
import numpy as np
from quantum_music.circuits import Ansatz, n_params, probability_table

ansatz = Ansatz("reupload", n_positions=8, n_layers=3, entangle=True)   # point de départ conseillé
target = np.array([0, 1, 2, 0, 0, 1, 2, 0])          # indices int(bits, 2) : Do Ré Mi Do ...
w = np.random.default_rng(0).uniform(-np.pi, np.pi, n_params(2, ansatz))

rows = np.arange(target.size)

def p_target(w):                                      # P(note juste) à chaque position
    return probability_table(w, 2, ansatz)[rows, target]   # exact ; shots=N pour des mesures

def loss(w):                                          # entropie croisée moyenne
    return -np.mean(np.log(p_target(w) + 1e-12))

def gradient(w):                                      # décalage de paramètre + dérivée en chaîne
    p, g = p_target(w), np.zeros_like(w)
    for k in range(w.size):
        e = np.zeros_like(w)
        e[k] = np.pi / 2
        dp = (p_target(w + e) - p_target(w - e)) / 2  # exact : ∂p/∂w_k
        g[k] = -np.mean(dp / (p + 1e-12))
    return g
```

La règle du décalage donne la dérivée exacte des **probabilités** ; la dérivée en chaîne
donne celle du coût : ∂L/∂w = −(1/T) Σₜ (1/pₜ) ∂pₜ/∂w. Cet exemple est vérifié par
`test_gradient_de_l_entropie_croisee_du_guide` (écart aux différences finies < 10⁻⁷).
Conseils tirés de la section 3.3 : plusieurs départs aléatoires, L ≥ 3, et un critère
d'arrêt sur la marge plutôt que sur la seule exactitude.

### Thomas (reconstruction et audio)

- `sample(w, t, 2, ansatz, shots, seed)` renvoie la suite ordonnée des mesures, par exemple
  `['01', '00', '01']`, dans l'ordre de Qiskit (qubit 0 à droite) : `'01'` est Ré.
- Le vote majoritaire se fait position par position ; le nombre de tirs dépend de la marge
  (section 3.3).

### Eva (validation)

- `tests/test_circuits.py` compare déjà le circuit à : la règle de Born, l'angle de l'étape B,
  la formule des états produits, l'état de Bell, la borne √2 − 1. Ajoutez-y vos valeurs de
  référence.
- La borne √2 − 1 est trouvée numériquement ; sa démonstration analytique reste à écrire.

## 5. Limites et suite

- Résultats en simulation sans bruit ; le bruit (modèles de la Team 1) et une vraie machine
  restent à essayer.
- Deux mélodies, 2 qubits, 5 départs aléatoires : à élargir (3 qubits pour 8 notes, mélodies
  plus longues) pour tracer le nombre de paramètres nécessaire selon la longueur.
- Comparaison avec un modèle classique de même nombre de paramètres : à faire, pour situer
  honnêtement le résultat (aucun avantage quantique n'est revendiqué).
- Application : onglets entraînement et audio en attente des modules de Valentine et Thomas.

## Bibliographie

- Benedetti M. et al. (2019). *A generative modeling approach for benchmarking and training
  shallow quantum circuits.* npj Quantum Information 5, 45.
- Pérez-Salinas A. et al. (2020). *Data re-uploading for a universal quantum classifier.*
  Quantum 4, 226.
- Schuld M., Sweke R., Meyer J. J. (2021). *Effect of data encoding on the expressive power
  of variational quantum machine-learning models.* Physical Review A 103, 032430.
- Mitarai K. et al. (2018). *Quantum circuit learning.* Physical Review A 98, 032309
  (règle du décalage de paramètre).
- Documentation Qiskit 2.3 : https://quantum.cloud.ibm.com/docs

*Code et rapport préparés avec l'aide d'un assistant d'IA (Claude) ; chaque résultat est
vérifié par un test ou un script reproductible.*
