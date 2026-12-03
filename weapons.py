from panda3d.core import NodePath
from geometry import make_box


def build_sword(parent):
    pivot = parent.attachNewNode('sword_pivot')
    grp = NodePath('sword')
    blade = make_box(0.05, 0.85, 0.012, (0.78, 0.81, 0.86))
    blade.reparentTo(grp)
    blade.setPos(0, 0.58, 0)
    tip = make_box(0.03, 0.08, 0.012, (0.7, 0.72, 0.76))
    tip.reparentTo(grp)
    tip.setPos(0, 1.03, 0)
    guard = make_box(0.17, 0.035, 0.035, (0.55, 0.44, 0.2))
    guard.reparentTo(grp)
    guard.setPos(0, 0.14, 0)
    grip = make_box(0.03, 0.2, 0.03, (0.22, 0.13, 0.09))
    grip.reparentTo(grp)
    grip.setPos(0, 0.03, 0)
    grp.reparentTo(pivot)
    pivot.setPos(0.42, 0.62, -0.42)
    pivot.setHpr(-15, -12, 8)
    return pivot


def build_gun(parent):
    grp = parent.attachNewNode('gun')
    body = make_box(0.045, 0.2, 0.075, (0.16, 0.16, 0.18))
    body.reparentTo(grp)
    barrel = make_box(0.028, 0.16, 0.028, (0.1, 0.1, 0.12))
    barrel.reparentTo(grp)
    barrel.setPos(0, 0.17, 0.015)
    grip = make_box(0.04, 0.07, 0.12, (0.2, 0.13, 0.09))
    grip.reparentTo(grp)
    grip.setPos(0, -0.05, -0.08)
    grp.setPos(0.34, 0.6, -0.32)
    return grp
