"""Round-trip the exported cast and check effective hand weights and animation."""

import bpy as b
from pathlib import Path
import sys
from cast_assets import assets


def check(path):
    b.ops.wm.read_factory_settings(use_empty=True)
    b.ops.import_scene.gltf(filepath=str(path.resolve()))
    rig = next(o for o in b.data.objects if o.type == "ARMATURE")
    hand = next(
        o
        for o in b.data.objects
        if o.type == "MESH" and o.name.startswith("Articulated")
    )
    face = next(
        o for o in b.data.objects if o.type == "MESH" and o.name.startswith("Painted")
    )
    print(
        "CHECK",
        path,
        len(rig.data.bones),
        list(face.data.shape_keys.key_blocks.keys()),
        len(hand.data.vertices),
    )

    def pos(frame):
        b.context.scene.frame_set(frame)
        return [
            v.co.copy()
            for v in hand.evaluated_get(
                b.context.evaluated_depsgraph_get()
            ).data.vertices
        ]

    a = pos(1)
    c = pos(24)
    assert max((i - j).length for i, j in zip(a, c)) > 0.1
    weighted = {
        hand.vertex_groups[w.group].name
        for v in hand.data.vertices
        for w in v.groups
        if w.weight > 0
    }
    assert len([g for g in weighted if g.startswith("finger")]) == 30
    assert "Speak" in face.data.shape_keys.key_blocks
    print("PASS", path)
    return {
        bone.name: bone.parent.name if bone.parent else None for bone in rig.data.bones
    }


cast = assets(sys.argv[1] if len(sys.argv) > 1 else None)
paths = [Path("out", item + ".glb") for item in cast.values()]
assert len(paths) == 4
first, *others = map(check, paths)
assert all(rig == first for rig in others)
