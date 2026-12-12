"""Register facial colour to the bind mesh, excluding pupils and mouth cavity."""

from hashlib import file_digest
from pathlib import Path
import numpy as np
from performer import smooth
import studio as s
from cast import EYE_CENTER

STUDY = Path(".local/imagegen/originals/spaghetti-portrait-01.png")
DIGEST = "a9073cb4d7690e5bdf4d4ad40eab4a7ea2824cda271700764c6fba9bae87b37c"


def bind(mesh, actor, comic):
    x, y, z = actor.model.neutral[actor.skin[0]].T
    # Piecewise registration in neutral pose. Texture coordinates then ride
    # the subdivided surface through all jaw, brow and cheek deformations.
    u = abs(x)
    lip = np.exp(-(((z - 727) / 18) ** 2))
    nose = np.exp(-(((z - 754) / 18) ** 2))
    scale = 5.68 - 0.55 * lip + 0.15 * nose
    px = 630 + x * scale
    py = np.interp(
        z,
        [661, 676, 690, 712, 719, 727, 736, 746, 757, 779, 796, 815, 831, 854, 876],
        [1230, 1160, 1099, 982, 954, 903, 851, 779, 708, 624, 525, 403, 291, 116, -40],
    )
    # Occlusion fades around the temples, mouth interior and opening lids.
    mask = smooth((-y - 82) / 39) * smooth((69 - u) / 13) * smooth((z - 671) / 18) * smooth((865 - z) / 16)
    if comic:
        # The extended comic forehead reaches past the study's hairline.
        # Feather earlier into the full skin UVs, before sampling any hair.
        mask *= smooth((852 - z - 0.003 * u**2) / 34)
    eyes = smooth((np.hypot((u - EYE_CENTER) / 17.4, (z - 795.5) / 7.7) - 0.98) / 0.47)
    mask *= eyes
    mask *= 1 - smooth((y + 152) / 9) * smooth((23 - u) / 8) * smooth((14 - abs(z - 727)) / 8)
    coords = np.stack([px / 1254, 1 - py / 1254, mask], 1)
    attr = mesh.attributes.new("Portrait UV", "FLOAT_VECTOR", "POINT")
    attr.data.foreach_set("vector", coords.astype(np.float32).ravel())


def detail(mat, base):
    with STUDY.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != DIGEST:
            raise ValueError("Unexpected portrait study")
    t = mat.node_tree
    source = s.node(t, "Attribute")
    source.attribute_name = "Portrait UV"
    attr = source.outputs["Vector"]
    weight = s.node(t, "SeparateXYZ", Vector=attr).outputs["Z"]
    tex = s.texture(mat, STUDY.resolve())
    s.link(t, attr, tex.node.inputs["Vector"])
    tex.node.extension = "EXTEND"
    sample = s.shade(t, tex, (0.475, 0.50, 0.47, 1))
    gain = s.node(t, "Math")
    gain.operation = "MULTIPLY"
    s.link(t, weight, gain.inputs[0])
    gain.inputs[1].default_value = 0.94
    return s.shade(t, base, sample, gain.outputs[0], "MIX")
