import math
import random

import pybullet as p
from panda3d.core import Quat

import config as C
from geometry import make_box, make_sphere, make_capsule
from putil import qrot, add3, sub3, scale3, norm3, clamp

SKIN = (0.82, 0.66, 0.54)
SHIRT = (0.78, 0.80, 0.84)
PANTS = (0.23, 0.26, 0.42)
SHOE = (0.14, 0.14, 0.16)
GORE_RED = (0.45, 0.03, 0.03)


class Part:
    __slots__ = ('key', 'kind', 'side', 'body', 'node', 'hp', 'max_hp',
                 'mass', 'radius', 'severed', 'joints')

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


class Joint:
    __slots__ = ('name', 'cid', 'parent', 'child', 'ap', 'ac', 'hp', 'max_hp', 'severed')

    def __init__(self, name, parent, child, ap, ac, hp, cid):
        self.name = name
        self.parent = parent
        self.child = child
        self.ap = ap
        self.ac = ac
        self.hp = hp
        self.max_hp = hp
        self.severed = False
        self.cid = cid


class Ragdoll:
    def __init__(self, game, pos):
        self.game = game
        self.world = game.world
        self.root = game.render.attachNewNode('ragdoll')
        self.parts = {}
        self.joints = {}
        self.caps = []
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

    def _build(self, origin):
        self._origin = origin
        self._janchors = {
            'colonne': ((0, 0, 0.10), (0, 0, -0.18)),
            'cou': ((0, 0, 0.18), (0, 0, -0.14)),
            'épaule gauche': ((-0.17, 0, 0.10), (0, 0, 0.185)),
            'épaule droite': ((0.17, 0, 0.10), (0, 0, 0.185)),
            'coude gauche': ((0, 0, -0.185), (0, 0, 0.17)),
            'coude droite': ((0, 0, -0.185), (0, 0, 0.17)),
            'hanche gauche': ((-0.10, 0, -0.09), (0, 0, 0.225)),
            'hanche droite': ((0.10, 0, -0.09), (0, 0, 0.225)),
            'genou gauche': ((0, 0, -0.225), (0, 0, 0.20)),
            'genou droite': ((0, 0, -0.225), (0, 0, 0.20)),
        }
        self._mk_part('bassin', 'bassin', None, ('box', [0.15, 0.10, 0.09]),
                      (0, 0, 1.02), 2.2, PANTS, C.PART_HP['bassin'])
        self._mk_part('torse', 'torse', None, ('box', [0.17, 0.11, 0.17]),
                      (0, 0, 1.30), 3.5, SHIRT, C.PART_HP['torse'])
        self._mk_part('tête', 'tête', None, ('sph', 0.13),
                      (0, 0, 1.62), 1.2, SKIN, C.PART_HP['tête'])
        for side, sx in (('gauche', -1), ('droite', 1)):
            self._mk_part('bras_haut_' + side, 'bras haut', side,
                          ('cap', 0.055, 0.26), (0.29 * sx, 0, 1.215), 0.9,
                          SKIN, C.PART_HP['bras haut'])
            self._mk_part('avant_bras_' + side, 'avant-bras', side,
                          ('cap', 0.05, 0.24), (0.29 * sx, 0, 0.86), 0.7,
                          SKIN, C.PART_HP['avant-bras'])
            self._mk_part('cuisse_' + side, 'cuisse', side,
                          ('cap', 0.075, 0.30), (0.10 * sx, 0, 0.615), 1.3,
                          PANTS, C.PART_HP['cuisse'])
            self._mk_part('jambe_' + side, 'jambe', side,
                          ('cap', 0.06, 0.28), (0.10 * sx, 0, 0.19), 0.9,
                          SHOE, C.PART_HP['jambe'])
        for name, pa, ca, hp in [
            ('colonne', 'bassin', 'torse', C.JOINT_HP['colonne']),
            ('cou', 'torse', 'tête', C.JOINT_HP['cou']),
            ('épaule gauche', 'torse', 'bras_haut_gauche', C.JOINT_HP['épaule']),
            ('coude gauche', 'bras_haut_gauche', 'avant_bras_gauche', C.JOINT_HP['coude']),
            ('épaule droite', 'torse', 'bras_haut_droite', C.JOINT_HP['épaule']),
            ('coude droite', 'bras_haut_droite', 'avant_bras_droite', C.JOINT_HP['coude']),
            ('hanche gauche', 'bassin', 'cuisse_gauche', C.JOINT_HP['hanche']),
            ('genou gauche', 'cuisse_gauche', 'jambe_gauche', C.JOINT_HP['genou']),
            ('hanche droite', 'bassin', 'cuisse_droite', C.JOINT_HP['hanche']),
            ('genou droite', 'cuisse_droite', 'jambe_droite', C.JOINT_HP['genou']),
        ]:
            ap, ac = self._janchors[name]
            parent = self.parts[pa]
            child = self.parts[ca]
            cid = self.world.constraint(parent.body, ap, child.body, ac)
            joint = Joint(name, parent, child, ap, ac, hp, cid)
            parent.joints.append(joint)
            child.joints.append(joint)
            self.joints[name] = joint
            self.world.disable_pair(parent.body, child.body)

    def anchor_world(self, body, local):
        pos, quat = self.world.pose(body)
        return add3(pos, qrot(quat, local))

    def apply_damage(self, part, dmg, kind, hit_pos):
        if part.severed:
            self.game.gore.blood_burst(hit_pos, 6, 1.4)
            return
        part.hp -= dmg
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
        self.world.remove_constraint(joint.cid)
        joint.severed = True
        joint.child.severed = True
        self._add_cap(joint.parent, joint.ap, joint.parent.radius)
        self._add_cap(joint.child, joint.ac, joint.child.radius)
        self.game.gore.on_sever(self, joint)

    def _add_cap(self, part, local, radius):
        node = make_sphere(radius * 0.95, GORE_RED, rings=6, segs=8, stretch_z=0.5)
        node.reparentTo(self.root)
        self.caps.append((part.body, local, node))

    def _tint(self, part):
        ratio = clamp(1.0 - part.hp / part.max_hp, 0.0, 1.0)
        part.node.setColorScale(1.0, 1.0 - 0.45 * ratio, 1.0 - 0.45 * ratio, 1.0)

    def update(self):
        for part in self.parts.values():
            self._sync(part.body, part.node, (0, 0, 0))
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
