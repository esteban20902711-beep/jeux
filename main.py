import math
import random
import sys

from direct.showbase.ShowBase import ShowBase
from direct.showbase.ShowBaseGlobal import globalClock
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import (AmbientLight, DirectionalLight, Vec3, Vec4, Point2,
                          Point3, TextNode, CardMaker,
                          TransparencyAttrib, AntialiasAttrib, Fog, Quat,
                          WindowProperties)

import pybullet as p

import config as C
import sounds
from world import PhysicsWorld
from ragdoll import Ragdoll
from particles import ParticleSystem
from gore import GoreManager, PoolManager
from geometry import make_box, make_sphere
from weapons import build_sword, build_gun
from putil import add3, sub3, scale3, norm3, cross3, clamp, lerp, qinvrot

SWORD_IDLE = (-15, -12, 8)
SWORD_RAISE = (-60, -75, -10)
SWORD_SLAM = (40, 5, 15)

HELP_TEXT = (
    "COMMANDES\n"
    "  Clic gauche      : coup d'épée (tranchant)\n"
    "  E (maintenir)    : tir au pistolet (perforant)\n"
    "  Espace           : coup de poing (contondant)\n"
    "  F                : grenade (explosif)\n"
    "  Clic droit       : saisir / traîner un membre\n"
    "  Clic milieu      : orbiter la caméra\n"
    "  Molette          : zoom\n"
    "  Z Q S D / WASD   : déplacer la cible caméra\n"
    "  T                : faire apparaître un corps\n"
    "  R                : réinitialiser les corps\n"
    "  H                : afficher/masquer cette aide\n"
    "  Echap            : quitter"
)


class Game(ShowBase):
    def __init__(self):
        super().__init__()
        self.disableMouse()
        self.setBackgroundColor(0.055, 0.045, 0.05)
        try:
            props = WindowProperties()
            props.setTitle('CARNAGE 3D - bac a sable gore')
            props.setSize(1280, 720)
            self.win.requestProperties(props)
        except Exception:
            pass
        self.render.setAntialias(AntialiasAttrib.MAuto)
        fog = Fog('fog')
        fog.setColor(0.055, 0.045, 0.05)
        fog.setExpDensity(0.012)
        self.render.setFog(fog)
        amb = AmbientLight('amb')
        amb.setColor(Vec4(0.45, 0.42, 0.45, 1))
        self.render.setLight(self.render.attachNewNode(amb))
        sun = DirectionalLight('sun')
        sun.setColor(Vec4(0.95, 0.9, 0.85, 1))
        sun_np = self.render.attachNewNode(sun)
        sun_np.setHpr(-40, -60, 0)
        self.render.setLight(sun_np)

        self.world = PhysicsWorld()
        self.world.floor(C.ARENA_HALF)
        self.registry = {}
        self._build_arena()

        self.pools = PoolManager(self.render)
        self.blood = ParticleSystem(self.render, 2000, gravity=C.GRAVITY, drag=0.4,
                                    thickness=8, color=(0.45, 0.03, 0.03),
                                    life_default=2.2, floor_cb=self._blood_on_floor)
        self.mist = ParticleSystem(self.render, 900, gravity=-1.5, drag=2.2,
                                   thickness=4, color=(0.62, 0.06, 0.06),
                                   life_default=0.7)
        self.sparks = ParticleSystem(self.render, 700, gravity=-7.0, drag=0.5,
                                     thickness=4, color=(1.0, 0.6, 0.18),
                                     life_default=0.5, additive=True)
        self.smoke = ParticleSystem(self.render, 500, gravity=0.9, drag=1.5,
                                    thickness=13, color=(0.30, 0.28, 0.28),
                                    life_default=2.6)
        self.gore = GoreManager(self)
        self._init_audio()

        self.sword_t = -1.0
        self.gun_recoil = 0.0
        if self.camera is not None:
            self.sword_pivot = build_sword(self.camera)
            self.gun_node = build_gun(self.camera)
        else:
            self.sword_pivot = None
            self.gun_node = None
        self.cd_slash = 0.0
        self.cd_gun = 0.0
        self.cd_punch = 0.0
        self.cd_nade = 0.0

        self.anchor = self.world.add_box([0.01, 0.01, 0.01], [0, 0, -10], 0)
        self.world.mask_off(self.anchor)
        self.grab_cid = None
        self.grab_part = None
        self.grab_depth = 0.0

        self.keys = {}
        self._t_was = False
        self._r_was = False
        self.cam_yaw = 0.5
        self.cam_pitch = 0.42
        self.cam_dist = 8.5
        self.target = Vec3(0, 0, 1.0)
        self.middle_held = False
        self.last_mouse = None

        self.score = 0
        self.shake = 0.0
        self.flash_a = 0.0
        self.messages = []
        self.grenades = []
        self.gibs = []
        self.ragdolls = []

        self._setup_hud()
        self._bind()
        self._spawn_crates()
        self.spawn_ragdoll(Vec3(-0.8, 0, 0))
        self.spawn_ragdoll(Vec3(1.1, 0.7, 0))
        self.add_msg('Bienvenue dans CARNAGE 3D - H pour l\'aide')
        self.taskMgr.add(self.update, 'update')

    def _build_arena(self):
        floor_node = make_box(C.ARENA_HALF * 2, C.ARENA_HALF * 2, 0.4,
                              (0.16, 0.15, 0.16))
        floor_node.reparentTo(self.render)
        floor_node.setPos(0, 0, -0.2)
        line = (0.24, 0.23, 0.24)
        for i in range(-14, 15, 2):
            x = make_box(0.03, C.ARENA_HALF * 2, 0.004, line)
            x.reparentTo(self.render)
            x.setPos(i, 0, 0.002)
            y = make_box(C.ARENA_HALF * 2, 0.03, 0.004, line)
            y.reparentTo(self.render)
            y.setPos(0, i, 0.002)
        w = 15.0
        for hx, hy, px, py in [(w, 0.25, 0, w + 0.25), (w, 0.25, 0, -w - 0.25),
                               (0.25, w, w + 0.25, 0), (0.25, w, -w - 0.25, 0)]:
            body = self.world.add_box([hx, hy, 0.6], [px, py, 0.6], 0)
            node = make_box(hx * 2, hy * 2, 1.2, (0.30, 0.28, 0.30))
            node.reparentTo(self.render)
            node.setPos(px, py, 0.6)
            self.registry[body] = ('static', 0)

    def _spawn_crates(self):
        for _ in range(6):
            x = random.uniform(-6, 6)
            y = random.uniform(-6, 6)
            half = random.uniform(0.2, 0.3)
            body = self.world.add_box([half] * 3, [x, y, half + 0.1], 2.0)
            node = make_box(half * 2, half * 2, half * 2, (0.52, 0.38, 0.24))
            node.reparentTo(self.render)
            self.registry[body] = ('prop', node, 2.0, half)

    def _bind(self):
        for key in ['w', 'a', 's', 'd', 'q', 'e', 'f', 't', 'r', 'h', 'space',
                    'arrow_left', 'arrow_right', 'arrow_up', 'arrow_down']:
            self.accept(key, self.keys.__setitem__, [key, True])
            self.accept(key + '-up', self.keys.__setitem__, [key, False])
        self.accept('mouse1', self.on_slash)
        self.accept('mouse3', self.on_grab_start)
        self.accept('mouse3-up', self.on_grab_end)
        self.accept('mouse2', self._set_middle, [True])
        self.accept('mouse2-up', self._set_middle, [False])
        self.accept('wheel_up', self._wheel, [-0.8])
        self.accept('wheel_down', self._wheel, [0.8])
        self.accept('escape', sys.exit)

    def _set_middle(self, v):
        self.middle_held = v

    def _wheel(self, d):
        self.cam_dist = clamp(self.cam_dist + d, 2.5, 20.0)

    def _setup_hud(self):
        self.score_text = OnscreenText(text='', pos=(-1.32, 0.93), align=TextNode.ALeft,
                                       fg=(1, 0.85, 0.85, 1), scale=0.055, mayChange=True)
        self.log_text = OnscreenText(text='', pos=(-1.32, -0.82), align=TextNode.ALeft,
                                     fg=(1, 0.42, 0.42, 0.95), scale=0.045, mayChange=True)
        self.help_text = OnscreenText(text=HELP_TEXT, pos=(-1.32, 0.85), align=TextNode.ALeft,
                                      fg=(1, 1, 1, 0.95), scale=0.045, mayChange=True)
        self.help_text.hide()
        self.crosshair = OnscreenText(text='+', pos=(0, 0), scale=0.08,
                                      fg=(1, 0.4, 0.4, 0.8), mayChange=False)
        cm = CardMaker('flash')
        cm.setFrame(-1, 1, -1, 1)
        self.flash = self.render2d.attachNewNode(cm.generate())
        self.flash.setTransparency(TransparencyAttrib.M_alpha)
        self.flash.setColor(1, 0.25, 0.15, 0.0)
        self.help_shown = False

    def spawn_ragdoll(self, pos):
        if len(self.ragdolls) >= C.MAX_RAGDOLLS:
            self.add_msg('Limite de corps atteinte !')
            return
        self.ragdolls.append(Ragdoll(self, pos))

    def add_msg(self, text):
        self.messages.append([globalClock.getFrameTime(), text])
        if len(self.messages) > 6:
            self.messages.pop(0)

    def add_score(self, pts):
        self.score += pts

    def _blood_on_floor(self, pt):
        self.pools.add_pool(pt[0], pt[1], 0.7)

    def _init_audio(self):
        self.sounds = {}
        try:
            for name, path in sounds.generate_all().items():
                sfx = self.loader.loadSfx(path)
                if sfx is not None:
                    self.sounds[name] = sfx
        except Exception:
            self.sounds = {}

    def play(self, name, volume=1.0):
        sfx = self.sounds.get(name)
        if sfx is None:
            return
        try:
            sfx.setPlayRate(random.uniform(0.88, 1.12))
            sfx.setVolume(volume)
            sfx.play()
        except Exception:
            pass

    def mouse_ray(self):
        mw = self.mouseWatcherNode
        if mw is None or not mw.hasMouse():
            return None
        x = mw.getMouseX()
        y = mw.getMouseY()
        near = Point3()
        far = Point3()
        self.camLens.extrude(Point2(x, y), near, far)
        n = self.render.getRelativePoint(self.camera, near)
        f = self.render.getRelativePoint(self.camera, far)
        d = f - n
        d.normalize()
        return n, d

    def on_slash(self):
        if self.cd_slash > 0:
            return
        self.cd_slash = C.SLASH_CD
        self.sword_t = 0.0
        self.play('whoosh', 0.7)
        ray = self.mouse_ray()
        if ray is None:
            return
        origin, direction = ray
        end = origin + direction * C.SLASH_RANGE
        hit = self.world.ray(origin, end)
        if hit is None:
            return
        info = self.registry.get(hit['body'])
        if info is None or info[0] != 'part':
            self.sparks.spawn(hit['pos'], (0, 0, 1), 0.3, (1, 0.9, 0.5))
            return
        _, rd, part, mass = info
        dmg = C.DAMAGE['slash']['base'] + random.uniform(0, C.DAMAGE['slash']['jitter'])
        rd.apply_damage(part, dmg, 'slash', hit['pos'])
        self.play('squish', 0.8)
        self.world.impulse(hit['body'], scale3(direction, 2.5), mass)
        self.gore.blood_burst(hit['pos'], 26, 3.6)
        for _ in range(10):
            self.mist.spawn(hit['pos'],
                            (random.uniform(-2, 2), random.uniform(-2, 2), random.uniform(0.5, 2.5)))

    def shoot(self):
        if self.cd_gun > 0:
            return
        self.cd_gun = C.GUN_CD
        self.gun_recoil = 0.07
        self.play('shot', 0.9)
        ray = self.mouse_ray()
        if ray is None:
            return
        origin, direction = ray
        end = origin + direction * 60.0
        hit = self.world.ray(origin, end)
        if hit is None:
            return
        info = self.registry.get(hit['body'])
        self.sparks.spawn(hit['pos'], (0, 0, 1.5), 0.15, (1, 0.8, 0.3))
        if info is None or info[0] != 'part':
            return
        _, rd, part, mass = info
        dmg = C.DAMAGE['pierce']['base'] + random.uniform(0, C.DAMAGE['pierce']['jitter'])
        if part.kind == 'tête':
            dmg *= C.HEADSHOT_MULT
        rd.apply_damage(part, dmg, 'pierce', hit['pos'])
        self.world.impulse(hit['body'], scale3(direction, 2.0), mass)
        self.gore.blood_burst(hit['pos'], 14, 2.6)
        self.play('squish', 0.6)

    def punch(self):
        if self.cd_punch > 0:
            return
        self.cd_punch = C.PUNCH_CD
        self.shake = min(1.0, self.shake + 0.06)
        ray = self.mouse_ray()
        if ray is None:
            return
        origin, direction = ray
        end = origin + direction * C.PUNCH_RANGE
        hit = self.world.ray(origin, end)
        if hit is None:
            return
        info = self.registry.get(hit['body'])
        if info is None or info[0] != 'part':
            return
        _, rd, part, mass = info
        dmg = C.DAMAGE['blunt']['base'] + random.uniform(0, C.DAMAGE['blunt']['jitter'])
        rd.apply_damage(part, dmg, 'blunt', hit['pos'])
        self.world.impulse(hit['body'], scale3(direction, C.DAMAGE['blunt']['impulse']),
                           mass, spin_at=hit['pos'])
        self.play('thud', 0.85)
        if part.kind == 'tête' and random.random() < C.BLUNT_DECAP_CHANCE:
            joint = rd.joints.get('nuque') or rd.joints.get('cou')
            if joint is not None and not joint.severed:
                rd.sever(joint)
                self.add_msg('Coup fatal !')
        else:
            self.gore.blood_burst(hit['pos'], 8, 1.8)

    def throw_nade(self):
        if self.cd_nade > 0:
            return
        self.cd_nade = C.GRENADE_CD
        ray = self.mouse_ray()
        if ray is None:
            origin, direction = (0, 0, 1.5), (0, 1, 0)
        else:
            origin, direction = ray
        origin = (origin[0], origin[1], origin[2])
        direction = (direction[0], direction[1], direction[2])
        body = self.world.add_sphere(0.07, add3(origin, scale3(direction, 0.4)), 0.6)
        node = make_sphere(0.07, (0.18, 0.28, 0.14), rings=6, segs=8)
        node.reparentTo(self.render)
        vel = add3(scale3(direction, C.GRENADE_THROW_SPEED), (0, 0, 2.5))
        self.world.set_velocity(body, vel)
        self.grenades.append({'body': body, 'node': node, 'fuse': C.GRENADE_FUSE})

    def explode(self, center, radius=C.EXPLOSION_RADIUS,
                strength=C.EXPLOSION_STRENGTH):
        self.shake = min(1.0, self.shake + 0.8)
        self.flash_a = 0.55
        self.play('boom', 1.0)
        for _ in range(C.SMOKE_PUFFS):
            self.smoke.spawn((center[0] + random.uniform(-0.3, 0.3),
                              center[1] + random.uniform(-0.3, 0.3),
                              center[2] + random.uniform(0, 0.4)),
                             (random.uniform(-0.8, 0.8), random.uniform(-0.8, 0.8),
                              random.uniform(0.4, 1.6)),
                             life=random.uniform(1.6, 3.2),
                             color=(random.uniform(0.2, 0.38),) * 3)
        for _ in range(90):
            vel = (random.uniform(-1, 1) * 6, random.uniform(-1, 1) * 6,
                   random.uniform(0.5, 1.5) * 6)
            self.sparks.spawn(center, vel, life=random.uniform(0.25, 0.6),
                              color=(1.0, random.uniform(0.4, 0.7), 0.1))
        for body, info in list(self.registry.items()):
            pos, _ = self.world.pose(body)
            d = math.dist(pos, center)
            if d > radius:
                continue
            fall = 1.0 - d / radius
            direction = norm3(add3(sub3(pos, center), (0, 0, 0.35)))
            if info[0] == 'part':
                _, rd, part, mass = info
                imp = scale3(direction, strength * fall * mass)
                self.world.impulse(body, imp, mass, spin_at=center)
                dmg = C.DAMAGE['explosion']['base'] * (fall ** 1.2)
                rd.apply_damage(part, dmg, 'explosion', pos)
                self.gore.blood_burst(pos, int(20 * fall) + 5, 3.5 * fall + 1)
            elif info[0] in ('prop', 'gib'):
                node, mass = info[1], info[2]
                imp = scale3(direction, strength * fall * mass)
                self.world.impulse(body, imp, mass, spin_at=center)

    def spawn_gibs(self, pos, n=4):
        for _ in range(n):
            half = random.uniform(0.02, 0.055)
            offset = (random.uniform(-0.1, 0.1), random.uniform(-0.1, 0.1),
                      random.uniform(0, 0.1))
            body = self.world.add_box([half] * 3, add3(pos, offset), 0.25)
            vel = (random.uniform(-1, 1) * 4, random.uniform(-1, 1) * 4,
                   random.uniform(1, 4))
            self.world.set_velocity(body, vel,
                                    (random.uniform(-8, 8), random.uniform(-8, 8),
                                     random.uniform(-8, 8)))
            node = make_box(half * 2, half * 2, half * 2,
                            (random.uniform(0.3, 0.5), 0.02, 0.02))
            node.reparentTo(self.render)
            self.registry[body] = ('gib', node, 0.25, half)
            self.gibs.append({'body': body, 'node': node,
                              'expire': globalClock.getFrameTime() + C.MAX_GIB_LIFE})

    def on_grab_start(self):
        ray = self.mouse_ray()
        if ray is None or self.grab_cid is not None:
            return
        origin, direction = ray
        end = origin + direction * 20.0
        hit = self.world.ray(origin, end)
        if hit is None:
            return
        info = self.registry.get(hit['body'])
        if info is None or info[0] != 'part':
            return
        _, rd, part, mass = info
        pos, quat = self.world.pose(hit['body'])
        rel = sub3(hit['pos'], pos)
        local = qinvrot(quat, rel)
        self.grab_depth = math.dist(origin, hit['pos'])
        self.grab_part = part
        cid = p.createConstraint(hit['body'], -1, self.anchor, -1,
                                 p.JOINT_POINT2POINT, jointAxis=[0, 0, 1],
                                 parentFramePosition=list(local),
                                 childFramePosition=[0, 0, 0])
        p.changeConstraint(cid, maxForce=350)
        self.grab_cid = cid
        part.node.setColorScale(1.4, 0.55, 0.55, 1)

    def on_grab_end(self):
        if self.grab_cid is not None:
            self.world.remove_constraint(self.grab_cid)
            self.grab_cid = None
        if self.grab_part is not None:
            self.grab_part.node.clearColorScale()
            self.grab_part = None

    def _update_grab(self):
        if self.grab_cid is None:
            return
        ray = self.mouse_ray()
        if ray is None:
            return
        origin, direction = ray
        target = origin + direction * self.grab_depth
        p.resetBasePositionAndOrientation(self.anchor, list(target), [0, 0, 0, 1])

    def _update_weapons(self, dt):
        self.cd_slash = max(0.0, self.cd_slash - dt)
        self.cd_gun = max(0.0, self.cd_gun - dt)
        self.cd_punch = max(0.0, self.cd_punch - dt)
        self.cd_nade = max(0.0, self.cd_nade - dt)
        if self.keys.get('e'):
            self.shoot()
        if self.keys.get('space'):
            self.punch()
        if self.keys.get('f'):
            self.throw_nade()
        if self.gun_recoil > 0 and self.gun_node is not None:
            self.gun_recoil = max(0.0, self.gun_recoil - dt * 0.5)
            self.gun_node.setPos(0.34, 0.6 - self.gun_recoil, -0.32)
        if self.sword_t >= 0 and self.sword_pivot is not None:
            self.sword_t += dt
            t = self.sword_t / 0.28
            if t >= 1.0:
                self.sword_t = -1.0
                self.sword_pivot.setHpr(*SWORD_IDLE)
            elif t < 0.3:
                k = t / 0.3
                self.sword_pivot.setHpr(lerp(SWORD_IDLE[0], SWORD_RAISE[0], k),
                                        lerp(SWORD_IDLE[1], SWORD_RAISE[1], k),
                                        lerp(SWORD_IDLE[2], SWORD_RAISE[2], k))
            else:
                k = (t - 0.3) / 0.7
                self.sword_pivot.setHpr(lerp(SWORD_RAISE[0], SWORD_SLAM[0], k),
                                        lerp(SWORD_RAISE[1], SWORD_SLAM[1], k),
                                        lerp(SWORD_RAISE[2], SWORD_SLAM[2], k))

    def _update_grenades(self, dt):
        now = globalClock.getFrameTime()
        keep = []
        for g in self.grenades:
            g['fuse'] -= dt
            pos, quat = self.world.pose(g['body'])
            g['node'].setPos(*pos)
            g['node'].setQuat(Quat(quat[3], quat[0], quat[1], quat[2]))
            blink = 1.0 + 0.8 * math.sin(now * 25.0)
            g['node'].setColorScale(blink, 1, 1, 1)
            if g['fuse'] <= 0:
                self.explode(pos)
                self.world.remove(g['body'])
                g['node'].removeNode()
            else:
                keep.append(g)
        self.grenades = keep

    def _update_gibs(self, dt):
        now = globalClock.getFrameTime()
        keep = []
        for g in self.gibs:
            pos, quat = self.world.pose(g['body'])
            g['node'].setPos(*pos)
            g['node'].setQuat(Quat(quat[3], quat[0], quat[1], quat[2]))
            if random.random() < dt * 8:
                self.blood.spawn(pos, (random.uniform(-0.3, 0.3),
                                       random.uniform(-0.3, 0.3),
                                       random.uniform(-0.5, 0.1)), 1.2)
            if now >= g['expire']:
                self.world.remove(g['body'])
                g['node'].removeNode()
                self.registry.pop(g['body'], None)
            else:
                keep.append(g)
        self.gibs = keep

    def _update_props(self):
        for body, info in self.registry.items():
            if info[0] in ('prop', 'gib'):
                pos, quat = self.world.pose(body)
                info[1].setPos(*pos)
                info[1].setQuat(Quat(quat[3], quat[0], quat[1], quat[2]))

    def _update_camera(self, dt):
        if self.camera is None:
            return
        if self.keys.get('arrow_left'):
            self.cam_yaw += 1.8 * dt
        if self.keys.get('arrow_right'):
            self.cam_yaw -= 1.8 * dt
        if self.keys.get('arrow_up'):
            self.cam_pitch = clamp(self.cam_pitch + 1.2 * dt, 0.05, 1.35)
        if self.keys.get('arrow_down'):
            self.cam_pitch = clamp(self.cam_pitch - 1.2 * dt, 0.05, 1.35)
        mw = self.mouseWatcherNode
        if mw is not None and mw.hasMouse():
            mx = mw.getMouseX()
            my = mw.getMouseY()
            if self.middle_held and self.last_mouse is not None:
                self.cam_yaw -= (mx - self.last_mouse[0]) * 3.0
                self.cam_pitch = clamp(self.cam_pitch + (my - self.last_mouse[1]) * 2.0,
                                       0.05, 1.35)
            self.last_mouse = (mx, my)
        speed = 5.0 * dt
        fwd = (-math.sin(self.cam_yaw), -math.cos(self.cam_yaw))
        right = (-math.cos(self.cam_yaw), math.sin(self.cam_yaw))
        if self.keys.get('w'):
            self.target += Vec3(fwd[0] * speed, fwd[1] * speed, 0)
        if self.keys.get('s'):
            self.target -= Vec3(fwd[0] * speed, fwd[1] * speed, 0)
        if self.keys.get('d'):
            self.target += Vec3(right[0] * speed, right[1] * speed, 0)
        if self.keys.get('a'):
            self.target -= Vec3(right[0] * speed, right[1] * speed, 0)
        self.target.setX(clamp(self.target.getX(), -13, 13))
        self.target.setY(clamp(self.target.getY(), -13, 13))
        self.target.setZ(clamp(self.target.getZ(), 0.3, 6))
        cp = math.cos(self.cam_pitch)
        off = Vec3(math.sin(self.cam_yaw) * cp, math.cos(self.cam_yaw) * cp,
                   math.sin(self.cam_pitch)) * self.cam_dist
        self.camera.setPos(self.target + off)
        self.camera.lookAt(self.target)
        if self.shake > 0.001:
            self.camera.setPos(self.camera.getPos() + Vec3(
                random.uniform(-1, 1) * self.shake * 0.25,
                random.uniform(-1, 1) * self.shake * 0.25,
                random.uniform(-1, 1) * self.shake * 0.25))
            self.shake *= math.exp(-5.0 * dt)

    def _update_hud(self, dt):
        self.score_text.setText('Score : %d    Corps : %d' % (self.score, len(self.ragdolls)))
        now = globalClock.getFrameTime()
        lines = [m[1] for m in self.messages if now - m[0] < 6.0]
        self.log_text.setText('\n'.join(lines))
        if self.flash_a > 0:
            self.flash_a = max(0.0, self.flash_a - dt * 1.8)
            self.flash.setColor(1, 0.25, 0.15, self.flash_a)

    def reset_ragdolls(self):
        for rd in self.ragdolls:
            rd.destroy()
        self.ragdolls = []
        for node, _vol in self.pools.cells.values():
            node.removeNode()
        self.pools.cells.clear()
        self.spawn_ragdoll(Vec3(-0.8, 0, 0))
        self.spawn_ragdoll(Vec3(1.1, 0.7, 0))
        self.add_msg('Nouveaux corps deployes')

    def update(self, task):
        dt = min(globalClock.getDt(), 0.05)
        if self.keys.get('t') and not self._t_was:
            self.spawn_ragdoll(Vec3(random.uniform(-3, 3), random.uniform(-3, 3), 2))
        self._t_was = self.keys.get('t')
        if self.keys.get('r') and not self._r_was:
            self.reset_ragdolls()
        self._r_was = self.keys.get('r')
        if self.keys.get('h') and not getattr(self, '_h_was', False):
            self.help_shown = not self.help_shown
            if self.help_shown:
                self.help_text.show()
            else:
                self.help_text.hide()
        self._h_was = self.keys.get('h')
        self.world.step(dt)
        for rd in self.ragdolls:
            rd.update(dt)
        self._update_props()
        self.gore.update(dt)
        self.blood.update(dt)
        self.mist.update(dt)
        self.sparks.update(dt)
        self.smoke.update(dt)
        self._update_weapons(dt)
        self._update_grenades(dt)
        self._update_gibs(dt)
        self._update_grab()
        self._update_camera(dt)
        self._update_hud(dt)
        return task.cont


def main():
    Game().run()


if __name__ == '__main__':
    main()
