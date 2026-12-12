"""Authored rigid motion clips, independent of the gallery and shader lessons."""


def wave(joints, values):
    """Degrees and cycle phase; one period keeps the chain in rhythm."""
    return {joint["id"]: dict(amplitude=amplitude, phase=phase, bias=0)
            for joint, (amplitude, phase) in zip(joints, values, strict=True)}


def sweep(joints):
    """Show one joint at a time, returning to rest between demonstrations."""
    tracks = {}
    count = len(joints)
    for i, joint in enumerate(joints):
        start, end = i / count, (i + 1) / count
        span = end - start
        angle = joint["poseLimit"] * .55
        keys = [[0, 0]]
        if start > 0:
            keys.append([start, 0])
        keys.extend([[start+span*.25, angle], [start+span*.65, -angle], [end, 0]])
        if end < 1:
            keys.append([1, 0])
        tracks[joint["id"]] = {"keys": keys}
    return dict(id="joint-sweep", label="Joint sweep", duration=count*2,
                description="One hinge at a time. Watch which parts follow, then inspect that joint below.", tracks=tracks)


def koi_clips(joints, amber=False):
    # Small body yaw leads a larger tail sweep; the fork follows rather than fighting it.
    handedness = -1 if amber else 1
    values = lambda a: [(x, handedness*p) for x,p in a]
    return [
        dict(id="gentle", label="Gentle swim", duration=3.2 if amber else 3.6,
             description="Small, slow strokes. A quiet body lets the delayed tail and fork carry the motion.",
             tracks=wave(joints, values([(1.2, .5), (5.0, 0), (4.0, -.16)]))),
        dict(id="brisk", label="Brisk swim", duration=1.15 if amber else 1.35,
             description="A stronger, faster tail beat with restrained body sway. An in-place swim cycle, not a travel path.",
             tracks=wave(joints, values([(2.6, .5), (12.5, 0), (9.0, -.16)]))),
        sweep(joints),
    ]


def dragon_clips(joints):
    # Amplitude in degrees, phase in cycles. Lead with the neck, then
    # alternate the shoulder and hip strokes as the wave runs down the tail.
    poses = {
        "body": (8, 0), "chest": (14, .18), "neck": (18, .32),
        "head": (17, .38), "jaw": (10, -.25), "hips": (12, -.12),
        "tail-1": (12, -.24), "tail-2": (8, -.36), "tail-3": (18, -.48),
        "tail-4": (10, -.60), "streamers": (24, -.72),
    }
    for pair, start in [("front", .14), ("hind", -.18)]:
        for side, offset in [("left", 0), ("right", .5)]:
            phase = start + offset
            poses[f"{pair}-{side}"] = (19, phase)
            poses[f"{pair}-{side}-claw"] = (24, phase-.18)

    stroke = [poses[joint["id"].removeprefix("dragon-")] for joint in joints]
    return [
        dict(id="idle", label="Quiet watch", duration=5,
             description="A small head turn, slow breathing and gentle tail follow-through.",
             tracks=wave(joints, [(a*.17, p) for a, p in stroke])),
        dict(id="ripple", label="Crest and snap", duration=2.4,
             description="The neck rises, the legs sweep back and the tail flicks in sequence.",
             tracks=wave(joints, stroke)),
        sweep(joints),
    ]
