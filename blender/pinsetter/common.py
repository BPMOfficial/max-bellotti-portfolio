"""Dimensions (metres), timeline (seconds) and motion laws for the pinsetter.

Blender axes: +X right, +Y towards the pit, +Z up. The glTF exporter turns
that into X right, Y up, player's end towards +Z.
"""
import math

FPS = 30
T = 17.5
FRAMES = int(T * FPS)

LANE = 0.30            # height of the lane surface above the floor
LANE_HW = 0.527        # half width of the lane
GUT = 0.762            # outer edge of the gutters = inner face of kickbacks
DECK_END = 0.56        # tail plank, the pit starts here
LANE_START = -2.60
PIT_Z = 0.15           # carpet surface
CUSHION_Y = 1.05       # front face of the pit cushion

S = 0.3048
R = S * math.sqrt(3) / 2
ROWS = [-1.5 * R, -0.5 * R, 0.5 * R, 1.5 * R]
SPOTS = [(0, ROWS[0]),
         (-S / 2, ROWS[1]), (S / 2, ROWS[1]),
         (-S, ROWS[2]), (0, ROWS[2]), (S, ROWS[2]),
         (-1.5 * S, ROWS[3]), (-S / 2, ROWS[3]), (S / 2, ROWS[3]), (1.5 * S, ROWS[3])]
ROW_OF = [0, 1, 1, 2, 2, 2, 3, 3, 3, 3]

PIN_H = 0.381
PIN_COM = 0.147        # centre of gravity above the base (mesh origin)
BALL_R = 0.1085

# pin silhouette: height, radius (regulation profile, inches)
PIN_PROFILE = [(0, .94), (.15, 1.03), (.75, 1.414), (2.25, 1.955), (3.375, 2.255),
               (4.5, 2.383), (5.875, 2.281), (7.25, 1.85), (8.625, 1.24), (9.375, .982),
               (10, .8985), (10.875, .93), (11.75, 1.047), (12.625, 1.213), (13.5, 1.2735),
               (14.1, 1.17), (14.55, .93), (14.85, .57), (15.0, 0)]
PIN_PROFILE = [(h * .0254, r * .0254) for h, r in PIN_PROFILE]

# --- table: z is the underside of the cast frame -------------------------
TBL_UP = 0.92
TBL_GRIP = LANE + 0.20
TBL_SET = LANE + 0.003
FRAME_T = 0.035
CUP_H = 0.297          # cup pivot above the frame underside
CUP_A = 0.290          # cup pivot above the pin base, along the pin

# --- sweep ---------------------------------------------------------------
SW_PIV_Z = 0.98
SW_LEN = 0.58           # pivot to the middle of the board
SW_H = 0.18
SW_GUARD = -0.86
SW_BACK = 0.545
SW_UP = math.radians(88)

# --- elevator ------------------------------------------------------------
WH_C = (0.0, 1.36, 0.88)
WH_R = 0.72            # pin centre radius
POCKETS = 14
WH_TURNS = 2
DT = T / (POCKETS * WH_TURNS)   # time for one pocket to pass
PIN_WY = 1.32

# --- distributor ---------------------------------------------------------
ARM_Y = 1.05
BELT1 = 1.435          # belt surface, fixed section
BELT2 = 1.420
CARPET_V = 0.48


def clamp(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def ease(t, a, b):
    x = clamp((t - a) / (b - a))
    return x * x * x * (x * (6 * x - 15) + 10)


def track(t, keys):
    """keys: [(t0, v0), (t1, v1), ...] eased between, held outside."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b:
            return va if va == vb else va + (vb - va) * ease(t, a, b)
    return keys[-1][1]


# ---- stage times ----------------------------------------------------------
LAUNCH1, LAUNCH2 = 0.25, 8.20
BALL_Y0 = -2.40
BALL_V = 5.6
BALL_RAMP = 0.30
GRIP = 3.10
LIFT1 = 3.35
SWEEP1 = (4.15, 5.05, 5.70)
SPOT_DOWN = 6.45
RELEASE = 6.70
SWEEP2 = (10.35, 11.25, 11.85)
SET = 12.95
SET_REL = 13.20


def table_z(t):
    return track(t, [(2.30, TBL_UP), (GRIP, TBL_GRIP), (LIFT1, TBL_GRIP), (4.10, TBL_UP),
                     (5.70, TBL_UP), (SPOT_DOWN, TBL_GRIP), (RELEASE, TBL_GRIP), (7.45, TBL_UP),
                     (11.90, TBL_UP), (SET, TBL_SET), (SET_REL + .05, TBL_SET), (14.20, TBL_UP)])


def jaws(t):
    """0 open, 1 closed."""
    return track(t, [(GRIP, 0), (LIFT1 - .03, 1), (SPOT_DOWN + .02, 1), (RELEASE, 0)])


def cup_angle(t):
    """0 pin lying in the cup, pi/2 pin upright."""
    return math.pi / 2 * track(t, [(11.95, 0), (12.80, 1), (14.15, 1), (14.65, 0)])


def sweep_y(t):
    a, b, c = SWEEP1
    d, e, f = SWEEP2
    return track(t, [(a, SW_GUARD), (b, SW_BACK), (b + .05, SW_BACK), (c, SW_GUARD),
                     (d, SW_GUARD), (e, SW_BACK), (e + .05, SW_BACK), (f, SW_GUARD)])


def sweep_a(t):
    return SW_UP * track(t, [(1.65, 1), (2.15, 0), (7.10, 0), (7.65, 1),
                             (9.70, 1), (10.20, 0), (14.20, 0), (14.75, 1)])


# deliveries of the distributor: (time of release, spot index)
FEED_T = [0.95, 2.02, 4.50, 5.50, 7.85, 8.92, 9.99, 11.08, 15.35, 16.55]
FEED_CUP = [4, 5, 3, 6, 7, 8, 9, 2, 0, 1]     # the last two are the cups already full at t=0


def ball_run(t, launch):
    """distance rolled t seconds into the cycle: ramps up, then constant speed."""
    u = max(0.0, t - launch)
    if u < BALL_RAMP:
        return BALL_V * u * u / (2 * BALL_RAMP)
    return BALL_V * (u - BALL_RAMP / 2)


def sweep_bar(t):
    """(y, z, angle) of the middle of the sweep board."""
    a = sweep_a(t)
    return sweep_y(t) - math.sin(a) * SW_LEN, SW_PIV_Z - math.cos(a) * SW_LEN, a
