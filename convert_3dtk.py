#!/usr/bin/env python3

"""Convertit les scans 3DTK (.3d) en PLY, LAS ou E57."""

import argparse
import sys
from pathlib import Path

import numpy as np


def lire_scan(fichier):
    points = []
    intensites = []
    avec_intensite = False

    with fichier.open(encoding="utf-8", errors="replace") as entree:
        for numero, ligne in enumerate(entree, start=1):
            ligne = ligne.strip()
            if not ligne or ligne.startswith("#"):
                continue

            try:
                valeurs = [float(v) for v in ligne.replace(",", " ").split()]
            except ValueError as erreur:
                raise ValueError(f"{fichier.name}, ligne {numero} : valeur invalide") from erreur

            # Certains fichiers UOS commencent par la résolution du scan.
            if len(valeurs) == 2 and not points:
                continue
            if len(valeurs) < 3:
                raise ValueError(f"{fichier.name}, ligne {numero} : coordonnées incomplètes")

            points.append(valeurs[:3])
            if len(valeurs) >= 4:
                intensites.append(valeurs[3])
                avec_intensite = True

    if not points:
        raise ValueError(f"Aucun point trouvé dans {fichier.name}")
    if avec_intensite and len(intensites) != len(points):
        raise ValueError(f"Réflectance manquante dans {fichier.name}")

    points = np.asarray(points, dtype=np.float64)
    intensites = np.asarray(intensites, dtype=np.float64) if avec_intensite else None
    return points, intensites


def lire_frames(fichier):
    if not fichier.exists():
        return None

    derniere_matrice = None
    with fichier.open(encoding="utf-8", errors="replace") as entree:
        for ligne in entree:
            try:
                valeurs = [float(v) for v in ligne.split()]
            except ValueError:
                continue
            if len(valeurs) >= 16:
                derniere_matrice = valeurs[:16]

    if derniere_matrice is None:
        raise ValueError(f"Matrice introuvable dans {fichier.name}")

    matrice = np.asarray(derniere_matrice).reshape(4, 4)
    return matrice[:3, :3], matrice[:3, 3]


def convertir_coordonnees(points, frames):
    if frames is not None:
        rotation, translation = frames
        points = points @ rotation.T + translation

    # UOS : repère gaucher en centimètres → XYZ : repère droit en mètres.
    return np.column_stack((points[:, 2], -points[:, 0], points[:, 1])) / 100


def ecrire_ply(fichier, points, intensites):
    with fichier.open("w", encoding="ascii") as sortie:
        sortie.write("ply\nformat ascii 1.0\n")
        sortie.write(f"element vertex {len(points)}\n")
        sortie.write("property double x\nproperty double y\nproperty double z\n")
        if intensites is not None:
            sortie.write("property double intensity\n")
        sortie.write("end_header\n")

        donnees = points if intensites is None else np.column_stack((points, intensites))
        np.savetxt(sortie, donnees, fmt="%.9g")


def ecrire_las(fichier, points, intensites):
    try:
        import laspy
    except ImportError as erreur:
        raise RuntimeError("Installe laspy : python3 -m pip install laspy") from erreur

    entete = laspy.LasHeader(point_format=0, version="1.2")
    entete.scales = np.array([0.001, 0.001, 0.001])
    entete.offsets = np.floor(points.min(axis=0) / 1000) * 1000

    scan = laspy.LasData(entete)
    scan.x, scan.y, scan.z = points.T
    if intensites is not None:
        scan.intensity = np.clip(np.rint(intensites), 0, 65535).astype(np.uint16)
    scan.write(fichier)


def ecrire_e57(fichier, points, intensites):
    try:
        import pye57
    except ImportError as erreur:
        raise RuntimeError("Installe pye57 : python3 -m pip install pye57") from erreur

    donnees = {
        "cartesianX": points[:, 0],
        "cartesianY": points[:, 1],
        "cartesianZ": points[:, 2],
        "cartesianInvalidState": np.zeros(len(points), dtype=np.uint8),
    }
    if intensites is not None:
        donnees["intensity"] = intensites

    with pye57.E57(str(fichier), mode="w") as sortie:
        sortie.write_scan_raw(donnees)


def main() -> int:
    parser = argparse.ArgumentParser(description="Convertit les scans 3DTK.")
    entree = parser.add_argument_group("Entrée")
    traitement = parser.add_argument_group("Traitement")
    sortie = parser.add_argument_group("Sortie")
    entree.add_argument("--input", required=True, type=Path, help="Dossier des fichiers .3d")
    sortie.add_argument("--output", required=True, type=Path, help="Dossier de destination")
    traitement.add_argument("--format", required=True, choices=["ply", "las", "e57"])
    sortie.add_argument("--force", action="store_true", help="Remplacer les fichiers existants")
    args = parser.parse_args()

    if not args.input.is_dir():
        parser.error(f"Dossier introuvable : {args.input}")

    scans = sorted(args.input.glob("*.3d"))
    if not scans:
        parser.error(f"Aucun fichier .3d dans {args.input}")

    try:
        args.output.mkdir(parents=True, exist_ok=True)
    except OSError as erreur:
        parser.error(str(erreur))
    if not args.force:
        for fichier in scans:
            cible = args.output / f"{fichier.stem}.{args.format}"
            if cible.exists():
                parser.error(f"{cible} existe déjà (utiliser --force)")
    exporteurs = {"ply": ecrire_ply, "las": ecrire_las, "e57": ecrire_e57}

    for index, fichier in enumerate(scans, start=1):
        try:
            points, intensites = lire_scan(fichier)
            frames = lire_frames(fichier.with_suffix(".frames"))
            points = convertir_coordonnees(points, frames)
            destination = args.output / f"{fichier.stem}.{args.format}"
            exporteurs[args.format](destination, points, intensites)
            print(f"[{index}/{len(scans)}] {fichier.name} → {destination.name}")
        except Exception as erreur:
            print(f"Erreur avec {fichier.name} : {erreur}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
