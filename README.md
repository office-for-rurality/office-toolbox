# office-toolbox

Outils en ligne de commande pour les nuages de points et la profondeur relative.
Chaque commande distingue l’entrée, le traitement et la sortie. Les dossiers de
destination sont créés automatiquement. Pour remplacer un fichier, ajouter
`--force`. Les options sont détaillées avec `--help`.

## Installation

Avec Python 3.11 ou 3.12 sur macOS ou Linux, depuis la racine du dépôt :

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Pour la conversion seule, NumPy suffit au PLY. Ajouter laspy pour LAS ou pye57 pour E57.

## Profondeur relative

```sh
python depth-estimation.py --input paysage.jpg --mode image --gradient lime --output relief.png
python depth-estimation.py --input chemin.mp4 --mode video --gradient inferno --output relief.mp4
python depth-estimation.py --input 0 --mode video --mirror --preview
```

- **Entrée** — Une image, un fichier vidéo, une URL de flux compatible avec OpenCV ou un indice de caméra (0 par défaut dans les exemples).
- **Traitement** — Au premier lancement, le script télécharge Depth Anything V2 Small. Il utilise CUDA, puis MPS ou le processeur selon la disponibilité. Chaque image est normalisée séparément. Les couleurs peuvent donc varier entre deux images et ne donnent aucune distance en mètres.
- **Sortie** — PNG, JPG ou MP4 sans son. La cadence du MP4 reprend celle de la source, avec un repli à 30 images/s. Utiliser `--fps 25` pour la fixer. La vitesse d’inférence peut limiter la cadence réelle d’une caméra.

Les palettes disponibles sont `inferno` (par défaut), `bw` (noir et blanc),
`lime` (vert forêt à jaune citron), `viridis`, `magma`, `plasma` et `turbo`.

Combiner `--preview` et `--output` pour surveiller un enregistrement.
Tab alterne entre original et profondeur sans modifier le fichier enregistré.
Q ou Échap termine la capture. Sans aperçu, utiliser Ctrl+C pour arrêter un flux continu.

## Conversion 3DTK

```sh
python convert_3dtk.py --input scans --format ply --output exports
```

- **Entrée** — Un dossier de fichiers `.3d` contenant X Y Z en centimètres, avec une quatrième colonne facultative d’intensité sur tous les points.
- **Traitement** — Le script applique la dernière matrice du fichier `.frames` homonyme si présent (lecture par lignes, translation en dernière colonne), puis convertit les axes en mètres selon `(Z, -X, Y) / 100`.
- **Sortie** — Un fichier par scan au format `ply`, `las` ou `e57`. En LAS, les coordonnées sont arrondies au millimètre et les intensités ramenées à des entiers entre 0 et 65535.
