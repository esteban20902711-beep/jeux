import math
import random

import pybullet as p
from panda3d.core import Quat

import config as C
from geometry import make_box, make_sphere, make_capsule
from putil import qrot, add3, sub3, scale3, norm3, clamp

SKIN = (0.82, 0.66, 0.54)
SHIRT = (0.78, 0.80, 0.84)
SHIRT2 = (0.70, 0.74, 0.80)
PANTS = (0.23, 0.26, 0.42)
SHOE = (0.12, 0.12, 0.14)
HAIR = (0.16, 0.10, 0.07)
EYE = (0.05, 0.05, 0.08)
GORE_RED = (0.45, 0.03, 0.03)


class Part:
    __slots__ = ('key', 'kind', 'side', 'body', 'node', 'hp', 'max_hp',
                 'mass', 'radius', 'severed', 'joints', 'soak')

    def __init__(self, key, kind, side, body, node, hp, mass, radius):
        self.key = key
        self.kind = kind
        self.side = side
        self.body = body
        self.node = node
        self.hp = hp
        self.max_hp = hp
        self.mass = mass
        self.radius = radius
        self.severed = False
        self.joints = []
        self.soak = 0.0


class Joint:
    __slots__ = ('name', 'cids', 'parent', 'child', 'ap', 'ac', 'hp',
                 'max_hp', 'severed')

    def __init__(self, name, parent, child, ap, ac, hp, cids):
        self.name = name
        self.parent = parent
        self.child = child
        self.ap = ap
        self.ac = ac
        self.hp = hp
        self.max_hp = hp
        self.severed = False
        self.cids = cids


class Ragdoll:
    def __init__(self, game, pos):
        self.game = game
        self.world = game.world
        self.root = game.render.attachNewNode('ragdoll')
        self.parts = {}
        self.joints = {}
        self.caps = []
        self.tone = 1.0
        self._build(tuple(pos))

    def _mk_part(self, key, kind, side, shape, offset, mass, color, hp):
        pos = add3(self._origin, offset)
        if shape[0] == 'box':
            hx, hy, hz = shape[1]
            body = self.world.add_box(shape[1], pos, mass)
            node = make_box(hx * 2, hy * 2, hz * 2, color)
            radius = max(hx, hy, hz)
        elif shape[0] == 'sph':
            body = self.world.add_sphere(shape[1], pos, mass)
            node = make_sphere(shape[1], color)
            radius = shape[1]
        else:
            body = self.world.add_capsule(shape[1], shape[2], pos, mass)
            node = make_capsule(shape[1], shape[2], color)
            radius = shape[1]
        node.reparentTo(self.root)
        part = Part(key, kind, side, body, node, hp, mass, radius)
        self.parts[key] = part
        self.game.registry[body] = ('part', self, part, mass)
        return part

    def _build(self, origin):
        self._origin = origin
        parts = {}
        parts['bassin'] = self._mk_part('bassin', 'bassin', None,
                                        ('box', [0.15, 0.10, 0.09]),
                                        (0, 0, 0.95), 2.2, PANTS,
                                        C.PART_HP['bassin'])
        parts['abdomen'] = self._mk_part('abdomen', 'abdomen', None,
                                         ('box', [0.14, 0.10, 0.10]),
                                         (0, 0, 1.14), 2.5, SHIRT2,
                                         C.PART_HP['abdomen'])
        parts['torse'] = self._mk_part('torse', 'torse', None,
                                       ('box', [0.17, 0.11, 0.15]),
                                       (0, 0, 1.39), 4.0, SHIRT,
                                       C.PART_HP['torse'])
        parts['cou'] = self._mk_part('cou', 'cou', None,
                                     ('cap', 0.05, 0.06),
                                     (0, 0, 1.62), 0.3, SKIN,
                                     C.PART_HP['cou'])
        parts['tête'] = self._mk_part('tête', 'tête', None,
                                      ('sph', 0.13),
                                      (0, 0, 1.84), 1.2, SKIN,
                                      C.PART_HP['tête'])
        self._dress_head(parts['tête'])
        for side, sx in (('gauche', -1), ('droite', 1)):
            parts['bras_haut_' + side] = self._mk_part(
                'bras_haut_' + side, 'bras haut', side,
                ('cap', 0.055, 0.26), (0.17 * sx, 0, 1.305), 0.9,
                SHIRT, C.PART_HP['bras haut'])
            parts['avant_bras_' + side] = self._mk_part(
                'avant_bras_' + side, 'avant-bras', side,
                ('cap', 0.05, 0.22), (0.17 * sx, 0, 0.96), 0.6,
                SKIN, C.PART_HP['avant-bras'])
            parts['main_' + side] = self._mk_part(
                'main_' + side, 'main', side,
                ('box', [0.04, 0.025, 0.08]), (0.17 * sx, 0, 0.72), 0.25,
                SKIN, C.PART_HP['main'])
            parts['cuisse_' + side] = self._mk_part(
                'cuisse_' + side, 'cuisse', side,
                ('cap', 0.075, 0.30), (0.10 * sx, 0, 0.635), 1.3,
                PANTS, C.PART_HP['cuisse'])
            parts['jambe_' + side] = self._mk_part(
                'jambe_' + side, 'jambe', side,
                ('cap', 0.06, 0.22), (0.10 * sx, 0, 0.24), 0.8,
                SKIN, C.PART_HP['jambe'])
            parts['pied_' + side] = self._mk_part(
                'pied_' + side, 'pied', side,
                ('box', [0.05, 0.12, 0.035]), (0.10 * sx, 0.03, 0.035), 0.35,
                SHOE, C.PART_HP['pied'])

        hinge_x = (0.03, 0, 0)
        twist_y = (0, 0.04, 0)
        jdefs = [
            ('taille', 'bassin', 'abdomen', (0, 0, 0.09), (0, 0, -0.10),
             C.JOINT_HP['taille'], twist_y),
            ('colonne', 'abdomen', 'torse', (0, 0, 0.10), (0, 0, -0.15),
             C.JOINT_HP['colonne'], twist_y),
            ('cou', 'torse', 'cou', (0, 0, 0.15), (0, 0, -0.08),
             C.JOINT_HP['cou'], twist_y),
            ('nuque', 'cou', 'tête', (0, 0, 0.08), (0, 0, -0.14),
             C.JOINT_HP['nuque'], twist_y),
        ]
        for side, sx in (('gauche', -1), ('droite', 1)):
            jdefs += [
                ('épaule ' + side, 'torse', 'bras_haut_' + side,
                 (0.17 * sx, 0, 0.10), (0, 0, 0.185), C.JOINT_HP['épaule'], None),
                ('coude ' + side, 'bras_haut_' + side, 'avant_bras_' + side,
                 (0, 0, -0.185), (0, 0, 0.16), C.JOINT_HP['coude'], hinge_x),
                ('poignet ' + side, 'avant_bras_' + side, 'main_' + side,
                 (0, 0, -0.16), (0, 0, 0.08), C.JOINT_HP['poignet'], None),
                ('hanche ' + side, 'bassin', 'cuisse_' + side,
                 (0.10 * sx, 0, -0.09), (0, 0, 0.225), C.JOINT_HP['hanche'], None),
                ('genou ' + side, 'cuisse_' + side, 'jambe_' + side,
                 (0, 0, -0.225), (0, 0, 0.17), C.JOINT_HP['genou'], hinge_x),
                ('cheville ' + side, 'jambe_' + side, 'pied_' + side,
                 (0, 0, -0.17), (0, -0.03, 0.035), C.JOINT_HP['cheville'], hinge_x),
            ]
        for name, pa, ca, ap, ac, hp, offset in jdefs:
            parent = self.parts[pa]
            child = self.parts[ca]
            if offset is None:
                cids = [self.world.constraint(parent.body, ap, child.body, ac)]
            else:
                cids = self.world.constraint_hinge(parent.body, ap,
                                                   child.body, ac, offset)
            joint = Joint(name, parent, child, ap, ac, hp, cids)
            parent.joints.append(joint)
            child.joints.append(joint)
            self.joints[name] = joint
            self.world.disable_pair(parent.body, child.body)

    def _dress_head(self, part):
        hair = make_sphere(0.135, HAIR, rings=6, segs=8, stretch_z=0.7)
        hair.reparentTo(part.node)
        hair.setPos(0, -0.005, 0.045)
        for ex in (-0.045, 0.045):
            eye = make_sphere(0.018, EYE, rings=4, segs=6, stretch_z=0.6)
            eye.reparentTo(part.node)
            eye.setPos(ex, 0.115, 0.02)

    def anchor_world(self, body, local):
        pos, quat = self.world.pose(body)
        return add3(pos, qrot(quat, local))

    def apply_damage(self, part, dmg, kind, hit_pos):
        if part.severed:
            self.game.gore.blood_burst(hit_pos, 6, 1.4)
            return
        part.hp -= dmg
        part.soak = min(1.0, part.soak + dmg / (2.0 * part.max_hp))
        mult = C.DAMAGE[kind]['joint_mult']
        for joint in part.joints:
            if not joint.severed:
                joint.hp -= dmg * mult
                if joint.hp <= 0:
                    self.sever(joint)
                    return
        self._tint(part)
        if part.hp <= 0:
            for joint in part.joints:
                if not joint.severed:
                    self.sever(joint)
                    return

    def sever(self, joint):
        if joint.severed:
            return
        for cid in joint.cids:
            self.world.remove_constraint(cid)
        joint.severed = True
        joint.child.severed = True
        self._add_cap(joint.parent, joint.ap, joint.parent.radius)
        self._add_cap(joint.child, joint.ac, joint.child.radius)
        stump = self.anchor_world(joint.child.body, joint.ac)
        for part in self.parts.values():
            if part.severed:
                continue
            pos, _ = self.world.pose(part.body)
            if math.dist(pos, stump) < 0.6:
                part.soak = min(1.0, part.soak + 0.35)
                self._tint(part)
        self.tone = max(C.MIN_TONE, self.tone * C.TONE_SHOCK)
        for j in self.joints.values():
            if not j.severed:
                for cid in j.cids:
                    self.world.set_joint_force(cid, C.JOINT_MAX_FORCE * self.tone)
        self.game.gore.on_sever(self, joint)

    def _add_cap(self, part, local, radius):
        node = make_sphere(radius * 0.95, GORE_RED, rings=6, segs=8, stretch_z=0.5)
        node.reparentTo(self.root)
        self.caps.append((part.body, local, node))

    def _tint(self, part):
        ratio = clamp(1.0 - part.hp / part.max_hp, 0.0, 1.0)
        soak = part.soak
        part.node.setColorScale(1.0 - 0.5 * soak,
                                1.0 - 0.45 * ratio - 0.55 * soak,
                                1.0 - 0.45 * ratio - 0.55 * soak, 1.0)

    def update(self, dt):
        for part in self.parts.values():
            self._sync(part.body, part.node, (0, 0, 0))
            if part.soak > 0.35:
                pos, _ = self.world.pose(part.body)
                if pos[2] < 0.25:
                    vel = self.world.velocity(part.body)[0]
                    speed = (vel[0] ** 2 + vel[1] ** 2 + vel[2] ** 2) ** 0.5
                    if speed < 0.6 and random.random() < dt * 1.5:
                        self.game.pools.add_pool(pos[0], pos[1], 0.12 * part.soak)
        for body, local, node in self.caps:
            self._sync(body, node, local)

    def _sync(self, body, node, local):
        pos, quat = self.world.pose(body)
        off = qrot(quat, local)
        node.setPos(pos[0] + off[0], pos[1] + off[1], pos[2] + off[2])
        node.setQuat(Quat(quat[3], quat[0], quat[1], quat[2]))

    def destroy(self):
        removed = set()
        for part in self.parts.values():
            self.game.registry.pop(part.body, None)
            self.world.remove(part.body)
            removed.add(part.body)
        self.game.gore.spurts = [s for s in self.game.gore.spurts
                                 if s['body'] not in removed]
        self.root.removeNode()
