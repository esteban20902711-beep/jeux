import pybullet as p

import config as C
from putil import qrot, qinvrot, add3, sub3, scale3, norm3, cross3


class PhysicsWorld:
    def __init__(self):
        p.connect(p.DIRECT)
        p.setGravity(0, 0, C.GRAVITY)
        p.setTimeStep(C.PHYS_STEP)
        p.setPhysicsEngineParameter(numSolverIterations=C.SOLVER_ITERATIONS,
                                    useSplitImpulse=1)

    def step(self, dt):
        n = max(1, min(8, round(dt / C.PHYS_STEP)))
        for _ in range(n):
            p.stepSimulation()

    def add_box(self, half_extents, pos, mass):
        shape = p.createCollisionShape(p.GEOM_BOX, halfExtents=list(half_extents))
        return self._spawn(shape, pos, mass)

    def add_sphere(self, radius, pos, mass):
        shape = p.createCollisionShape(p.GEOM_SPHERE, radius=radius)
        return self._spawn(shape, pos, mass)

    def add_capsule(self, radius, height, pos, mass):
        shape = p.createCollisionShape(p.GEOM_CAPSULE, radius=radius, height=height)
        return self._spawn(shape, pos, mass)

    def _spawn(self, shape, pos, mass):
        body = p.createMultiBody(baseMass=mass, baseCollisionShapeIndex=shape,
                                 basePosition=list(pos))
        if mass > 0:
            p.changeDynamics(body, -1,
                             linearDamping=C.BODY_LIN_DAMP,
                             angularDamping=C.BODY_ANG_DAMP,
                             restitution=0.01)
        return body

    def floor(self, half):
        shape = p.createCollisionShape(p.GEOM_BOX, halfExtents=[half, half, 0.2])
        body = p.createMultiBody(baseMass=0, baseCollisionShapeIndex=shape,
                                 basePosition=[0, 0, -0.2])
        p.changeDynamics(body, -1, lateralFriction=0.9, restitution=0.0)
        return body

    def pose(self, body):
        pos, quat = p.getBasePositionAndOrientation(body)
        return pos, quat

    def velocity(self, body):
        return p.getBaseVelocity(body)

    def set_velocity(self, body, lin, ang=(0.0, 0.0, 0.0)):
        p.resetBaseVelocity(body, list(lin), list(ang))

    def impulse(self, body, imp, mass, spin_at=None, spin_strength=0.6):
        lin, ang = p.getBaseVelocity(body)
        lin = list(lin)
        for i in range(3):
            lin[i] += imp[i] / mass
        ang = list(ang)
        if spin_at is not None:
            pos, _ = self.pose(body)
            r = sub3(spin_at, pos)
            torque = cross3(r, imp)
            inertia = 0.4 * mass
            for i in range(3):
                ang[i] += torque[i] / inertia * spin_strength
        p.resetBaseVelocity(body, lin, ang)

    def ray(self, from_pos, to_pos):
        hit = p.rayTest(list(from_pos), list(to_pos))
        if hit[0] < 0:
            return None
        return {'body': hit[0], 'fraction': hit[2],
                'pos': tuple(hit[3]), 'normal': tuple(hit[4])}

    def disable_pair(self, body_a, body_b):
        p.setCollisionFilterPair(body_a, -1, body_b, -1, 0)

    def mask_off(self, body):
        p.setCollisionFilterGroupMask(body, -1, 0, 0)

    def constraint(self, body_a, pivot_a, body_b, pivot_b, max_force=C.JOINT_MAX_FORCE):
        cid = p.createConstraint(body_a, -1, body_b, -1, p.JOINT_POINT2POINT,
                                 jointAxis=[0, 0, 1],
                                 parentFramePosition=list(pivot_a),
                                 childFramePosition=list(pivot_b))
        p.changeConstraint(cid, maxForce=max_force)
        return cid

    def constraint_hinge(self, body_a, pivot_a, body_b, pivot_b, offset,
                         max_force=C.JOINT_MAX_FORCE):
        cids = [self.constraint(body_a, pivot_a, body_b, pivot_b, max_force),
                self.constraint(body_a, add3(pivot_a, offset),
                                body_b, add3(pivot_b, offset), max_force)]
        return cids

    def set_joint_force(self, cid, force):
        p.changeConstraint(cid, maxForce=force)

    def remove_constraint(self, cid):
        p.removeConstraint(cid)

    def remove(self, body):
        p.removeBody(body)
