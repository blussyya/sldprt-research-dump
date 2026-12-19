"""Compare the frozen grid predictor with separate display measurements."""
from collections import Counter
from pathlib import Path
import json
import lzma
import math
import sys


def report(predictions, grid_measures, independent, sphere_measures, cone_bands):
    predicted = json.loads(predictions.read_text())["rows"]
    prior = json.loads(grid_measures.read_text())["sources"]
    sphere = json.loads(independent.read_text())["holdout"]
    actual = {r["file"]: r["observed"] for r in prior}
    old_spheres = {r[0]:r[-1] for r in map(json.loads,sphere_measures.read_text().splitlines())}
    measured = old_spheres[sphere["sha"]]
    actual[sphere["sha"]] = [measured["M"], measured["K"] - 1]  # EXP-452 counts both poles.
    assert sorted(actual) == [r["sha"] for r in predicted]
    control_hashes = {r["file"] for r in prior if r["code"] == 4700 and r["key"] in ("C13_cone", "C14_sphere")}
    training = [r for r in predicted if r["sha"] in control_hashes]
    fits = [int(q) for q in training[0]["presets"] if all(r["presets"][q] == actual[r["sha"]] for r in training)]
    assert fits == [46]

    def short(row):
        h = row["sha"]
        ys = row["fixed"]
        assert row["presets"][str(fits[0])] == ys
        return dict(file=h, family=row["family"], schema=row["schema"], observed=actual[h],
                    predicted=ys, same=ys==actual[h], diagonalMetres=row["diagonalMetres"],
                    radiiAndSpans=row["raysMetresRadians"], controls=row["runs"])

    unbounded = json.loads(lzma.decompress(cone_bands.read_bytes()))
    rows = []
    scores = Counter()
    for r in unbounded:
        if not r["box"]["bounded"]:
            scores["excludedUnbounded"] += 1
            continue
        D = r["box"]["diagonal"]
        eps = 0.05 * D / (6 + 1.6 * fits[0])
        step = math.acos(max(-1, 1 - eps / r["radius"]))
        n = math.ceil(math.pi / step)
        observed = r["sectors"]
        scores["faces"] += 1
        scores["same"] += int(n == observed)
        scores["under"] += int(n < observed)
        scores["over"] += int(n > observed)
        rows.append(dict(file=r["file"], code=r["code"], body=r["body"], face=r["face"],
                         observed=observed, predicted=n, radiusMetres=r["radius"], diagonalMetres=D))
    return dict(uniqueTrainingPreset=fits, training=[short(r) for r in training],
                primitiveHoldout=[short(r) for r in predicted if r["sha"] not in control_hashes],
                coneBandCheck=dict(counts=scores,parts=len({r["file"] for r in rows}),rows=rows))


if __name__ == "__main__":
    print(json.dumps(report(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
