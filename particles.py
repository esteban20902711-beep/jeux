from array import array

from panda3d.core import (Geom, GeomNode, GeomVertexData, GeomVertexFormat,
                          GeomPoints, NodePath, TransparencyAttrib,
                          AntialiasAttrib)

V3C4 = GeomVertexFormat.getV3c4()


class ParticleSystem:
    def __init__(self, parent, max_particles, gravity, drag, thickness, color,
                 life_default, additive=False, floor_cb=None, floor_z=0.03):
        self.max = max_particles
        self.gravity = gravity
        self.drag = drag
        self.color = color
        self.life_default = life_default
        self.floor_cb = floor_cb
        self.floor_z = floor_z
        self.parts = []

        self.vdata = GeomVertexData('particles', V3C4, Geom.UHDynamic)
        self.vdata.setNumRows(max_particles)
        prim = GeomPoints(Geom.UHStatic)
        prim.addConsecutiveVertices(0, max_particles)
        prim.closePrimitive()
        geom = Geom(self.vdata)
        geom.addPrimitive(prim)
        gnode = GeomNode('particles')
        gnode.addGeom(geom)
        self.node = NodePath(gnode)
        self.node.reparentTo(parent)
        self.node.setLightOff()
        self.node.setDepthWrite(False)
        self.node.setTwoSided(True)
        self.node.setAntialias(AntialiasAttrib.MPoint)
        self.node.setRenderModeThickness(thickness)
        if additive:
            from panda3d.core import ColorBlendAttrib
            self.node.setAttrib(ColorBlendAttrib.make(
                ColorBlendAttrib.MAdd,
                ColorBlendAttrib.OIncomingAlpha, ColorBlendAttrib.OOne))
        else:
            self.node.setTransparency(TransparencyAttrib.M_alpha)

    def spawn(self, pos, vel, life=None, color=None):
        if len(self.parts) >= self.max:
            return
        c = color if color is not None else self.color
        self.parts.append([pos[0], pos[1], pos[2],
                           vel[0], vel[1], vel[2],
                           c[0], c[1], c[2],
                           0.0, life if life is not None else self.life_default])

    def update(self, dt):
        alive = []
        for pt in self.parts:
            pt[9] += dt
            if pt[9] >= pt[10]:
                continue
            pt[5] += self.gravity * dt
            d = 1.0 - self.drag * dt
            if d < 0.0:
                d = 0.0
            pt[3] *= d
            pt[4] *= d
            pt[5] *= d
            pt[0] += pt[3] * dt
            pt[1] += pt[4] * dt
            pt[2] += pt[5] * dt
            if pt[2] <= self.floor_z and pt[5] < 0.0:
                if self.floor_cb is not None:
                    self.floor_cb(pt)
                continue
            alive.append(pt)
        self.parts = alive
        self._upload()

    def _upload(self):
        buf = array('f', [0.0] * (self.max * 7))
        count = min(len(self.parts), self.max)
        for i in range(count):
            pt = self.parts[i]
            b = i * 7
            fade = 1.0 - pt[9] / pt[10]
            buf[b] = pt[0]
            buf[b + 1] = pt[1]
            buf[b + 2] = pt[2]
            buf[b + 3] = pt[6]
            buf[b + 4] = pt[7]
            buf[b + 5] = pt[8]
            buf[b + 6] = fade if fade > 0.0 else 0.0
        self.vdata.modifyArrayHandle(0).setData(buf.tobytes())
