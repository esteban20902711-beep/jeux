# CARNAGE 3D — bac à sable gore à ragdolls

Jeu 3D de type "gore sandbox" : des mannequins de chiffon (ragdolls) simulés par un vrai
moteur physique (PyBullet / Bullet), rendus en 3D par Panda3D. Vous les découpez à l'épée,
les trouez au pistolet, les empallez à coups de poing ou les faites exploser à la grenade.
Les membres se sectionnent, le sang gicle, coule et forme des flaques au sol.

> ⚠️ Contenu fictif à caractère violent (sang, démembrement) destiné à un public adulte.
> Tout est simulé : ce sont des capsules et des sphères physiques, aucun modèle humain réel.

---

## Installation sous Windows (méthode simple)

1. Installez **Python 3.10 ou plus récent** : https://www.python.org/downloads/
   (cochez « Add Python to PATH » pendant l'installation).
2. Double-cliquez sur **`run.bat`** : il crée l'environnement virtuel, installe les
   dépendances et lance le jeu.

## Installation sous Windows (méthode manuelle)

```bat
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

---

## Commandes

| Action | Touche |
|---|---|
| Coup d'épée (tranchant) | **Clic gauche** |
| Tir au pistolet (perforant) | **E** (maintenir) |
| Coup de poing (contondant) | **Espace** |
| Grenade (explosif) | **F** |
| Saisir / traîner un membre | **Clic droit** (maintenir) |
| Orbiter la caméra | **Clic milieu** (glisser) ou flèches ← → |
| Zoom | **Molette** |
| Déplacer la zone | **Z Q S D** (ou W A S D) |
| Faire apparaître un corps | **T** |
| Réinitialiser les corps | **R** |
| Aide à l'écran | **H** |
| Quitter | **Échap** |

---

## Comment fonctionne le gore (résumé)

Chaque type d'attaque a un profil de dégâts différent (`config.py`) :

| Arme | Type | Dégâts moyens | Effet gore |
|---|---|---|---|
| Épée | tranchant | 34 (+12 aléatoire) | gicleurs de sang, sectionne après 2-3 coups |
| Pistolet | perforant | 18 (+6) | jet de sang au point d'entrée, x1.8 en pleine tête |
| Poing | contondant | 12 (+4) | gros recul, 25 % de décapitation sur coup de tête |
| Grenade | explosif | 95 (dégressif) | membres multiples, gerbes de sang, gibs, secousse |

Chaque **partie du corps** (tête, torse, bras, cuisse…) et chaque **articulation**
(cou, épaule, coude, hanche, genou…) possède des points de vie. Quand les PV d'une
articulation tombent à zéro : la contrainte physique est **supprimée** (le membre se
détache réellement), des **moignons** apparaissent des deux côtés, du **sang gicle**
en jet pulsé pendant ~2 s puis suinte, des **gibs** (fragments) sont projetés, et les
particules de sang qui touchent le sol créent des **flaques** qui s'élargissent.

### Son procédural

Aucun fichier audio n'est fourni : les 5 effets (sifflement d'épée, bruit « squish »
de chair, impact sourd, détonation, explosion grave) sont **synthétisés au premier
lancement** dans `.sounds/`, puis joués par le moteur audio de Panda3D. Sans carte
son, le jeu fonctionne quand même.

Les détails complets (architecture, physique, réglages) sont dans **`GUIDE.md`**.

---

## Dépannage

- **`python` n'est pas reconnu** → réinstallez Python en cochant « Add Python to PATH ».
- **Fenêtre noire / crash graphique** → mettez à jour les pilotes de votre carte graphique
  (OpenGL 2.1 minimum requis par Panda3D).
- **Ragdoll qui tremble** → c'est normal après une explosion ; appuyez sur **R**.
- **Lag** → baissez le nombre de corps (limite 8, touche **R** pour repartir à zéro).
