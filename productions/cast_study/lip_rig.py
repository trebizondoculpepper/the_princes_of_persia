"""Editable mouth shape keys derived from the actor's head-local measurements."""

import json
from math import exp

import bpy
import numpy as np


def controls(path, role):
    p = np.array(json.loads(path.read_text())["points"])
    y = p[:, :, :, 1]
    width = p[:, 0, -1, 0] - p[:, 0, 0, 0]
    mid = (y[:, 1, 5] + y[:, 2, 5]) / 2
    gap = y[:, 2, 5] - y[:, 1, 5]
    opening = np.clip((gap - 0.008) * 0.67, 0, 0.193 if role != "shah" else 0.104)
    # A wide open jaw naturally lowers the centre relative to the corners.
    # Remove this component before estimating a smile.
    corners = mid[:, None] - y[:, 0, [0, -1]] - 0.23 * opening[:, None]
    flanks = (y[:, 2, [2, 8]] - y[:, 1, [2, 8]]).mean(axis=1)
    roundness = np.clip((flanks - 0.64 * gap) * 0.62, -0.13 * opening, 0.22 * opening)
    half = np.clip(width * 0.305, 0.118, 0.232)
    if role == "shah":
        half *= 0.78
    return {
        "Round": roundness,
        "Spread": half - 0.17,
        "Corner.R": np.clip(corners[:, 0] * 1.10, -0.062, 0.069),
        "Corner.L": np.clip(corners[:, 1] * 1.10, -0.062, 0.069),
        "Open": opening,
        "Lift": np.clip((0.274 - y[:, 1, 5]) * 0.33, -0.023, 0.024),
        "Purse": np.clip((0.53 - width) * 0.19, 0, 0.033),
        "Seal": np.clip((0.18 - (y[:, 3, 5] - y[:, 0, 5] - gap)) * 0.19, -0.008, 0.013),
        "Teeth": np.minimum(opening * 0.31, 0.032) * np.clip((width - 0.42) * 5, 0, 1),
    }


def animate(key, values):
    key.slider_min = -1
    for i, value in enumerate(values):
        key.value = float(value)
        key.keyframe_insert(data_path="value", frame=i + 1)


def bind_lips(path, role, face, group, rig):
    curves = controls(path, role)
    # Redirect the baked smile to nearby skin. Keep the original artwork intact.
    mesh = face.data
    uv = mesh.uv_layers.active.data
    samples = {loop.vertex_index: uv[loop.index].uv.x for loop in mesh.loops}
    for loop in mesh.loops:
        row, col = divmod(loop.vertex_index, 17)
        if role == "green" and row == 1:
            continue
        if 1 <= row <= 4 and abs(col - 8) < 6:
            edge = 2 if loop.index // 4 % 16 < 8 else 14
            uv[loop.index].uv.x = samples[row * 17 + edge]
    jaw = face.shape_key_add(name="Jaw drop")
    for j, v in enumerate(jaw.data):
        row, col = divmod(j, 17)
        if row <= 4:
            v.co.z -= 0.10 * (1 - row / 5) * (1 - 0.65 * abs(col - 8) / 8)
    animate(jaw, curves["Open"] / 0.20)

    def contour(t, params):
        u = abs(t)
        fall = 1 - u * u
        corner = params["Corner.R" if t < 0 else "Corner.L"]
        x = t * (0.17 + params["Spread"])
        y = (
            -0.508
            + 1.28 * (0.17 * t) ** 2
            + 0.45 * params["Spread"] * t * t
            - params["Purse"] * fall
        )
        z = 5.378 + corner * u**1.6 + params["Lift"] * fall
        gap = (params["Open"] + params["Round"] * 3.7 * t * t) * fall
        top = z + 0.16 * gap
        low = top - gap - 0.009 * fall
        cupid = 0.011 * exp(-(((u - 0.29) / 0.18) ** 2))
        return [
            (x, y + 0.006, top + (0.027 + cupid - params["Seal"]) * fall),
            (x, y - 0.006, top),
            (x, y - 0.006, top - params["Teeth"] * fall),
            (x, y - 0.006, low + 0.18 * gap),
            (x, y - 0.006, low),
            (x, y - 0.01, low - (0.036 - params["Seal"]) * fall),
        ]

    def surface(band, params):
        return [
            v for i in range(-8, 9) for v in contour(i / 8, params)[band : band + 2]
        ]

    neutral = dict.fromkeys(curves, 0.0)
    for band, (name, color) in enumerate(
        [
            ("Upper lip", (0.225, 0.046, 0.042)),
            ("Incisors", (0.91, 0.77, 0.61)),
            ("Mouth cavity", (0.042, 0.006, 0.011)),
            ("Tongue", (0.20, 0.028, 0.038)),
            ("Lower lip", (0.43, 0.115, 0.096)),
        ]
    ):
        vertices = surface(band, neutral)
        data = bpy.data.meshes.new(name)
        data.from_pydata(
            vertices, [], [(i, i + 1, i + 3, i + 2) for i in range(0, 32, 2)]
        )
        ob = bpy.data.objects.new(name, data)
        group.objects.link(ob)
        ob.parent = rig
        ob.vertex_groups.new(name="head").add(list(range(len(vertices))), 1, "REPLACE")
        ob.modifiers.new("Skin", "ARMATURE").object = rig
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1)
        data.materials.append(mat)
        ob.shape_key_add(name="Basis")
        for control, values in curves.items():
            params = neutral.copy()
            params[control] = 0.2
            vertices = surface(band, params)
            if vertices == surface(band, neutral):
                continue
            key = ob.shape_key_add(name=control)
            for v, co in zip(key.data, vertices):
                v.co = co
            animate(key, values / 0.2)
    return curves
