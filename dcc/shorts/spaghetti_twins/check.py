"""Check the two performances and the media boundaries against staged inputs."""

import argparse
from pathlib import Path
import sys
import tempfile
import unittest
import wave

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "al_dente"))
from cast import cast
from finish import export
from cues import FPS, END, HERO, BITES, frame_at, tick
from noodles import forkful, FINISH
from timing import HANDFUL, take
from motion import hand_frame


class Takes(unittest.TestCase):
    source = Path(".artifacts/second-helping/work/stage")

    def test_performances(self):
        for comic in (False, True):
            actor = cast(self.source, take(1, comic).face, comic)
            sizes = [p.shape for p in actor.pose(take(1, comic))]
            for f in range(1, END + 1):
                a = take(f, comic)
                for rotation in [a.utensil, a.head, a.torso]:
                    np.testing.assert_allclose(rotation.T @ rotation, np.eye(3), atol=1e-7)
                    self.assertAlmostEqual(np.linalg.det(rotation), 1)
                for pts, shape in zip(actor.pose(a), sizes, strict=True):
                    self.assertEqual(pts.shape, shape)
                    self.assertTrue(np.isfinite(pts).all(), (comic, f))
                if comic:
                    gap = np.linalg.norm(a.fork(HANDFUL) - a.pivot)
                    if tick(f) in BITES:
                        self.assertLess(gap, 63)
                    if f in (1, END):
                        self.assertGreater(gap, 118)
                else:
                    self.assertLess(abs(a.gaze[0]), 17)

    def test_motion_between_keys(self):
        # The largest change in velocity must stay small across handoffs.
        # A duplicated pose followed by a catch-up step also fails here.
        self.assertEqual((FPS, END), (48, 288))
        for comic in (False, True):
            poses = [take(f, comic) for f in range(1, END + 1)]
            grip = np.diag([1, -1, -1]) if comic else hand_frame()
            wrist = [-117, 0, 0] - grip @ [121, 22, -36]
            for name, points, limit in [
                ("head mm", [a.pivot for a in poses], 0.65),
                ("wrist mm", [a.fork(wrist) for a in poses], 0.8),
                ("gaze degrees", [a.gaze for a in poses], 0.85),
                ("jaw weight", [[a.face["jawOpen"]] for a in poses], 0.02),
                (
                    "smile weights",
                    [[a.face["mouthSmileLeft"], a.face["mouthSmileRight"]] for a in poses],
                    0.006,
                ),
            ]:
                acceleration = np.linalg.norm(np.diff(points, n=2, axis=0), axis=1)
                self.assertLess(acceleration.max(), limit, (comic, name, int(acceleration.argmax()) + 2))

    def test_delayed_reaction(self):
        # Finish the look up before lifting the brow. Let one side of the
        # mouth lead and the cheek catch up once the smile has formed.
        glance = take(frame_at(49))
        self.assertLess(glance.gaze[1], 0)
        self.assertGreater(take(HERO).face["browOuterUpRight"], glance.face["browOuterUpRight"] + 0.2)
        start = take(frame_at(125)).face
        end = take(frame_at(136)).face
        self.assertGreater(start["mouthSmileRight"], start["mouthSmileLeft"] + 0.08)
        self.assertGreater(end["cheekSquintRight"], start["cheekSquintRight"])
        self.assertGreater(end["mouthSmileLeft"], start["mouthSmileLeft"])

    def test_bite(self):
        actor = cast(self.source, take(1).face, False)
        anchors = np.searchsorted(actor.skin[0], [468, 493])
        for frame, sign in ((29, -1), (40, 1), (53, -1)):
            a = take(frame_at(frame))
            self.assertGreater(sign * ((a.tip - a.pivot) @ a.head)[1], 10)
        earlier = None
        for f in range(1, frame_at(max(FINISH)) + 1):
            a = take(f)
            strands, radii = forkful(a)
            self.assertTrue(np.isfinite(strands).all())
            self.assertEqual(strands.shape, (10, 76, 3))
            if 39 <= tick(f) <= 86:
                lip = (actor.pose(a)[0][anchors] - a.pivot) @ a.head
                roots = (strands[:4, 0] - a.pivot) @ a.head
                self.assertTrue((roots[:, 1] > 0).all())
                self.assertTrue((roots[:, 2] <= lip[0, 2]).all(), f)
                self.assertTrue((roots[:, 2] >= lip[1, 2] - 0.5).all(), f)
            if f == HERO:
                self.assertTrue((radii > 1).all())
                self.assertLess(strands[:4, -1, 2].max(), 52)
            if tick(f) >= 69:
                lengths = np.linalg.norm(np.diff(strands[:4], axis=1), axis=2).sum(1)
                if earlier is not None:
                    self.assertTrue((lengths <= earlier + 0.001).all(), f)
                earlier = lengths
        self.assertLess(radii.max(), 0.001)

    def test_failed_export_preserves_movie(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "forkful.mp4"
            path.write_bytes(b"accepted")
            images = root / "forkful-master"
            images.mkdir()
            with self.assertRaisesRegex(ValueError, "incomplete"):
                export(root, root, "forkful")
            for frame in range(1, END + 1):
                (images / f"{frame:04d}.png").touch()
            for samples, message in [(4000, "48 kHz stereo"), (END * 48000 // FPS, "Bad frame size")]:
                with wave.open(str(root / "forkful.wav"), "wb") as wav:
                    wav.setparams((2, 2, 48000, 0, "NONE", ""))
                    wav.writeframes(b"\0" * (4 * samples))
                with self.assertRaisesRegex(ValueError, message):
                    export(root, root, "forkful")
                self.assertEqual(path.read_bytes(), b"accepted")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", type=Path)
    Takes.source = p.parse_args().stage
    unittest.main(argv=[sys.argv[0]])
