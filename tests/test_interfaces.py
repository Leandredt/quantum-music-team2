"""Protège l'interface commune : noms des fonctions et de leurs arguments.

Les arguments convenus viennent en premier, dans l'ordre. Un argument ajouté ensuite
doit avoir une valeur par défaut, pour ne casser aucun appel existant.
Si ce test échoue, prévenez l'équipe avant de changer une signature.
"""

import inspect

import pytest

from quantum_music import audio, circuits, encoding, reconstruct, training

INTERFACE = [
    (encoding, "melody_to_bits", ["notes", "n_qubits"]),
    (encoding, "bits_to_melody", ["bits"]),
    (circuits, "build_circuit", ["params", "t", "n_qubits", "ansatz"]),
    (circuits, "probabilities", ["params", "t", "n_qubits", "ansatz", "shots"]),
    (circuits, "sample", ["params", "t", "n_qubits", "ansatz", "shots"]),
    (training, "train", ["target_bits", "n_qubits", "ansatz", "optimizer", "shots"]),
    (reconstruct, "reconstruct", ["params", "n_positions", "n_qubits", "ansatz", "shots"]),
    (reconstruct, "note_accuracy", ["target", "reconstructed"]),
    (audio, "synthesize", ["notes", "note_duration"]),
    (audio, "save_wav", ["signal", "path"]),
]


@pytest.mark.parametrize(
    ("module", "name", "args"), INTERFACE, ids=[f"{m.__name__}.{n}" for m, n, _ in INTERFACE]
)
def test_signature(module, name, args):
    params = list(inspect.signature(getattr(module, name)).parameters.values())
    assert [p.name for p in params[: len(args)]] == args
    assert all(p.default is not inspect.Parameter.empty for p in params[len(args) :])
