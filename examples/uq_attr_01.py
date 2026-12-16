"""Run from the repository root with python -m examples.uq_attr_01."""

import json
from fractions import Fraction as F
from pathlib import Path
from pprint import pprint

from src.sciuq.decision import decision
from src.sciuq.discrete import Record, Sample, conditional, paired, paths, two_groups


INPUTS = ((-1, F(1, 4)), (0, F(1, 2)), (1, F(1, 4)))
WEIGHTS = (F(1, 2), F(9, 10))
D = dict(weights=WEIGHTS, prior=F(1, 2), likelihood=WEIGHTS,
         losses=(0, 1, F(3, 10)), cost=F(1, 50))


def records():
    """Use inventory definitions; the law is separately stipulated in benchmark §1."""
    path = Path(__file__).resolve().parents[1] / "benchmarks" / "study.example.json"
    study = json.loads(path.read_text(encoding="utf-8"))
    offsets = {"A1": 0, "A2": 0, "B2": 4, "A3": 1}
    result = {}
    for meta in study["records"]:
        name = meta["id"]
        samples = ()
        if name in offsets:
            inputs = ((0, None),) if name == "A1" else INPUTS
            samples = tuple(
                Sample(f"{name}:{x}", x, mass, (10 + 2*x + x*x + offsets[name],),
                       pair_key=f"X:{x}" if mass is not None else None)
                for x, mass in inputs
            )
        result[name] = Record(
            name, meta["model"], meta["condition"], meta["response"], meta["unit"],
            meta["support"], meta["design"], meta["shape"],
            "Y" if name in offsets else meta["response"], "fixed",
            study["study_id"] + "; benchmarks/README.md §§1–3", samples,
            coordinates=("t1", "t2") if name == "T1" else (),
        )
    return result


def simulated(name, values):
    """Separate equal-mass path experiments; neither T1 nor F1 supplies data."""
    mass = F(1, len(values))
    samples = tuple(Sample(f"{name}:{i}", i, mass, row) for i, row in enumerate(values))
    return Record(name, "synthetic-v1", name, "path", "1", "two discrete times",
                  "ensemble", "series", "path", "fixed", "benchmarks/README.md §3",
                  samples, ("t1", "t2"))


def run():
    r = records()
    a, b = r["A2"], r["B2"]
    peak = simulated("P1", ((0, 2), (2, 0)))
    cover = simulated("P2", ((2, 0), (0, 2)) + ((0, 0),) * 8)
    return {
        "Q1": conditional("Q1", r["A1"]),
        "Q2/Q3": two_groups("Q2/Q3", a, b),
        "Q2 scenarios": [two_groups("Q2", a, b, w=w) for w in WEIGHTS],
        "Q4": paired("Q4", a, r["A3"]),
        "D": decision("D", a, b, **D),
        "P1": paths("P1", peak, target="simulation"),
        "P2": paths("P2", cover, target="simulation", band=((0, 1), (0, 1))),
        "Q5": paths("Q5", r["T1"], target="observation"),
        "Q6": paths("Q6", r["F1"], target="physical"),
    }


if __name__ == "__main__":
    pprint(run(), sort_dicts=False)
