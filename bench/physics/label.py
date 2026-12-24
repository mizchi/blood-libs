"""ビルの連結成分ラベリングだけの時間。形は bench/physics.blood の building() と同じ。"""
import json
import statistics
import time

import cc3d
import numpy as np
from scipy import ndimage

m = np.zeros((60, 100, 60), dtype=np.uint8, order="F")
for x in (0, 27, 54):
    for z in (0, 27, 54):
        m[x:x + 6, :, z:z + 6] = 1
for floor in range(1, 5):
    m[:, floor * 25 - 3:floor * 25, :] = 1
for x in (1, 57):
    m[x:x + 2, :, :] = 1

for engine, label in [("cc3d", lambda: cc3d.connected_components(m, connectivity=6)), ("scipy", lambda: ndimage.label(m))]:
    ns = []
    for _ in range(201):
        t = time.perf_counter_ns()
        label()
        ns.append(time.perf_counter_ns() - t)
    ns = sorted(ns[1:])
    print(json.dumps(dict(engine=engine, name="voxel.split", steps=len(ns), mean_ns=round(statistics.mean(ns)), median_ns=ns[100], p95_ns=ns[190])))
