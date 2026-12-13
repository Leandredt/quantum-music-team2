"""Application web Quantum Music, Team 2.

Responsable : Léandre. Lancement : streamlit run app/streamlit_app.py
Les onglets qui dépendent de modules encore vides (entraînement de Valentine, audio et
encodage de Thomas) l'indiquent et fonctionnent dès que ces modules sont remplis.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from quantum_music import audio, encoding
from quantum_music.circuits import (
    Ansatz,
    build_circuit,
    n_params,
    probabilities,
    probability_table,
    sample,
    symbolic_circuit,
)

ROOT = Path(__file__).resolve().parents[1]
FALLBACK_NAMES = {"00": "Do", "01": "Ré", "10": "Mi", "11": "Fa", "0": "Do", "1": "Ré"}


def note_names(bits: list[str]) -> list[str]:
    """Noms des notes : module de Thomas s'il est prêt, sinon table d'affichage provisoire."""
    try:
        return encoding.bits_to_melody(bits)
    except NotImplementedError:
        return [FALLBACK_NAMES.get(b, b) for b in bits]


def labels(n_qubits: int) -> list[str]:
    return [format(i, f"0{n_qubits}b") for i in range(2**n_qubits)]


st.set_page_config(page_title="Quantum Music — Team 2", layout="wide")
st.title("Quantum Music — Team 2")
st.write("Mélodie cible → circuit quantique entraîné → mélodie reconstruite.")

tab_a, tab_circuits, tab_bell, tab_melody = st.tabs(
    ["Étape A — un qubit", "Circuits", "Intrication", "Mélodie"]
)

# --- Étape A ------------------------------------------------------------------------
with tab_a:
    st.markdown("Une porte RY d'angle θ, puis une mesure : **P(Do) = cos²(θ/2)**.")
    left, right = st.columns(2)
    theta = left.slider("Angle θ (rad)", 0.0, float(2 * np.pi), 0.927, 0.001)
    shots = right.select_slider("Nombre de tirs", [10, 100, 1000, 10000], value=1000)
    one = Ansatz("table", 1)
    exact = probabilities([theta], 0, 1, one)
    measured = probabilities([theta], 0, 1, one, shots=shots, seed=0)
    sigma = np.sqrt(exact["0"] * exact["1"] / shots)
    c1, c2, c3 = st.columns(3)
    c1.metric("P(Do) théorique", f"{exact['0']:.3f}")
    c2.metric(f"Fréquence de Do ({shots} tirs)", f"{measured['0']:.3f}",
              f"{measured['0'] - exact['0']:+.3f}", delta_color="off")
    c3.metric("Écart type attendu σ", f"{sigma:.3f}")
    st.bar_chart(pd.DataFrame({"théorie": [exact["0"], exact["1"]],
                               "mesuré": [measured["0"], measured["1"]]},
                              index=["Do (0)", "Ré (1)"]), stack=False)
    st.write("16 mesures successives :", " ".join(note_names(sample([theta], 0, 1, one, 16, seed=1))))
    st.code(str(build_circuit([theta], 0, 1, one).measure_all(inplace=False).draw("text")))

# --- Explorateur de circuits ----------------------------------------------------------
with tab_circuits:
    cols = st.columns(5)
    kind = cols[0].radio("Ansatz", ["reupload", "table"])
    n_qubits = cols[1].number_input("Qubits", 1, 3, 2)
    n_positions = cols[2].number_input("Positions T", 1, 16, 8)
    n_layers = cols[3].number_input("Couches L", 1, 5, 2, disabled=kind == "table")
    entangle = cols[4].checkbox("CNOT", value=True)
    ansatz = Ansatz(kind, int(n_positions), 1 if kind == "table" else int(n_layers), entangle)
    seed = st.number_input("Graine des angles aléatoires", 0, 10_000, 0)
    params = np.random.default_rng(int(seed)).uniform(-np.pi, np.pi, n_params(n_qubits, ansatz))
    st.caption(f"{n_params(n_qubits, ansatz)} paramètres entraînables. Angles tirés au hasard : "
               "c'est l'entraînement qui les règle.")
    fig = symbolic_circuit(n_qubits, ansatz).draw("mpl", style="bw", fold=-1)
    st.pyplot(fig)
    plt.close(fig)
    table = probability_table(params, n_qubits, ansatz)
    st.write("Probabilité de chaque résultat (colonnes) à chaque position t (lignes) :")
    st.dataframe(pd.DataFrame(table, columns=labels(n_qubits)).style.format("{:.3f}")
                 .background_gradient(cmap="Blues", vmin=0, vmax=1))


# --- Intrication ------------------------------------------------------------------------
@st.cache_data
def best_product_distance() -> tuple[float, list[float]]:
    bell = np.array([0.5, 0, 0, 0.5])
    grid = np.linspace(0, 2 * np.pi, 73)
    best = min(((0.5 * np.abs(probability_table([a, b], 2, Ansatz("table", 1))[0] - bell).sum(),
                 [a, b]) for a in grid for b in grid), key=lambda item: item[0])
    return float(best[0]), [float(v) for v in best[1]]


with tab_bell:
    st.markdown("Cible : **50 % Do (00), 50 % Fa (11), jamais Ré ni Mi**. Sans intrication, "
                "c'est impossible : la meilleure distance est √2 − 1 ≈ 0,414.")
    distance, angles = best_product_distance()
    product = probability_table(angles, 2, Ansatz("table", 1))[0]
    bell = probability_table([np.pi / 2, 0.0], 2, Ansatz("table", 1, entangle=True))[0]
    st.bar_chart(pd.DataFrame({"cible": [0.5, 0, 0, 0.5], "meilleur état sans CNOT": product,
                               "RY(π/2) puis CNOT": bell}, index=["00 Do", "01 Ré", "10 Mi", "11 Fa"]),
                 stack=False)
    shown = f"{distance:.3f}".replace(".", ",")
    st.write(f"Distance minimale trouvée sans CNOT (grille de 5°) : **{shown}** ; avec CNOT : **0**.")

# --- Mélodie ----------------------------------------------------------------------------
with tab_melody:
    path = ROOT / "results" / "capacite.json"
    if not path.exists():
        st.info("Lancez experiments/capacite.py pour obtenir des modèles entraînés.")
    else:
        data = json.loads(path.read_text(encoding="utf-8"))
        name = st.selectbox("Mélodie", list(data["resultats"]))
        models = [r for r in data["resultats"][name]["reupload"] if "parametres_optimaux" in r]
        choice = st.selectbox("Modèle (100 % des notes justes)", models,
                              format_func=lambda r: f"L = {r['couches']}, "
                              f"{'avec' if r['cnot'] else 'sans'} CNOT, {r['parametres']} paramètres")
        target = data["melodies"][name]
        model = Ansatz("reupload", len(target), choice["couches"], choice["cnot"])
        shots_m = st.select_slider("Tirs par position", [1, 5, 25, 100, 500], value=100)
        if "marge_min" in choice:
            margin = f"{choice['marge_min']:.3f}".replace(".", ",")
            st.caption(f"Marge minimale entre la note cible et sa rivale : {margin} ; environ "
                       f"{choice['tirs_conseilles']} tirs par position pour un vote sûr.")
        voted = []
        for t in range(model.n_positions):
            bits = sample(choice["parametres_optimaux"], t, 2, model, shots_m, seed=t)
            values, counts = np.unique(bits, return_counts=True)
            voted.append(str(values[counts.argmax()]))
        rebuilt = note_names(voted)
        score = np.mean([a == b for a, b in zip(rebuilt, target)])
        st.write("Cible :", " ".join(target))
        st.write("Reconstruite :", " ".join(rebuilt), f"— **{score * 100:.0f} %** de notes justes")
        st.dataframe(pd.DataFrame(probability_table(choice["parametres_optimaux"], 2, model),
                                  columns=["00 Do", "01 Ré", "10 Mi", "11 Fa"])
                     .style.format("{:.2f}").background_gradient(cmap="Blues", vmin=0, vmax=1))
        try:
            st.audio(audio.synthesize(rebuilt), sample_rate=44_100)
        except NotImplementedError:
            st.info("Écoute : en attente du module audio de Thomas (src/quantum_music/audio.py).")
        st.caption("Modèles issus de experiments/capacite.py (vérification de capacité). "
                   "L'entraînement complet est la partie de Valentine (src/quantum_music/training.py).")
