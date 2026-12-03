import random

import config as C
from geometry import make_disc
from putil import add3, scale3, norm3


class PoolManager:
    def __init__(self, parent):
        self.parent = parent
        self.cells = {}
        self.z = 0.025
        self.limit = 320

    def add_pool(self, x, y, amount):
        if abs(x) > C.ARENA_HALF - 0.5 or abs(y) > C.ARENA_HALF - 0.5:
            return
        key = (round(x * 2) / 2, round(y * 2) / 2)
        entry = self.cells.get(key)
        if entry is None:
            if len(self.cells) >= self.limit:
                oldest = next(iter(self.cells))
                self.cells.pop(oldest)[0].removeNode()
            node = make_disc(1.0, (0.30, 0.015, 0.015), segs=16)
            node.reparentTo(self.parent)
            node.setPos(key[0], key[1], self.z + len(self.cells) * 0.0004)
            self.cells[key] = [node, 0.0]
            entry = self.cells[key]
        entry[1] += amount
        s = min(0.85, 0.16 * entry[1] ** 0.5 + 0.03)
        entry[0].setScale(s, s, 1.0)


class GoreManager:
    def __init__(self, game):
        self.game = game
        self.spurts = []
        self._acc = 0.0

    def on_sever(self, ragdoll, joint):
        self.game.play('squish', 1.0)
        child = joint.child
        parent = joint.parent
        wpos = ragdoll.anchor_world(child.body, joint.ac)
        cdir = norm3(scale3(joint.ac, -1.0))
        pdir = norm3(scale3(joint.ap, -1.0))
        self.spurts.append({'body': child.body, 'local': joint.ac, 'dir': cdir,
                            'age': 0.0, 'pump': 2.6, 'rate': 55.0,
                            'speed': 4.6, 'radius': child.radius})
        self.spurts.append({'body': parent.body, 'local': joint.ap, 'dir': pdir,
                            'age': 0.0, 'pump': 2.0, 'rate': 38.0,
                            'speed': 4.0, 'radius': parent.radius})
        self.blood_burst(wpos, 40, 4.0)
        self.game.spawn_gibs(wpos, 4)
        score = C.SCORE_SEVER
        if joint.name == 'nuque':
            self.game.add_msg('DÉCAPITATION !')
            score = C.SCORE_DECAP
        elif joint.name == 'cou':
            self.game.add_msg('Cou tranché !')
            score = 40
        else:
            self.game.add_msg(joint.name.capitalize() + ' sectionné(e) !')
        self.game.add_score(score)

    def blood_burst(self, pos, n=30, speed=3.5):
        blood = self.game.blood
        mist = self.game.mist
        for _ in range(n):
            vel = (random.uniform(-1, 1) * speed,
                   random.uniform(-1, 1) * speed,
                   random.uniform(0.2, 1.4) * speed)
            blood.spawn(pos, vel, life=random.uniform(1.2, 2.4),
                        color=(random.uniform(0.35, 0.55), 0.02, 0.02))
        for _ in range(n // 3):
            vel = (random.uniform(-1, 1) * speed * 0.6,
                   random.uniform(-1, 1) * speed * 0.6,
                   random.uniform(0.1, 1.0) * speed * 0.5)
            mist.spawn(pos, vel)

    def update(self, dt):
        blood = self.game.blood
        mist = self.game.mist
        keep = []
        for sp in self.spurts:
            sp['age'] += dt
            if sp['age'] > 14.0:
                continue
            keep.append(sp)
            rate = sp['rate'] if sp['age'] < sp['pump'] else 6.0
            self._acc += rate * dt
            n = int(self._acc)
            self._acc -= n
            if n <= 0:
                continue
            pos, quat = self.game.world.pose(sp['body'])
            origin = add3(pos, qrot_q(quat, sp['local']))
            direction = qrot_q(quat, sp['dir'])
            for _ in range(n):
                speed = sp['speed'] * random.uniform(0.4, 1.2)
                vel = (direction[0] * speed + random.uniform(-0.8, 0.8),
                       direction[1] * speed + random.uniform(-0.8, 0.8),
                       direction[2] * speed + random.uniform(-0.4, 1.2))
                blood.spawn(origin, vel, life=random.uniform(1.0, 2.2),
                            color=(random.uniform(0.35, 0.55), 0.02, 0.02))
                if random.random() < 0.25:
                    mist.spawn(origin, scale3(vel, 0.4))
        self.spurts = keep


def qrot_q(quat, v):
    x, y, z, w = quat
    vx, vy, vz = v
    tx = 2.0 * (y * vz - z * vy)
    ty = 2.0 * (z * vx - x * vz)
    tz = 2.0 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty),
            vy + w * ty + (z * tx - x * tz),
            vz + w * tz + (x * ty - y * tx))
