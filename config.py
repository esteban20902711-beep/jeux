GRAVITY = -9.8
ARENA_HALF = 15.0
PHYS_STEP = 1.0 / 120.0
SOLVER_ITERATIONS = 100

JOINT_MAX_FORCE = 1500.0
TONE_SHOCK = 0.7
MIN_TONE = 0.3
BODY_LIN_DAMP = 0.1
BODY_ANG_DAMP = 0.2

PART_HP = {
    'tête': 60.0,
    'cou': 40.0,
    'torse': 220.0,
    'abdomen': 160.0,
    'bassin': 220.0,
    'bras haut': 70.0,
    'avant-bras': 55.0,
    'main': 30.0,
    'cuisse': 100.0,
    'jambe': 70.0,
    'pied': 35.0,
}

JOINT_HP = {
    'nuque': 45.0,
    'cou': 50.0,
    'colonne': 120.0,
    'taille': 140.0,
    'épaule': 65.0,
    'coude': 50.0,
    'poignet': 30.0,
    'hanche': 110.0,
    'genou': 85.0,
    'cheville': 35.0,
}

DAMAGE = {
    'slash': {'base': 34.0, 'jitter': 12.0, 'joint_mult': 1.5, 'impulse': 2.5},
    'pierce': {'base': 18.0, 'jitter': 6.0, 'joint_mult': 1.2, 'impulse': 2.0},
    'blunt': {'base': 12.0, 'jitter': 4.0, 'joint_mult': 0.8, 'impulse': 6.5},
    'explosion': {'base': 95.0, 'jitter': 0.0, 'joint_mult': 1.3, 'impulse': 24.0},
}

HEADSHOT_MULT = 1.8
BLUNT_DECAP_CHANCE = 0.25
EXPLOSION_RADIUS = 3.6
EXPLOSION_STRENGTH = 24.0
SMOKE_PUFFS = 45

SLASH_CD = 0.35
GUN_CD = 0.16
PUNCH_CD = 0.4
GRENADE_CD = 0.9
GRENADE_FUSE = 2.0
GRENADE_THROW_SPEED = 9.0

SLASH_RANGE = 4.6
PUNCH_RANGE = 2.6

SCORE_SEVER = 25
SCORE_DECAP = 75

MAX_RAGDOLLS = 8
MAX_GIB_LIFE = 12.0
