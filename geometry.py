from math import sin, cos, pi

from panda3d.core import (Geom, GeomNode, GeomVertexData, GeomVertexFormat,
                          GeomTriangles, GeomVertexWriter, NodePath, Vec3, Vec4)

V3N3C4 = GeomVertexFormat.getV3n3c4()
V3C4 = GeomVertexFormat.getV3c4()


def _finish(name, vdata, prim):
    geom = Geom(vdata)
    geom.addPrimitive(prim)
    gnode = GeomNode(name)
    gnode.addGeom(geom)
    np = NodePath(gnode)
    np.setTwoSided(True)
    return np


def make_box(sx, sy, sz, color):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    faces = [
        (((hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz), (hx, -hy, hz)), (1, 0, 0)),
        (((-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz)), (-1, 0, 0)),
        (((-hx, hy, -hz), (hx, hy, -hz), (hx, hy, hz), (-hx, hy, hz)), (0, 1, 0)),
        (((-hx, -hy, -hz), (-hx, -hy, hz), (hx, -hy, hz), (hx, -hy, -hz)), (0, -1, 0)),
        (((-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)), (0, 0, 1)),
        (((-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz), (hx, -hy, -hz)), (0, 0, -1)),
    ]
    vdata = GeomVertexData('box', V3N3C4, Geom.UHStatic)
    vdata.setNumRows(24)
    vw = GeomVertexWriter(vdata, 'vertex')
    nw = GeomVertexWriter(vdata, 'normal')
    cw = GeomVertexWriter(vdata, 'color')
    prim = GeomTriangles(Geom.UHStatic)
    idx = 0
    for corners, normal in faces:
        c0 = corners[0]
        c1 = corners[1]
        c2 = corners[2]
        u = (c1[0] - c0[0], c1[1] - c0[1], c1[2] - c0[2])
        v = (c2[0] - c0[0], c2[1] - c0[1], c2[2] - c0[2])
        cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        order = corners if cross[0] * normal[0] + cross[1] * normal[1] + cross[2] * normal[2] >= 0 else corners[::-1]
        for corner in order:
            vw.setData3(corner[0], corner[1], corner[2])
            nw.setData3(normal[0], normal[1], normal[2])
            cw.setData4(color[0], color[1], color[2], 1.0)
        for k in (idx, idx + 1, idx + 2):
            prim.addVertex(k)
        prim.closePrimitive()
        for k in (idx, idx + 2, idx + 3):
            prim.addVertex(k)
        prim.closePrimitive()
        idx += 4
    return _finish('box', vdata, prim)


def make_sphere(radius, color, rings=10, segs=14, stretch_z=1.0):
    vdata = GeomVertexData('sphere', V3N3C4, Geom.UHStatic)
    vdata.setNumRows((rings + 1) * (segs + 1))
    vw = GeomVertexWriter(vdata, 'vertex')
    nw = GeomVertexWriter(vdata, 'normal')
    cw = GeomVertexWriter(vdata, 'color')
    prim = GeomTriangles(Geom.UHStatic)
    for i in range(rings + 1):
        theta = pi * i / rings
        st = sin(theta)
        for j in range(segs + 1):
            phi = 2.0 * pi * j / segs
            x = st * cos(phi) * radius
            y = st * sin(phi) * radius
            z = cos(theta) * radius * stretch_z
            vw.setData3(x, y, z)
            nx, ny, nz = x, y, z / (stretch_z * stretch_z)
            nl = (nx * nx + ny * ny + nz * nz) ** 0.5 or 1.0
            nw.setData3(nx / nl, ny / nl, nz / nl)
            cw.setData4(color[0], color[1], color[2], 1.0)
    for i in range(rings):
        for j in range(segs):
            a = i * (segs + 1) + j
            b = a + 1
            c = a + segs + 1
            d = c + 1
            for k in (a, b, d):
                prim.addVertex(k)
            prim.closePrimitive()
            for k in (a, d, c):
                prim.addVertex(k)
            prim.closePrimitive()
    return _finish('sphere', vdata, prim)


def make_capsule(radius, length, color, rings=8, segs=12):
    stretch = (length * 0.5 + radius) / radius
    return make_sphere(radius, color, rings=rings, segs=segs, stretch_z=stretch)


def make_disc(radius, color, segs=24):
    vdata = GeomVertexData('disc', V3N3C4, Geom.UHStatic)
    vdata.setNumRows(segs + 2)
    vw = GeomVertexWriter(vdata, 'vertex')
    nw = GeomVertexWriter(vdata, 'normal')
    cw = GeomVertexWriter(vdata, 'color')
    prim = GeomTriangles(Geom.UHStatic)
    vw.setData3(0.0, 0.0, 0.0)
    nw.setData3(0.0, 0.0, 1.0)
    cw.setData4(color[0], color[1], color[2], 1.0)
    for j in range(segs + 1):
        phi = 2.0 * pi * j / segs
        vw.setData3(cos(phi) * radius, sin(phi) * radius, 0.0)
        nw.setData3(0.0, 0.0, 1.0)
        cw.setData4(color[0], color[1], color[2], 1.0)
    for j in range(segs):
        for k in (0, j + 1, j + 2):
            prim.addVertex(k)
        prim.closePrimitive()
    return _finish('disc', vdata, prim)
