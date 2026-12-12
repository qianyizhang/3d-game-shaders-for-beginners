"""Offline checks for the performance and the media boundaries. Run after prep.py."""

import argparse
from pathlib import Path
import tempfile
import unittest
import wave

import numpy as np

from encode import encode
from motion import LAST, LIP, action, hand_frame
from pasta import LENGTH, strands
from performer import Portrait
from prep import stage
from sound import cafe


class Performance(unittest.TestCase):
    source = Path(".artifacts/al-dente/stage")

    @classmethod
    def setUpClass(cls):
        cls.cast = Portrait(cls.source, action(1).face, hand_frame())
        cls.motion = list(strands(LAST))

    def test_stable_topology(self):
        sizes = [len(x) for x in self.cast.pose(action(1))]
        for f in range(1, LAST + 1):
            current = action(f)
            for rotation in [current.utensil, current.head, current.torso]:
                np.testing.assert_allclose(rotation.T @ rotation, np.eye(3), atol=1e-7)
                self.assertAlmostEqual(np.linalg.det(rotation), 1)
            for verts, count in zip(self.cast.pose(current), sizes, strict=True):
                self.assertEqual(verts.shape, (count, 3))
                self.assertTrue(np.isfinite(verts).all(), f)

    def test_hanging_ends(self):
        last = LENGTH.copy()
        for frame, wrap, points, lengths in self.motion:
            measured = np.linalg.norm(np.diff(points, axis=1), axis=2).sum(axis=1)
            np.testing.assert_allclose(measured, lengths, atol=1e-6)
            self.assertTrue((lengths <= last).all())
            if frame <= 72:
                np.testing.assert_allclose(points[:, 0], wrap[:4, -1])
                np.testing.assert_allclose(lengths, LENGTH)
            last = lengths
        self.assertLess(last.max(), 0.1)

    def test_fork_withdrawal(self):
        # Local +Y points into the mouth. Check the fitted lip landmarks, the
        # tine origin and the transition into the mouth, not just the timeline.
        for frame, sign in ((64, -1), (73, 1), (85, -1)):
            take = action(frame)
            self.assertGreater(sign * ((take.tip - take.pivot) @ take.head)[1], 10)
        for frame, bundle, _, _ in self.motion:
            if 69 <= frame <= 77:
                take = action(frame)
                skin = self.cast.pose(take)[0]
                lip_ids = np.searchsorted(self.cast.skin[0], [468, 493])
                upper, lower = ((skin[lip_ids] - take.pivot) @ take.head)[:, 2]
                self.assertGreater(upper - lower, 20)
                food = (bundle - take.pivot) @ take.head
                near = food[np.abs(food[..., 1]) < 3.5]
                self.assertGreater(len(near), 0)
                self.assertLess(near[:, 2].max(), upper + 2)
                self.assertGreater(near[:, 2].min(), lower - 2)
            if frame == 90:
                take = action(frame)
                self.assertGreater(((bundle - take.pivot) @ take.head)[..., 1].min(), 15)
        np.testing.assert_allclose(action(1).world(LIP), action(1).pivot)


class Inputs(unittest.TestCase):
    def test_bad_archives_and_sound(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaises(FileNotFoundError):
                stage(root, root / "stage")
            bad = root / "makehuman.zip"
            bad.write_bytes(b"wrong input")
            with self.assertRaisesRegex(ValueError, "Unexpected bytes"):
                stage(root, root / "stage")
            self.assertFalse((root / "stage").exists())
            with self.assertRaisesRegex(ValueError, "recording"):
                cafe(bad)

    def test_incomplete_export_preserves_last_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            movie = root / "existing.mp4"
            movie.write_bytes(b"previous render")
            mix = root / "short.wav"
            with self.assertRaisesRegex(ValueError, "sequence"):
                encode(root, mix, movie)
            for f in range(1, LAST + 1):
                (root / f"{f:04d}.png").touch()
            with wave.open(str(mix), "wb") as w:
                w.setparams((2, 2, 48000, 0, "NONE", ""))
                w.writeframes(bytes(40))
            with self.assertRaisesRegex(ValueError, "mix"):
                encode(root, mix, movie)
            self.assertEqual(movie.read_bytes(), b"previous render")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, nargs="?", default=Performance.source)
    Performance.source = parser.parse_args().source
    unittest.main(argv=["check.py"])
