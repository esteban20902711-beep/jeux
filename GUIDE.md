# GUIDE — explicatif complet de CARNAGE 3D

Ce document explique en détail **comment chaque système du jeu fonctionne**, fichier par
fichier, et **comment le régler**.

---

## 1. Vue d'ensemble

```
main.py        boucle de jeu, caméra, entrées, armes, HUD, explosions, grenades
world.py       encapsule PyBullet (gravité, corps, contraintes, raycasts, impulsions)
ragdoll.py     construit un corps : 11 parties + 10 articulations + PV + démembrement
gore.py        jets de sang (spurts), flaques au sol (PoolManager)
particles.py   moteur de particules générique (sang, brume, étincelles)
weapons.py     modèles 3D de l'épée et du pistolet (attachés à la caméra)
geometry.py    génération procédurale des maillages (boîtes, sphères, capsules, disques)
config.py      TOUS les réglages de gameplay en un seul endroit
putil.py       maths vectorielles/quaternions
```

Deux bibliothèques seulement :

- **PyBullet** (moteur physique Bullet) : gravité, collisions, articulations, raycasts.
  Il tourne « sans fenêtre » (mode DIRECT) et ne fait que de la physique.
- **Panda3D** (moteur 3D) : fenêtre, rendu, caméra, lumières, particules affichées.

Chaque image (60 fois par seconde) : `main.update()` fait avancer la physique
(`world.step`), puis **copie la position/orientation de chaque corps physique vers son
nœud 3D** (`ragdoll.update()`, `_update_props()`), puis met à jour particules, gore,
grenades, caméra et HUD.

---

## 2. Le ragdoll (ragdoll.py)

Le corps est composé de **17 corps rigides indépendants** dans Bullet :

```
tête (sphère r=0.13, avec cheveux et yeux)
cou (capsule)          torse (boîte, chemise)     abdomen (boîte, t-shirt)
bassin (boîte, pantalon)
bras haut G/D (capsule)   avant-bras G/D (capsule)   main G/D (boîte)
cuisse G/D (capsule)      jambe G/D (capsule)        pied G/D (boîte, chaussure)
```

Ils sont reliés par **16 contraintes POINT2POINT** (articulations à rotule) : chaque
contrainte accroche un point local du parent sur un point local de l'enfant, exactement
à la position anatomique de l'articulation (ex. l'épaule : côté du torse ↔ haut du bras ;
la cheville : bas du tibia ↔ haut du pied décalé vers l'avant).

**Pourquoi des corps séparés et pas un « multibody » ?** Parce que démembrement devient
trivial : **supprimer la contrainte = couper le membre**, sans reconstruire quoi que ce
soit. Les deux morceaux continuent leur vie physique (le bras tombe au sol, le corps
s'écroule).

Stabilité : `numSolverIterations=100`, amortissement linéaire 0.1 / angulaire 0.2,
collisions désactivées entre parties directement reliées (`disable_pair`) pour éviter
les vibrations aux articulations. Testé : étirement d'articulation ≤ 3 mm même avec
8 corps à l'écran.

### Articulations anatomiques (réalisme)

Les rotules simples ne suffisent pas : un coude de rotule peut « vriller » dans tous
les sens. Le jeu utilise donc deux types d'articulations :

- **Rotule (1 contrainte POINT2POINT)** : épaules, hanches, poignets — rotation libre.
- **Charnière (2 contraintes POINT2POINT légèrement décalées)** : coudes, genoux,
  chevilles — les deux points verrouillent l'axe : le membre ne peut plus que plier
  autour de l'articulation, comme une vraie charnière. Torsion résiduelle mesurée :
  2-3°.
- **Anti-torsion (2 contraintes décalées sur l'axe avant-arrière)** : cou, nuque,
  taille, colonne — hocher/incliner la tête est possible, la vrille est bloquée.

Sectionner une charnière supprime ses **2 contraintes d'un coup**.

### Tonus musculaire

Un corps vivant a du tonus (`JOINT_MAX_FORCE`). Chaque section traumatise le corps :
le tonus chute de 30 % (`TONE_SHOCK`) et toutes les articulations restantes deviennent
plus molles (force maximale réduite), jusqu'à un plancher (`MIN_TONE = 0.3`). Un corps
très mutilé s'effondre de façon molle, comme un corps sans vie.

### Imprégnation par le sang

Chaque partie touchée accumule une « imprégnation » (`part.soak`) proportionnelle aux
dégâts ; les parties proches d'un moignon fraîchement sectionné se tachent aussi. La
teinte 3D fonce vers le rouge sombre en conséquence. Une partie trempée (> 0.35) qui
repose au sol laisse s'écouler une flaque qui s'élargit lentement.

---

## 3. Les dégâts et le démembrement

Dans `config.py` :

- `PART_HP` : PV par **partie** (tête 60, torse 220, abdomen 160, cuisse 100, main 30,
  pied 35…).
- `JOINT_HP` : PV par **articulation** (nuque 45, cou 50, épaule 65, coude 50,
  poignet 30, hanche 110, genou 85, cheville 35, taille 140, colonne 120).
- `DAMAGE` : par **type d'attaque** → dégâts de base, part d'aléatoire, multiplicateur
  appliqué aux PV d'articulation, impulsion de recul.

À chaque coup (`Ragdoll.apply_damage`) :

1. Les PV de la **partie touchée** baissent (sa teinte 3D rougit progressivement).
2. Les PV de **toutes ses articulations** baissent (× `joint_mult` — une épée coupe 1.5×
   plus vite qu'un poing).
3. Si une articulation atteint 0 PV → **`sever()`** (couper la nuque = décapitation,
   un poignet = main arrachée, la taille = corps coupé en deux…) :
   - `removeConstraint()` : la physique lâche réellement le membre ;
   - deux **moignons** rouges (demi-sphères) sont collés de part et d'autre ;
   - `GoreManager.on_sever()` lance 2 **jets de sang** (un par moignon) ;
   - 4 **gibs** (fragments de chair physiques) sont projetés ;
   - score +25 (+75 si décapitation) et message à l'écran.

Dégâts spéciaux : tir en pleine tête ×1.8 (`HEADSHOT_MULT`) ; coup de poing sur la tête
→ 25 % de chance de décapitation instantanée (`BLUNT_DECAP_CHANCE`).

---

## 4. Le sang (gore.py + particles.py)

**Particles.py** est un moteur de particules à base d'un unique maillage de *points*
(`GeomPoints`) réécrit chaque image — très rapide, aucune dépendance. Trois systèmes :

| Système | Couleur | Gravité | Usage |
|---|---|---|---|
| `blood` | rouge sombre | -9.8 | gouttes qui retombent |
| `mist` | rouge clair | -1.5 | brume fine au point d'impact |
| `sparks` | orange additif | -7.0 | impacts, explosions |

**Jets de sang (spurts)** : chaque moignon garde la référence du corps physique, un point
local (l'articulation) et une direction locale. Pendant 2.6 s (« pompage ») le jet émet
55 gouttes/s projetées dans la direction du moignon (tourne avec le corps !), puis suinte
à 6 gouttes/s pendant 14 s.

**Flaques** : quand une goutte de `blood` touche le sol, `PoolManager.add_pool()` ajoute
du « volume » dans une cellule de grille de 0,5 m. Le disque rouge de la cellule grossit
en √volume. Maximum 320 flaques (les plus anciennes disparaissent).

**Gibs** : petites boîtes rouges physiques qui rebondissent, laissent parfois tomber une
goutte en roulant, et disparaissent après 12 s.

---

## 5. Les armes (main.py)

Toutes les armes utilisent un **raycast caméra → souris** (`mouse_ray()` +
`world.ray()`) : le coup frappe exactement ce que vise le réticule.

- **Épée** : raycast à 4,6 m, 34+12 dégâts « slash », impulsion 2,5, animation de l'arme
  attachée à la caméra (`SWORD_IDLE → RAISE → SLAM`), 26 gouttes + brume au point de coupe.
- **Pistolet** : hitscan, 18+6 dégâts « pierce », étincelle d'impact, recul visuel de l'arme.
- **Poing** : raycast à 2,6 m, 12+4 dégâts « blunt » mais **impulsion 6,5** — le ragdoll
  est projeté loin (utile pour le trajet avant la grenade…).
- **Grenade** : sphère physique de 0,6 kg lancée à 9 m/s, mèche 2 s (clignote), puis
  `explode()` : rayon 3,6 m, dégâts dégressifs, impulsion radiale avec effet de rotation,
  90 étincelles, flash rouge plein écran, secousse de caméra, et **démembrement multiple**
  si les corps sont proches.

**Saisie au clic droit** : un raycast accroche la partie touchée à un corps « fantôme »
kinematique déplacé sous le curseur (contrainte POINT2POINT, force max 350) — vous pouvez
traîner un ragdoll par la tête et le lancer.

---

## 6. Réglages rapides (config.py)

| Vous voulez… | Changez |
|---|---|
| Couper plus facilement | baisser `JOINT_HP` ou monter `DAMAGE[*]['joint_mult']` |
| Plus de sang | monter `rate`/`pump` dans `gore.py` (`on_sever`) |
| Explosions plus fortes | `EXPLOSION_RADIUS`, `EXPLOSION_STRENGTH` |
| Corps plus lourds / flottants | masses dans `ragdoll.py`, `BODY_*_DAMP` |
| Ragdolls plus fermes | monter `JOINT_MAX_FORCE`, `SOLVER_ITERATIONS` |
| Plus de corps à l'écran | `MAX_RAGDOLLS` |

---

## 7. Lancer les tests

```bash
python smoke_test.py
```

Test headless (sans fenêtre) qui vérifie : construction des corps, sectionnement
d'un bras, décapitation, explosion, gibs, stabilité physique (aucune partie ne part
dans l'infini) et réinitialisation.
