"""Vérifie les circuits de Léandre contre la théorie (fiche d'équations d'Eva).

Chaque test correspond à une affirmation du rapport report/circuits.md.
"""

import numpy as np
import pytest
from qiskit.circuit.library import RYGate, RZGate
from qiskit.quantum_info import Operator

from quantum_music.circuits import (
    Ansatz,
    build_circuit,
    n_params,
    probabilities,
    probability_table,
    sample,
)

ONE_QUBIT = Ansatz("table", n_positions=1)
RNG = np.random.default_rng(2026)


# --- Étape A : un qubit -------------------------------------------------------------


@pytest.mark.parametrize("theta", np.linspace(-2 * np.pi, 2 * np.pi, 41))
def test_regle_de_born_un_qubit(theta):
    p = probabilities([theta], 0, 1, ONE_QUBIT)
    assert p["0"] == pytest.approx(np.cos(theta / 2) ** 2, abs=1e-12)
    assert p["1"] == pytest.approx(np.sin(theta / 2) ** 2, abs=1e-12)


@pytest.mark.parametrize("sign", [1, -1])
def test_etape_b_angle_theorique(sign):
    theta = sign * 2 * np.arccos(np.sqrt(0.8))
    assert theta == pytest.approx(sign * 0.9273, abs=1e-4)
    assert probabilities([theta], 0, 1, ONE_QUBIT)["0"] == pytest.approx(0.8, abs=1e-12)


def test_frequences_mesurees_dans_la_marge_statistique():
    theta, shots = 2 * np.arccos(np.sqrt(0.8)), 4000
    freq = probabilities([theta], 0, 1, ONE_QUBIT, shots=shots, seed=7)["0"]
    sigma = np.sqrt(0.8 * 0.2 / shots)
    assert abs(freq - 0.8) < 4 * sigma


def test_graine_rend_les_mesures_reproductibles():
    a = sample([1.0], 0, 1, ONE_QUBIT, shots=50, seed=3)
    b = sample([1.0], 0, 1, ONE_QUBIT, shots=50, seed=3)
    assert a == b


def test_sample_format_des_mesures():
    bits = sample([np.pi], 0, 1, ONE_QUBIT, shots=20, seed=0)
    assert bits == ["1"] * 20
    two = sample([0.3, 2.0], 0, 2, Ansatz("table", 1), shots=30, seed=0)
    assert len(two) == 30 and all(len(b) == 2 and set(b) <= {"0", "1"} for b in two)


# --- Deux qubits : états produits et intrication -------------------------------------


def test_toutes_les_chaines_sont_presentes_et_somment_a_un():
    p = probabilities([0.0, 0.0], 0, 2, Ansatz("table", 1))
    assert set(p) == {"00", "01", "10", "11"}
    assert sum(p.values()) == pytest.approx(1.0)
    assert p == pytest.approx({"00": 1.0, "01": 0.0, "10": 0.0, "11": 0.0})


@pytest.mark.parametrize("repeat", range(5))
def test_formule_etat_produit(repeat):
    a, b = RNG.uniform(-np.pi, np.pi, 2)  # a sur le qubit 0, b sur le qubit 1
    p = probabilities([a, b], 0, 2, Ansatz("table", 1))
    p0 = {"0": np.cos(a / 2) ** 2, "1": np.sin(a / 2) ** 2}
    p1 = {"0": np.cos(b / 2) ** 2, "1": np.sin(b / 2) ** 2}
    for bits, value in p.items():  # bits = b1 b0 (qubit 0 à droite)
        assert value == pytest.approx(p1[bits[0]] * p0[bits[1]], abs=1e-12)


def test_table_reproduit_frere_jacques_avec_les_angles_analytiques():
    melody = ["00", "01", "10", "00"]  # Do, Ré, Mi, Do
    angles = []
    for bits in melody:  # qubit q vaut 1 si son angle est π
        angles += [np.pi * int(bits[1]), np.pi * int(bits[0])]
    table = probability_table(angles, 2, Ansatz("table", 4))
    for t, bits in enumerate(melody):
        assert table[t, int(bits, 2)] == pytest.approx(1.0, abs=1e-12)


def test_cnot_produit_l_etat_de_bell():
    p = probabilities([np.pi / 2, 0.0], 0, 2, Ansatz("table", 1, entangle=True))
    assert p == pytest.approx({"00": 0.5, "01": 0.0, "10": 0.0, "11": 0.5}, abs=1e-12)


def test_sans_cnot_la_cible_de_bell_reste_hors_d_atteinte():
    bell = np.array([0.5, 0.0, 0.0, 0.5])
    grid = np.linspace(0, 2 * np.pi, 37)
    best = min(
        0.5 * np.abs(probability_table([a, b], 2, Ansatz("table", 1))[0] - bell).sum()
        for a in grid
        for b in grid
    )
    # Minimum théorique sur tous les états produits : √2 − 1 ≈ 0,414 (report/circuits.md).
    assert best >= np.sqrt(2) - 1 - 1e-9
    assert best == pytest.approx(np.sqrt(2) - 1, abs=0.01)


# --- Choix de l'ansatz reupload ------------------------------------------------------


def test_deux_ry_successives_ne_font_qu_une_rotation():
    a, b = 0.7, -1.9
    both = Operator(RYGate(b)) @ Operator(RYGate(a))
    assert both.equiv(Operator(RYGate(a + b)))


def test_rz_intercalee_empeche_la_fusion():
    a, b, c = 0.7, -1.9, 1.1
    with_rz = Operator(RYGate(b)) @ Operator(RZGate(c)) @ Operator(RYGate(a))
    assert not with_rz.equiv(Operator(RYGate(a + b)))


@pytest.mark.parametrize(
    "ansatz, n_qubits, expected",
    [
        (Ansatz("table", 8), 2, 16),
        (Ansatz("reupload", 8, n_layers=3), 2, 12),
        (Ansatz("reupload", 8, n_layers=3, entangle=True), 3, 18),
    ],
)
def test_nombre_de_parametres(ansatz, n_qubits, expected):
    assert n_params(n_qubits, ansatz) == expected
    circuit = build_circuit(np.zeros(expected), 0, n_qubits, ansatz)
    assert circuit.num_parameters == 0


def test_reupload_depend_de_la_position():
    a = Ansatz("reupload", 4, n_layers=2, entangle=True)
    w = RNG.uniform(-np.pi, np.pi, n_params(2, a))
    table = probability_table(w, 2, a)
    assert table.shape == (4, 4)
    assert np.allclose(table.sum(axis=1), 1.0)
    assert not np.allclose(table[0], table[1])


def test_tableau_coherent_avec_probabilities():
    a = Ansatz("reupload", 3, n_layers=2, entangle=True)
    w = RNG.uniform(-np.pi, np.pi, n_params(2, a))
    table = probability_table(w, 2, a)
    for t in range(3):
        p = probabilities(w, t, 2, a)
        assert [p[format(i, "02b")] for i in range(4)] == pytest.approx(table[t].tolist())


# --- Ce sur quoi s'appuie l'entraînement de Valentine ---------------------------------


@pytest.mark.parametrize(
    "ansatz",
    [
        Ansatz("table", 3),
        Ansatz("table", 3, entangle=True),
        Ansatz("reupload", 4, n_layers=2),
        Ansatz("reupload", 4, n_layers=2, entangle=True),
    ],
    ids=["table", "table+cnot", "reupload", "reupload+cnot"],
)
def test_regle_du_decalage_exacte(ansatz):
    w = RNG.uniform(-np.pi, np.pi, n_params(2, ansatz))
    shift, h = np.pi / 2, 1e-5
    for k in range(w.size):
        e = np.zeros_like(w)
        e[k] = 1.0
        rule = 0.5 * (probability_table(w + shift * e, 2, ansatz)
                      - probability_table(w - shift * e, 2, ansatz))
        finite = (probability_table(w + h * e, 2, ansatz)
                  - probability_table(w - h * e, 2, ansatz)) / (2 * h)
        assert np.allclose(rule, finite, atol=1e-7)


# --- Erreurs d'utilisation -----------------------------------------------------------


def test_erreurs_explicites():
    with pytest.raises(ValueError, match="paramètres attendus"):
        probabilities([0.1, 0.2], 0, 1, ONE_QUBIT)
    with pytest.raises(ValueError, match="hors de"):
        probabilities([0.1], 1, 1, ONE_QUBIT)
    with pytest.raises(ValueError, match="inconnue"):
        Ansatz("autre", 4)
    with pytest.raises(ValueError, match="une couche"):
        Ansatz("table", 4, n_layers=2)
    with pytest.raises(ValueError, match="shots"):
        probabilities([0.1], 0, 1, ONE_QUBIT, shots=0)


# --- Utilisation depuis plusieurs fils (cas de Streamlit) ----------------------------


def test_utilisable_depuis_un_autre_fil():
    import threading

    a = Ansatz("reupload", 4, n_layers=2, entangle=True)
    w = np.zeros(n_params(2, a))
    expected = probability_table(w, 2, a)  # remplit le cache du fil principal
    results = {}

    def worker():
        results["exact"] = probability_table(w, 2, a)
        results["tirs"] = probabilities(w, 0, 2, a, shots=10, seed=0)

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    assert np.allclose(results["exact"], expected)
    assert sum(results["tirs"].values()) == pytest.approx(1.0)


def test_gradient_de_l_entropie_croisee_du_guide():
    """L'exemple de report/circuits.md (section 4, Valentine) donne le bon gradient du coût."""
    ansatz = Ansatz("reupload", n_positions=8, n_layers=3, entangle=True)
    target = np.array([0, 1, 2, 0, 0, 1, 2, 0])
    rows = np.arange(target.size)
    w = np.random.default_rng(0).uniform(-np.pi, np.pi, n_params(2, ansatz))

    def p_target(w):
        return probability_table(w, 2, ansatz)[rows, target]

    def loss(w):
        return -np.mean(np.log(p_target(w) + 1e-12))

    p, grad = p_target(w), np.zeros_like(w)
    for k in range(w.size):
        e = np.zeros_like(w)
        e[k] = np.pi / 2
        grad[k] = -np.mean((p_target(w + e) - p_target(w - e)) / 2 / (p + 1e-12))

    h = 1e-6
    numeric = [(loss(w + h * np.eye(w.size)[k]) - loss(w - h * np.eye(w.size)[k])) / (2 * h)
               for k in range(w.size)]
    np.testing.assert_allclose(grad, numeric, atol=1e-7)
