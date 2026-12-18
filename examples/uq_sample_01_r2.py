"""One authorized §5 run only; from repository root, -m examples.uq_sample_01_r2.

An exclusive output directory prevents accidental replay/overwrite. No import-time
experiment. Read the manifest before the ledgers: every planned key not started
is unexecuted; an interrupted start without a finish must be investigated.
"""

from collections import Counter
from dataclasses import asdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

from src.sciuq import sample as u


DEST = Path(__file__).with_name("UQ-SAMPLE-01-r2-dev01")


def digits(x):
    # Exact decimal serialization even for (1987/2000)**1600; no interpreter
    # security setting changes. Each int-to-string conversion is small.
    if x < 0:
        return "-"+digits(-x)
    if x.bit_length() < 1600:
        return str(x)
    a, b = divmod(x, 10**400)
    return digits(a)+str(b).zfill(400)


def encode(x):
    if isinstance(x, Fraction):
        return digits(x.numerator)+"/"+digits(x.denominator)
    raise TypeError(type(x).__name__)


def line(fp, data):
    fp.write(json.dumps(data, default=encode, separators=(",", ":"))+"\n")
    fp.flush()


def pack(items):
    """Lossless relative to manifest defaults: OK, empty reason and flags."""
    return {k: v.value if v.status == u.OK and not v.flags else
            [v.value, v.status, v.reason, v.flags] for k, v in items.items()}


def plan_record(i, j):
    p = u.cell(i, j)
    return dict(i=i, j=j, plan=asdict(p), model=p.model,
                groups={g: u.SUPPORT[g] for g in p.groups},
                independent_units=p.n//2 if p.design == "C" else p.n,
                seeds=[u.seed_for(i, j, r) for r in range(100)])


def run_cell(entry, starts, batches, cells):
    i, j = entry["i"], entry["j"]
    p = u.cell(i, j)
    laws = u.targets(p)
    details, flags = {}, Counter()
    completed = failed = units = 0
    for r, seed in enumerate(entry["seeds"]):
        batch_id = dict(i=i, j=j, r=r, seed=seed)
        line(starts, batch_id)
        counts = Counter(dict.fromkeys(p.groups, 0))
        result = dict(**batch_id, planned=p.n, counts=counts)

        def count(row):
            counts[row.group] += 1

        try:
            batch = u.generate(p, seed, r, progress=count)
            if isinstance(batch, u.Item):
                raise ValueError((batch.status, batch.reason))
            summary = u.summarize(batch)
            result.update(items=pack(summary.items), failures=summary.failures)
            if summary.counts != counts or counts.total() != p.n:
                raise ArithmeticError("counts")
            metrics = u.compare(summary, laws)
            result["H"] = pack(metrics)
            result["units"] = summary["batch.units"].value
            if result["units"] != entry["independent_units"]:
                raise ArithmeticError("independent units")
            units += result["units"]
            for key, item in metrics.items():
                flags.update(key+":"+flag for flag in item.flags)
            details[r] = metrics
            result["state"] = "COMPLETE" if all(
                t.status == u.OK for t in (*metrics.values(), *summary.items.values())
            ) else "PARTIAL"
        except Exception as exc:
            details[r] = result["failure"] = f"{type(exc).__name__}: {exc}"
            result["state"] = "FAILED"
        result["completed"] = counts.total()
        # If generation stopped, one attempted failure, remainder unexecuted;
        # estimator failures after generation do not erase completed evaluations.
        result["failed"] = int(result["completed"] < p.n and result["state"] == "FAILED")
        result["unexecuted"] = p.n-result["completed"]-result["failed"]
        completed += result["completed"]
        failed += result["failed"]
        line(batches, result)
    stats = u.repeat(p, details)
    ledger = dict(i=i, j=j, planned=100*p.n, completed=completed, failed=failed,
                  unexecuted=100*p.n-completed-failed, units=units,
                  batches_planned=stats.planned, batches_completed=stats.completed,
                  batches_failed=stats.failed, batches_unexecuted=stats.unexecuted,
                  min_available=min(stats.available.values()),
                  negative_corrections=flags["pop.V:NEGATIVE_CORRECTION"],
                  single_group_draws=flags["pop.Y:SINGLE_GROUP_DRAW"])
    line(cells, dict(**ledger, available=stats.available, flags=flags,
                     continuous=pack(laws.continuous), grid=pack(laws.grid),
                     decomposition=pack(laws.decomposition), H=pack(stats.items)))
    scope = p.condition or "pop"
    highlights = {k: encode(a.value) if type(a.value) is Fraction else a.value
                  for k, a in stats.items.items() if k in ("D.mean.Y", "D.mean.W.Y") or (
                      k.startswith(scope+".") and k[len(scope)+1:] in (
                          "mean.Y", "mean.V", "mean.J2", "mean.zero.J1", "mean.zero.J2",
                          "mean.continuous.square.J2", "mcse2.J2"))}
    print(i, j, completed, stats.failed, stats.unexecuted, ledger["min_available"],
          highlights, flush=True)
    return ledger


def main():
    if sys.version_info[:2] != (3, 13):
        raise RuntimeError("requires Python 3.13")
    state = random.getstate()
    plans = [plan_record(i, j) for i in range(11) for j in range(3)]
    if (len({s for e in plans for s in e["seeds"]}) != 3300 or
            sum(e["plan"]["n"]*len(e["seeds"]) for e in plans) != 2310000):
        raise ArithmeticError("budget")
    DEST.mkdir(exist_ok=False)
    manifest = dict(task=DEST.name, python=sys.version, platform=sys.platform,
                    implementation=sys.implementation.name, stream="random.Random(seed) §5",
                    sha256={p.name: sha256(p.read_bytes()).hexdigest()
                            for p in (Path(__file__), Path(u.__file__))},
                    item="scope.metric: int or reduced n/d (OK); else [value,status,reason,flags]",
                    target="simulation", unit="1", plans=plans)
    with (DEST/"manifest.json").open("x", encoding="utf-8") as fp:
        json.dump(manifest, fp, default=encode, indent=2)
    print(sys.version, sys.platform, manifest["sha256"], flush=True)
    print("i j completed failed_batches unexecuted_batches min_available highlights", flush=True)
    with ((DEST/"starts.jsonl").open("x", encoding="utf-8") as starts,
          (DEST/"batches.jsonl").open("x", encoding="utf-8") as batches,
          (DEST/"cells.jsonl").open("x", encoding="utf-8") as cells):
        ledgers = [run_cell(e, starts, batches, cells) for e in plans]
    totals = {k: sum(d[k] for d in ledgers) for k in ledgers[0]
              if k not in ("i", "j", "min_available")}
    totals.update(cells=len(ledgers), min_available=min(d["min_available"] for d in ledgers),
                  global_random_unchanged=state == random.getstate())
    with (DEST/"ledger.json").open("x", encoding="utf-8") as fp:
        json.dump(dict(total=totals, cells=ledgers), fp, indent=2)
    print(totals)
    if not (totals["completed"] == 2310000 and totals["batches_completed"] == 3300
            and totals["min_available"] == 100 and totals["global_random_unchanged"]):
        raise SystemExit("incomplete evidence; do not retry")


if __name__ == "__main__":
    main()
