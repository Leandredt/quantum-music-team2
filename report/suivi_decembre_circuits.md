# Rapport de suivi — section « Circuits quantiques » (réunion de décembre 2026)

*Contribution de Léandre au rapport commun de l'équipe (3 à 5 pages). Détails techniques :
`report/circuits.md` ; preuves : `report/verification.md`.*

## Travail réalisé

- Dépôt commun : structure du code, environnement figé, tests automatiques et intégration
  continue ; chaque membre a son module et son interface.
- Module des circuits (`src/quantum_music/circuits.py`) : deux familles d'ansatz, calcul
  exact et mesures simulées ; c'est la base de l'entraînement (Valentine) et de la
  reconstruction (Thomas).
- Étape A terminée et vérifiée (notebook et script).
- Application web, version 1 : étape A interactive, explorateur de circuits, démonstration
  de l'intrication, reconstruction d'une mélodie.

## Équations

$$R_Y(\theta)\,|0\rangle = \cos\tfrac{\theta}{2}\,|0\rangle + \sin\tfrac{\theta}{2}\,|1\rangle,
\qquad P(\text{Do}) = \cos^2\tfrac{\theta}{2},
\qquad \theta_B = 2\arccos\sqrt{0{,}8} \approx 0{,}927~\text{rad}$$

Couche de l'ansatz à ré-injection, sur chaque qubit, avec $x_t = 2\pi t/T$ :
$R_Y(\alpha)\,R_Z(\beta)\,R_Y(x_t)$, puis une chaîne de CNOT.

Gradient exact par décalage de paramètre :
$\dfrac{\partial P}{\partial w} = \tfrac12\left[P(w + \tfrac{\pi}{2}) - P(w - \tfrac{\pi}{2})\right]$.

## Tests d'initiative

1. **L'intrication est-elle nécessaire ?** Cible « 50 % Do, 50 % Fa ». Sans CNOT, la
   distance minimale vaut 0,417 sur 32 761 réglages (borne théorique √2 − 1 ≈ 0,414) ;
   avec une CNOT, elle vaut 0.
2. **Comment encoder la position ?** 2πt/T atteint 100 % de notes justes avec moins de
   couches que πt/T (L = 3 contre 4 sur Frère Jacques ; L = 4 contre « jamais jusqu'à 4 »
   sur Au clair de la lune).
3. **Combien de paramètres pour une mélodie ?** Frère Jacques (8 notes) : 12 paramètres
   partagés au lieu de 16 pour une table ; Au clair de la lune (11 notes) : 16 au lieu de 22.
4. **Combien de mesures pour reconstruire ?** Une note juste ne suffit pas : il faut une
   marge m entre la note cible et sa rivale, et environ 9(p₁ + p₂)/m² tirs. Un modèle à
   100 % de notes justes mais de marge 0,006 a demandé environ 139 000 tirs par note ; à
   L = 5, quelques dizaines suffisent.

## Figures

- `figures/etape_a_probabilites.png` : théorie, calcul exact et mesures simulées.
- `figures/intrication_bell.png` : distance à la cible sans CNOT, selon les deux angles.
- `figures/capacite_ansatz.png` : probabilité de la note la moins bien apprise selon L.
- `figures/circuit_reupload.png` : schéma de l'ansatz.

## Difficulté rencontrée

Qiskit 2.6.2 fait planter Python quand on l'utilise depuis plusieurs fils d'exécution,
ce que fait Streamlit. Défaut isolé en 8 lignes, contourné en fixant Qiskit 2.3.1, et
protégé par un test.

## Prochaines étapes

- Brancher l'entraînement de Valentine sur l'ansatz ; viser une marge, pas seulement
  l'exactitude.
- Passer à 3 qubits (8 notes) et à des mélodies plus longues ; comparer à un modèle
  classique de même taille.
- Essayer le bruit (modèles de la Team 1), puis une vraie machine.
- Intégrer l'audio de Thomas dans l'application.

## Bibliographie

- Pérez-Salinas A. et al. (2020). *Data re-uploading for a universal quantum classifier.*
  Quantum 4, 226.
- Schuld M., Sweke R., Meyer J. J. (2021). *Effect of data encoding on the expressive power
  of variational quantum machine-learning models.* Physical Review A 103, 032430.
- Mitarai K. et al. (2018). *Quantum circuit learning.* Physical Review A 98, 032309.
- Benedetti M. et al. (2019). *A generative modeling approach for benchmarking and training
  shallow quantum circuits.* npj Quantum Information 5, 45.

*Préparé avec l'aide d'un assistant d'IA (Claude) ; chaque chiffre provient d'un test ou
d'un script reproductible du dépôt.*
