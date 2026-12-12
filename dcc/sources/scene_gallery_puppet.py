"""A lacquered water puppet and its workshop, built from authored meshes."""

from __future__ import annotations

from math import cos, pi, sin, tau
from typing import TYPE_CHECKING

from .scene_gallery_geometry import Scene, add, cross, scale as scaled, sub, unit
from .motions import dragon_clips

if TYPE_CHECKING:
    from .scene_gallery_geometry import Part

Vec3 = tuple[float, float, float]
Link = tuple[Vec3, float]

TEAL = "2f8279"
DARK_TEAL = "214e4a"
GOLD = "edb753"
DARK_GOLD = "b87a36"
RED = "b64537"
DARK_RED = "652c2b"
CREAM = "f5dfac"
INK = "272a2c"
TIMBER = "795344"
TIMBER_LIGHT = "aa7452"
TIMBER_DARK = "4c3632"
STONE = "b3a68c"

# A high, curved neck and a slender waist carry the head above the shoulders.
BODY: tuple[Link, ...] = (
    ((-2.88, 1.16, -.10), .19),
    ((-2.19, .98, -.31), .218),
    ((-1.28, .52, -.13), .302),
    ((-.66, .45, .12), .285),
    ((-.08, .44, .34), .243),
)
TAIL_DIPPED: tuple[Link, ...] = (
    BODY[-1],
    ((.48, .26, .58), .208),
    ((1.00, .07, .91), .178),
    ((1.44, -.19, 1.22), .145),
    ((1.88, -.43, 1.31), .105),
)
TAIL_RAISED: tuple[Link, ...] = (
    BODY[-1],
    ((.48, .57, .58), .208),
    ((.94, .68, .91), .178),
    ((1.36, .88, 1.11), .145),
    ((1.70, 1.13, 1.14), .105),
)

JAW = (-3.03, 1.22, -.10)
JADE = "15786e"
PINE = "103f42"
SEA = "39aa96"
IVORY = "ffedc4"
EMBER = "d04a2c"


def _lerp(a: Vec3, b: Vec3, t: float) -> Vec3:
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _arc(part: Part, color: str, points: list[Vec3], width: float, surface: str = "flat") -> None:
    for a, b in zip(points, points[1:]):
        part.tube(color, a, b, width, sides=6, surface=surface)


def _taper(part: Part, color: str, knots: list[Link]) -> None:
    """Turn a curved horn, leg or claw from tapered spans with rounded joints."""
    for i, ((a, ra), (b, rb)) in enumerate(zip(knots, knots[1:])):
        part.tube(color, a, b, ra, end_radius=rb, sides=8, surface="lacquer")
        if i:
            part.ellipsoid(color, a, (ra, ra, ra), sides=8, rings=4, surface="lacquer")


def _loft(part: Part, rings: list[list[Vec3]], colors: tuple[str, ...]) -> None:
    """Join sections ordered from nose to tail, with paint following each flank."""
    part.face(colors[0], rings[0][::-1], surface="lacquer")
    part.face(colors[0], rings[-1], surface="lacquer")
    for a, b in zip(rings, rings[1:]):
        for i, color in enumerate(colors):
            j = (i+1) % len(colors)
            part.face(color, [a[i], a[j], b[j], b[i]], surface="lacquer")


def _blade(part: Part, knots: list[tuple[Vec3, float, float]], top: str, underside: str) -> None:
    # Diamond sections give the ridge a lit edge even during the inverted pose.
    _loft(part, [[(x, y+h, z), (x, y, z+w), (x, y-h, z), (x, y, z-w)]
                 for (x,y,z),h,w in knots], (top, underside, underside, top))


def _muzzle(part: Part, profile: list[tuple[float, float, float, float]], paint: str, lip: str) -> None:
    _loft(part, [[(x, y+h*cos(i*tau/8), -.10+w*sin(i*tau/8)) for i in range(8)]
                 for x,y,h,w in profile], (paint, paint, paint, lip, lip, paint, paint, paint))


def _jaw(part: Part) -> None:
    _muzzle(part, [(-3.91, 1.145, .026, .075), (-3.79, 1.10, .057, .133),
                   (-3.38, 1.12, .070, .154), (-3.01, 1.218, .083, .169)], CREAM, DARK_GOLD)
    _taper(part, DARK_RED, [((-3.83, 1.15, -.1), .04), ((-3.51, 1.157, -.1), .076),
                            ((-3.05, 1.22, -.1), .09)])
    for side in (-1, 1):
        z = -.10 + side*.106
        _taper(part, IVORY, [((-3.71, 1.143, z), .028), ((-3.74, 1.235, z), .004)])
    _blade(part, [((-3.69, 1.073, -.1), .025, .071), ((-3.48, .987, -.10), .056, .04),
                  ((-3.23, .966, -.10), .005, .004)], EMBER, DARK_RED)


def _head(part: Part) -> None:
    def mass(color: str, center: Vec3, radii: Vec3) -> None:
        part.ellipsoid(color, center, radii, surface="lacquer")

    mass(PINE, (-2.90, 1.21, -.1), (.26, .22, .207))
    mass(DARK_RED, (-3.147, 1.27, -.1), (.198, .114, .169))
    _muzzle(part, [(-4.01, 1.405, .042, .086), (-3.91, 1.382, .113, .159),
                   (-3.72, 1.346, .095, .168), (-3.45, 1.382, .129, .184),
                   (-3.15, 1.434, .223, .246), (-2.93, 1.395, .232, .235),
                   (-2.705, 1.326, .104, .144)], JADE, DARK_RED)
    _blade(part, [((-3.91, 1.466, -.10), .021, .045), ((-3.55, 1.48, -.10), .038, .084),
                  ((-3.16, 1.615, -.10), .071, .103), ((-2.92, 1.648, -.10), .012, .014)], GOLD, DARK_GOLD)
    for side in (-1, 1):
        def at(x: float, y: float, depth: float, side: int = side) -> Vec3:
            return x, y, -.10 + side*depth

        mass(PINE, at(-3.88, 1.425, .117), (.078, .057, .054))
        mass(INK, at(-3.9, 1.448, .144), (.044, .034, .028))
        # A continuous gold lip, two curved canines and smaller rear teeth.
        _taper(part, GOLD, [(at(-3.984, 1.376, .089), .016), (at(-3.82, 1.308, .14), .032),
                            (at(-3.52, 1.296, .154), .029), (at(-3.13, 1.323, .225), .011)])
        for x, h in [(-3.83, .159), (-3.60, .073), (-3.43, .092)]:
            _taper(part, IVORY, [(at(x, 1.306, .137), .039), (at(x+.01, 1.306-h*.56, .145), .026),
                                 (at(x+.067, 1.306-h, .143), .003)])

        # The eye sockets taper into the brow, with no protruding eyeball.
        _blade(part, [(at(-3.49, 1.419, .17), .012, .02), (at(-3.258, 1.456, .238), .105, .034),
                      (at(-2.95, 1.596, .206), .007, .022)], INK, PINE)
        _blade(part, [(at(-3.405, 1.427, .213), .008, .012), (at(-3.26, 1.455, .268), .064, .022),
                      (at(-3.059, 1.548, .244), .006, .017)], GOLD, "ff8c26")
        mass("181216", at(-3.278, 1.459, .288), (.023, .060, .014))
        mass(IVORY, at(-3.29, 1.486, .302), (.012, .012, .006))
        _blade(part, [(at(-3.53, 1.424, .164), .014, .015), (at(-3.26, 1.54, .248), .040, .060),
                      (at(-3.03, 1.66, .231), .067, .052), (at(-2.75, 1.768, .29), .004, .004)], GOLD, DARK_RED)
        # Swept ivory antlers with a single rising tine, clear of the cheek.
        _taper(part, IVORY, [(at(-3.02, 1.57, .125), .091), (at(-2.84, 1.749, .183), .071),
                             (at(-2.51, 1.835, .237), .048), (at(-2.27, 1.997, .305), .028),
                             (at(-2.13, 2.124, .364), .003)])
        _taper(part, GOLD, [(at(-2.69, 1.79, .211), .042), (at(-2.60, 1.963, .222), .024),
                            (at(-2.477, 2.041, .248), .003)])
        _blade(part, [(at(-3.17, 1.28, .177), .058, .044), (at(-2.958, 1.35, .245), .107, .052),
                      (at(-2.71, 1.54, .314), .058, .032), (at(-2.49, 1.61, .368), .004, .004)], SEA, PINE)
        _blade(part, [(at(-3.05, 1.22, .166), .033, .038), (at(-2.806, 1.248, .212), .079, .036),
                      (at(-2.55, 1.417, .273), .05, .026), (at(-2.30, 1.45, .344), .004, .004)], EMBER, DARK_RED)
        mass(GOLD, at(-3.034, 1.247, .206), (.052, .052, .021))
    _blade(part, [((-3.08, 1.536, -.10), .077, .092), ((-2.817, 1.67, -.10), .138, .081),
                  ((-2.55, 1.695, -.10), .073, .043), ((-2.29, 1.79, -.10), .005, .004)], EMBER, DARK_RED)


def _leg(upper: Part, part: Part, root: Vec3, side: int, rear: bool) -> tuple[Vec3, Vec3]:
    """Bent elbow and hock, with three hooked talons on each splayed foot."""
    def at(x: float, y: float, depth: float) -> Vec3:
        return add(root, (x, y, side*depth))

    elbow = at(-.24 if rear else .19, -.14, .45)
    wrist = at(.13 if rear else -.16, -.38, .55)
    paw = at(.04 if rear else -.38, -.40, .58)
    socket = at(0, 0, .184)
    upper.ellipsoid(JADE, socket, (.205, .167, .184), surface="lacquer")
    _taper(upper, PINE, [(at(0, .02, .207), .161), (elbow, .116)])
    upper.ellipsoid(PINE, elbow, (.116, .116, .116), sides=8, rings=4, surface="lacquer")
    _taper(part, PINE, [(elbow, .116), (wrist, .078)])
    _taper(part, SEA, [(elbow, .109), (_lerp(elbow, wrist, .70), .083)])
    _taper(part, GOLD, [(_lerp(elbow, wrist, .71), .093), (wrist, .077)])
    _taper(part, JADE, [(wrist, .083), (paw, .09)])
    for toe in (-1, 0, 1):
        x, y, z = paw
        knuckle = (x-.125+.03*abs(toe), y+.046, z+toe*.112)
        _taper(part, DARK_GOLD, [(paw, .053), (knuckle, .046)])
        _taper(part, IVORY, [(knuckle, .047), ((knuckle[0]-.098, y+.012, z+toe*.146), .031),
                             ((knuckle[0]-.136, y-.105, z+toe*.167), .004)])
    return socket, elbow


def _links(part: Part, path: tuple[Link, ...], first: int = 0) -> None:
    for i, (start, end) in enumerate(zip(path, path[1:]), start=first):
        _sleeve(part, start, end, i)


def _sleeve(part: Part, start: Link, end: Link, i: int) -> None:
    # Slender overlapping sleeves hide the mechanical joins during tight turns.
    # Gold piping separates the jade flanks from the light belly.
    paint = (PINE, JADE, SEA, JADE, GOLD, CREAM, IVORY, IVORY)
    colors = paint + paint[::-1]
    a, ra = start
    b, rb = end
    axis = unit(sub(b, a))
    lateral = unit(cross(axis, (0, 1, 0)))
    dorsal = cross(lateral, axis)

    def section(center: Vec3, radius: float) -> list[Vec3]:
        return [add(center, add(scaled(dorsal, radius*cos(j*tau/16)),
                                scaled(lateral, radius*sin(j*tau/16)))) for j in range(16)]

    rings = [section(_lerp(a, b, t), (ra+(rb-ra)*t)*factor)
             for t, factor in [(-.045, .96), (.27, 1.02), (.72, 1.02), (1, .98)]]
    # Round the end of each sleeve so the belly stripe carries across the hinge.
    for angle in (pi/8, pi/4, 3*pi/8, .49*pi):
        rings.append(section(add(b, scaled(axis, rb*sin(angle))), rb*.98*cos(angle)))
    _loft(part, rings, colors)

    # Seat each spine and flank scale on its own link, including the raised pose.
    def point(t: float, height: float, depth: float = 0) -> Vec3:
        r = ra + (rb-ra)*t
        return add(_lerp(a, b, t), add(scaled(dorsal, r*height), scaled(lateral, r*depth)))

    for t in (.08, .56):
        r = ra+(rb-ra)*t
        peak = 2.12 if i < 2 else 1.85
        _blade(part, [(point(t, .65), .28*r, .25*r),
                      (point(t+.25, 1.09), .42*r, .19*r),
                      (point(t+.48, peak*.86), .24*r, .11*r),
                      (point(t+.78, peak), .008, .004)], EMBER, DARK_RED)
    for side in (-1, 1):
        for t in (.18, .54):
            r = ra+(rb-ra)*t
            _blade(part, [(point(t, .42, side*.78), .085*r, .064*r),
                          (point(t+.2, .21, side*.985), .22*r, .083*r),
                          (point(t+.49, .32, side*1.16), .005, .003)], SEA, JADE)


def _tail_streamers(part: Part, tip: Link, raise_tip: bool) -> None:
    (x, y, z), r = tip
    direction = 1 if raise_tip else -1
    _taper(part, JADE, [((x, y, z), r), ((x+.28, y+.12*direction, z+.04), .076),
                        ((x+.57, y+.16*direction, z+.1), .05), ((x+.92, y+.06, z+.20), .004)])
    _blade(part, [((x+.08,y,z), .068,.038), ((x+.40,y+.058,z+.06), .133,.057),
                  ((x+.72,y+.04,z+.16), .081,.028), ((x+1.13,y+.35,z+.28), .004,.003)], EMBER, DARK_RED)
    _taper(part, GOLD, [((x+.20,y+.13*direction,z+.01), .029), ((x+.55,y+.19*direction,z+.09), .025),
                        ((x+.83,y+.115*direction,z+.14), .018), ((x+1.08,y+.09,z+.22), .003)])


def _dragon(scene: Scene) -> None:
    joints = []
    yaw = (0, 1, 0)
    dip = (0, 0, 1)

    def hinge(part: Part, pivot: Vec3, axis: Vec3, limit: int, parent: Part | None = None) -> None:
        joint = dict(id=part.slug, pivot=pivot, axis=axis, parts=[part.slug], poseLimit=limit, label=part.title)
        if parent:
            joint["parent"] = parent.slug
        joints.append(joint)

    # Two branches leave the same rib pivot. Each sleeve rotates at its
    # proximal end, keeping the overlap seated on the next sleeve.
    torso = scene.part("dragon-body", "Dragon ribs", "The central pivot for the chest and hips.")
    _sleeve(torso, BODY[2], BODY[3], 2)
    hinge(torso, BODY[2][0], yaw, 14)
    chest = scene.part("dragon-chest", "Dragon chest", "The arched chest carries the two shoulders.")
    _sleeve(chest, BODY[1], BODY[2], 1)
    hinge(chest, BODY[2][0], dip, 24, torso)
    neck = scene.part("dragon-neck", "Dragon neck", "A separate neck hinge leads the turn.")
    _sleeve(neck, BODY[0], BODY[1], 0)
    hinge(neck, BODY[1][0], dip, 26, chest)
    head = scene.part("dragon-head", "Lacquered dragon head", "Tapered muzzle, amber eyes, swept antlers and curved fangs.")
    _head(head)
    hinge(head, BODY[0][0], yaw, 28, neck)
    jaw = scene.part("dragon-jaw", "Hinged lower jaw", "Slender ivory mandible with inset tongue, fangs and a vermilion chin crest.")
    _jaw(jaw)
    hinge(jaw, JAW, dip, 10, head)
    hips = scene.part("dragon-hips", "Dragon hips", "A flexible waist supports both hind legs and the tail.")
    _sleeve(hips, BODY[3], BODY[4], 3)
    hinge(hips, BODY[3][0], yaw, 26, torso)
    parent = hips
    for i, (label, axis, limit) in enumerate([
        ("Tail root", yaw, 24), ("Tail shoulder", dip, 18),
        ("Submerged tail link", yaw, 32), ("Tail tip", dip, 18),
    ]):
        link = scene.part(f"dragon-tail-{i+1}", label, "A tapered lacquer sleeve with a swept spine and gilt trim.")
        _sleeve(link, TAIL_DIPPED[i], TAIL_DIPPED[i+1], 4+i)
        hinge(link, TAIL_DIPPED[i][0], axis, limit, parent)
        parent = link
    tip = scene.part("dragon-streamers", "Tail streamers", "The narrow tip flicks after the last sleeve.")
    _tail_streamers(tip, TAIL_DIPPED[-1], False)
    hinge(tip, TAIL_DIPPED[-1][0], yaw, 30, parent)

    raised = scene.part("dragon-raised", "Raised puppet pose", "The same head and body with the tail joints angled up.")
    raised.visible = False
    _head(raised)
    _jaw(raised)
    _links(raised, BODY)
    _links(raised, TAIL_RAISED, first=4)
    _tail_streamers(raised, TAIL_RAISED[-1], True)

    for i, pair, anchor in [(1, "front", chest), (3, "hind", hips)]:
        root = _lerp(BODY[i][0], BODY[i+1][0], .66)
        for side, label in [(-1, "left"), (1, "right")]:
            slug = f"dragon-{pair}-{label}"
            title = f"{label.title()} {pair}"
            upper = scene.part(slug, title + " leg", "The upper limb swings from the body.")
            lower = scene.part(slug+"-claw", title + " claw", "The lower limb folds at the elbow or hock.")
            socket, elbow = _leg(upper, lower, root, side, i == 3)
            hinge(upper, socket, dip, 28, anchor)
            hinge(lower, elbow, dip, 30, upper)
            _leg(raised, raised, root, side, i == 3)

    scene.rigs.append(dict(name="Water dragon", joints=joints, clips=dragon_clips(joints)))


def _shelter(part: Part) -> None:
    box, tube = part.box, part.tube
    for x in (-4.85, -1.57, 2.12):
        for z in (-3.15, -1.35):
            box(TIMBER_DARK, (x-.14, .31, z-.14, x+.14, 3.33, z+.14), .035, "wood")
            box(DARK_GOLD, (x-.16, .31, z-.16, x+.16, .45, z+.16), .024, "wood")
        for side in (-1, 1):
            # Short diagonal braces below the front beam.
            end = (x + .47*side, 3.18, -1.34)
            if -5.04 < end[0] < 2.33:
                tube(TIMBER, (x, 2.68, -1.34), end, .096, sides=4, surface="wood")
    box(TIMBER, (-5.12, 3.10, -1.49, 2.39, 3.37, -1.23), .037, "wood")
    box(TIMBER, (-5.12, 3.17, -3.29, 2.39, 3.45, -3.03), .029, "wood")
    for i in range(15):
        x = -4.98 + i*.515
        tube(TIMBER_DARK, (x, 3.31, -3.50), (x, 3.37, -2.49), .088, sides=4, surface="wood")
        tube(TIMBER_DARK, (x, 3.37, -2.49), (x, 3.25, -.96), .088, sides=4, surface="wood")
    # Distinct roof courses and rounded tiles, with a brass-colored edge.
    faces = [(-3.52, 3.44, -2.45, 3.79), (-2.45, 3.79, -.89, 3.38)]
    for z0, y0, z1, y1 in faces:
        part.face(DARK_RED, [(-5.18, y0, z0), (-5.18, y1, z1),
                             (2.48, y1, z1), (2.48, y0, z0)], surface="clay")
        for i in range(34):
            x = -5.12 + i*.224
            color = ("97604c", "a86b53", "b8795c", "9d5944")[i % 4]
            tube(color, (x, y0+.018, z0), (x, y1+.018, z1),
                 .084, sides=7, surface="clay")
    tube("b77f57", (-5.21, 3.84, -2.45), (2.53, 3.84, -2.45),
         .106, sides=10, surface="clay")


def _backdrop(part: Part) -> None:
    box, tube = part.box, part.tube
    tube(DARK_GOLD, (-4.52, 2.93, -2.85), (-1.82, 2.93, -2.85),
         .048, sides=9, surface="metal")
    for i in range(15):
        x = -4.47 + i*.175
        z = -2.835 + .025*cos(i*pi/2)
        color = ("783934", "824039", "8e473b", "823b33")[i % 4]
        box(color, (x, 1.00, z-.04, x+.18, 2.90, z), .009)
    box(DARK_GOLD, (-4.47, .99, -2.83, -1.84, 1.045, -2.78), .012)
    box(DARK_GOLD, (-4.47, 2.83, -2.83, -1.84, 2.89, -2.78), .012)
    for i in range(19):
        x = -4.43 + i*.140
        tube(DARK_GOLD, (x, 1.02, -2.79), (x, .955-(i % 3)*.010, -2.79),
             .014, sides=5)
    # A five-petal lotus and rows of gilt wave crests are modeled as painted
    # pieces on the curtain so the artwork reads from oblique views too.
    cx, cy, z = -3.17, 2.22, -2.765
    for dx, peak, base in [(-.50, .19, -.23), (-.31, .35, -.14), (0, .47, 0),
                           (.31, .35, .14), (.50, .19, .23)]:
        outline = [(cx+base-.085, cy-.09, z), (cx+dx-.080, cy+peak*.61, z),
                   (cx+dx, cy+peak, z), (cx+dx+.080, cy+peak*.61, z),
                   (cx+base+.085, cy-.09, z)]
        for i in range(1, len(outline)-1):
            points = [outline[0], outline[i+1], outline[i]]
            part.face(RED if abs(dx) < .35 else "b85e40", points)
        _arc(part, GOLD, outline, .013)
    _arc(part, "a6a36c", [(cx, cy-.075, z), (cx-.04, cy-.22, z),
                          (cx-.10, cy-.39, z)], .018)
    for row in range(2):
        for i in range(6):
            x = -4.35 + i*.417 + row*.07
            y = 1.31+row*.21
            path = [(x + .20*(1-cos(pi*j/10)),
                     y + .165*sin(pi*j/10), -2.756) for j in range(11)]
            _arc(part, TEAL if row == 0 else DARK_TEAL, path, .043)
            _arc(part, DARK_GOLD, [(X, Y+.040, Z+.01) for X, Y, Z in path], .015)


def _bench(part: Part) -> None:
    box = part.box
    box(TIMBER_DARK, (-1.33, .43, -2.62, 1.65, .99, -1.83), .025, "wood")
    for x in (-1.26, 1.45):
        for z in (-2.55, -1.90):
            box(TIMBER, (x-.063, .34, z-.067, x+.063, 1.09, z+.067), .018, "wood")
    for i in range(5):
        z = -2.68+i*.197
        box(TIMBER_LIGHT if i % 2 else TIMBER, (-1.40, 1.05, z, 1.71, 1.17, z+.181),
            .024, "wood")
    for x in (-1.15, .11, 1.30):
        box(TIMBER_LIGHT, (x, .65, -1.825, x+.26, .94, -1.785), .017, "wood")
        box(DARK_GOLD, (x+.08, .766, -1.782, x+.19, .802, -1.749), .008, "metal")
    for x in (.79, 1.21):
        for z in (-1.76, -1.48):
            box(TIMBER_DARK, (x-.037, .345, z-.037, x+.037, .65, z+.037), .012, "wood")
    box(TIMBER, (.70, .65, -1.84, 1.34, .76, -1.38), .028, "wood")


def _craft(part: Part) -> None:
    box, tube, ellipsoid = part.box, part.tube, part.ellipsoid
    # One framed swatch panel, one blank carving, paint pots and two tools.
    box(TIMBER_LIGHT, (.30, 1.177, -2.56, 1.37, 1.70, -2.465), .025, "wood")
    for i, color in enumerate((GOLD, RED, TEAL, CREAM)):
        x = .37+i*.229
        box(color, (x, 1.34, -2.461, x+.17, 1.58, -2.447), .004, "lacquer")
        box(DARK_GOLD, (x+.02, 1.262, -2.459, x+.156, 1.281, -2.442), .003)
    box(TIMBER_LIGHT, (-.46, 1.18, -2.43, -.08, 1.34, -2.12), .038, "wood")
    ellipsoid("c09561", (-.27, 1.34, -2.25), (.13, .095, .098), surface="wood")
    for i, color in enumerate((RED, TEAL, DARK_GOLD)):
        x = -1.20+i*.22
        tube(color, (x, 1.174, -2.31), (x, 1.33+i*.018, -2.31),
             .085, end_radius=.099, sides=10, surface="clay")
        tube(INK, (x, 1.33+i*.018, -2.31), (x, 1.345+i*.018, -2.31), .076, sides=10)
        tube(CREAM, (x-.01, 1.29, -2.32), (x+.061, 1.60+i*.04, -2.26),
             .017, end_radius=.010, sides=6, surface="wood")
    tube(TIMBER_LIGHT, (-.43, 1.20, -2.010), (-.14, 1.20, -1.956),
         .033, sides=7, surface="wood")
    tube("bbb7a5", (-.15, 1.20, -1.956), (.021, 1.195, -1.924),
         .023, end_radius=.012, sides=5, surface="metal")
    tube(TIMBER, (.26, 1.208, -1.985), (.42, 1.208, -2.164), .025, sides=6, surface="wood")
    tube(TIMBER_DARK, (.357, 1.225, -2.204), (.47, 1.225, -2.130), .046, sides=7, surface="wood")


def _lighting(part: Part) -> None:
    tube, ellipsoid = part.tube, part.ellipsoid
    x, z = -2.30, -1.73
    tube(INK, (x, 3.49, z), (x, 2.90, z), .026, sides=8, surface="metal")
    tube(DARK_GOLD, (x, 2.89, z), (x, 2.64, z),
         .103, end_radius=.32, sides=16, surface="metal")
    tube(GOLD, (x, 2.649, z), (x, 2.612, z), .321, end_radius=.286, sides=16, surface="metal")
    ellipsoid("ffd488", (x, 2.592, z), (.144, .105, .144), sides=14, surface="lacquer")
    # A nested clay vessel stands near the far post. The charcoal is opaque
    # geometry; this asset does not pretend to run a smoke simulation.
    x, z = 2.54, -1.35
    tube(DARK_RED, (x, .348, z), (x, .62, z), .192, end_radius=.31, sides=13, surface="clay")
    tube(RED, (x, .63, z), (x, .694, z), .317, end_radius=.313, sides=13, surface="clay")
    tube(INK, (x, .69, z), (x, .700, z), .265, sides=13)
    for dx, dz in ((.08, .06), (-.08, .11), (.018, -.077), (-.14, -.022)):
        ellipsoid("644337", (x+dx, .699, z+dz), (.067, .041, .060), sides=7, rings=4)
        ellipsoid("d67b40", (x+dx+.012, .725, z+dz), (.022, .011, .017), sides=6, rings=3)


def _courtyard(part: Part) -> None:
    box, tube = part.box, part.tube
    box("7b6557", (-5.34, -1.02, -3.88, 5.06, .24, -.83), .06, "stone")
    for row in range(5):
        z = -3.84 + row*.60
        for i in range(18):
            x = -5.31 + i*.573
            color = ("a27560", "b0846c", "b29076", "a37b66")[(i + row*3) % 4]
            box(color, (x, .244, z, x+.550, .344, z+.579), .018, "clay")

    # Cut stone arch around a side entrance. Each wedge has a front, back,
    # and deep inner return so the opening stays readable at grazing angles.
    box(STONE, (2.52, .344, -3.44, 3.04, 2.40, -3.11), .032, "stone")
    box(STONE, (4.60, .344, -3.44, 5.12, 2.40, -3.11), .032, "stone")
    box("877865", (2.54, 2.37, -3.52, 5.13, 2.54, -3.034), .028, "stone")
    cx, cy = 3.82, 1.71
    inner, outer = .79, 1.18
    for i in range(12):
        lo, hi = pi*i/12+.009, pi*(i+1)/12-.009
        at = lambda angle, radius, z: (cx+radius*cos(angle), cy+radius*sin(angle), z)
        q = [at(lo, inner, -3.06), at(lo, outer, -3.06),
             at(hi, outer, -3.06), at(hi, inner, -3.06)]
        r = [(x, y, -3.53) for x, y, _ in q]
        color = ("baa68b", "c6b59d", "ac987d")[i % 3]
        part.face(color, q, surface="stone")
        part.face(color, r[::-1], surface="stone")
        for j in range(4):
            k = (j + 1) % 4
            part.face(color, [q[k], q[j], r[j], r[k]], surface="stone")
    for x in (3.00, 4.58):
        for y in (.36, .70, 1.04, 1.38):
            box("c1ad8e", (x-.12, y, -3.48, x+.12, y+.313, -3.044), .023, "stone")
    tube("927158", (2.51, 2.94, -3.29), (5.16, 2.94, -3.29),
         .104, sides=8, surface="clay")


def _plants(part: Part) -> None:
    tube, ellipsoid = part.tube, part.ellipsoid
    for x, z, scale in [(4.26, -2.77, 1), (2.61, -2.63, .71)]:
        tube("985f4d", (x, .342, z), (x, .342+scale*.32, z),
             scale*.17, end_radius=scale*.225, sides=11, surface="clay")
        tube(DARK_GOLD, (x, .342+scale*.30, z), (x, .342+scale*.35, z),
             scale*.23, sides=11, surface="clay")
        tube(TIMBER_DARK, (x, .342+scale*.35, z), (x, .342+scale*.36, z),
             scale*.187, sides=11, surface="clay")
        for i in range(7):
            a = tau*i/7
            dx, dz = cos(a)*scale, sin(a)*scale
            y = .342+scale*(.73+.045*(i % 3))
            tube(DARK_TEAL, (x, .342+scale*.32, z), (x+dx*.28, y, z+dz*.28),
                 scale*.014, sides=5)
            ellipsoid(("5d7b57", "789265", "82985e")[i % 3],
                      (x+dx*.31, y, z+dz*.31), (scale*.15, scale*.075, scale*.13),
                      sides=8, rings=4)


def _pool_rim(part: Part) -> None:
    box = part.box
    box("8f7f6c", (-5.50, -1.04, -.87, -5.16, .24, 5.01), .036, "stone")
    box("8f7f6c", (4.93, -1.04, -.87, 5.28, .24, 5.01), .036, "stone")
    box("8f7f6c", (-5.5, -1.04, 4.83, 5.28, .24, 5.16), .034, "stone")
    for i in range(18):
        x = -5.45+i*.594
        color = ("a79577", "c0af8f", "ad9b83")[i % 3]
        box(color, (x, .225, -.99, x+.575, .35, -.64), .025, "stone")
        box(color, (x, .223, 4.87, x+.575, .344, 5.20), .025, "stone")
    for i in range(10):
        z = -.66+i*.557
        color = ("c0af8f", "ad9b83", "a79577")[i % 3]
        box(color, (-5.50, .218, z, -5.145, .346, z+.531), .024, "stone")
        box(color, (4.93, .218, z, 5.285, .346, z+.531), .024, "stone")
    for i in range(4):
        x = -4.25 + i*.425
        box("b2a185", (x, -.80, -.64, x+.401, -.25, -.215), .024, "stone")
        box("968976", (x, -.84, -.213, x+.401, -.52, .25), .022, "stone")
    # Small wooden blocking locates the puppet's dry end against the rim.
    box(TIMBER_DARK, (-2.94, .336, -.811, -2.45, .47, -.408), .024, "wood")
    box(TIMBER, (-2.61, .335, -.75, -2.34, .58, -.53), .019, "wood")


def _pool_tiles(part: Part) -> None:
    box = part.box
    box("3b635f", (-5.17, -.966, -.66, 4.96, -.85, 4.91), .016)
    colors = ("80a28d", "4e7c72", "61887e", "a3b095", "6b9889", "52766c")
    for row in range(12):
        for col in range(22):
            x, z = -5.154+col*.458, -.645+row*.461
            color = colors[(3*col+row+(col+row)%3) % len(colors)]
            box(color, (x, -.866, z, x+.437, -.816, z+.439), .018, "clay")
            if (col + 2*row) % 5 in (0, 1):
                cx, cz = x+.218, z+.219
                # Ceramic inlays, flush to the checkerboard surface.
                part.face("d6bc87", [(cx-.131, -.814, cz), (cx, -.814, cz+.107),
                                     (cx+.131, -.814, cz), (cx, -.814, cz-.107)])


def build_puppet() -> Scene:
    scene = Scene(
        "puppet-yard",
        "Water puppet maker’s yard",
        "puppet-yard",
        "A lacquered dragon bends off a timber workshop stage into a shallow tiled pool.",
    )
    _shelter(scene.part("shelter", "Workshop shelter", "Carved braces, exposed rafters and a tiled timber canopy."))
    _backdrop(scene.part("curtain", "Painted stage curtain", "A gilt lotus and wave border on folded red cloth."))
    _bench(scene.part("bench", "Workbench and stool", "Timber worktop, drawers and a low carving stool."))
    _craft(scene.part("craft-props", "Craft props", "Pigment pots, brushes, a color swatch and carving tools."))
    _lighting(scene.part("lamp-vessel", "Lamp and smoke vessel", "A hanging brass task light and a small clay charcoal vessel."))
    _courtyard(scene.part("courtyard", "Courtyard edge", "A terracotta stage and cut stone side entrance."))
    _plants(scene.part("potted-plants", "Potted plants", "Two clay planters frame the side entrance."))
    _pool_rim(scene.part("pool-rim", "Pool rim and steps", "Cut stone coping and a pair of submerged steps."))
    _pool_tiles(scene.part("pool-tiles", "Patterned pool bed", "An opaque ceramic grid with pale diamond inlays."))
    scene.water("pool-water", "Separate water surface", "The water layer refracts the tile grid and the submerged tail.",
                (-5.15, -.665, 4.95, 4.88))
    _dragon(scene)

    scene.lights.append(((-2.30, 2.565, -1.66), 5.2, (3.8, 1.80, .52)))
    return scene
