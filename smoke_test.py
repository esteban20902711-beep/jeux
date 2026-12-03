from panda3d.core import loadPrcFileData

loadPrcFileData("", "window-type none\naudio-library-name null")

import main

g = main.Game()
for _ in range(300):
    g.taskMgr.step()

rd = g.ragdolls[0]
part = rd.parts['bras_haut_droite']
g.gore.blood_burst([0, 0, 1], 20)
rd.apply_damage(part, 500.0, 'slash', [1, 0, 1])
assert rd.joints['épaule droite'].severed or rd.joints['coude droite'].severed, \
    "le bras devrait être sectionné"
assert len(g.gore.spurts) >= 2, "jets de sang attendus"

head = g.ragdolls[0].parts['tête']
rd.apply_damage(head, 500.0, 'pierce', [0, 0, 1.7])
assert rd.joints['cou'].severed, "le cou devrait être sectionné"

g.explode([0, 0, 0.5])
for _ in range(300):
    g.taskMgr.step()
assert len(g.gibs) > 0, "gibs attendus après explosion"
g.spawn_ragdoll([3, 0, 2])
for _ in range(300):
    g.taskMgr.step()
for rd in g.ragdolls:
    for pt in rd.parts.values():
        pos, _ = g.world.pose(pt.body)
        assert all(abs(v) < 100 for v in pos), f"partie instable : {pos}"

g.reset_ragdolls()
for _ in range(120):
    g.taskMgr.step()
print('SMOKE OK — score', g.score, 'gore spurts', len(g.gore.spurts))
