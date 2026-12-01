"""Fabrique les images du README : docs/demo.gif et docs/palettes.png.

La mascotte est la même que celle de l'icône (outils/icones.py). Tout est dessiné en
vrais pixels puis agrandi d'un facteur entier : aucun flou.
Lancer depuis la racine du projet : python3 outils/demo.py
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "outils"))

import moteur  # noqa: E402
from icones import COQUILLE, degrade  # noqa: E402

FOND = (11, 11, 13)
LIGNE_GRILLE = (24, 23, 28)
POLICE = os.path.join(RACINE, "polices", "Silkscreen-Bold.ttf")

# Les jambes alternent pour la marche (lignes 10 et 11 de la mascotte)
JAMBES_B = ["CC..XXSSSSXXX...", ".C.C.CXXXXXX...."]


def mascotte(jambes=0, cligne=False):
    """La mascotte en RGBA (16 × 12), aux couleurs de l'icône."""
    lignes = COQUILLE[:10] + (JAMBES_B if jambes else COQUILLE[10:])
    h, w = len(lignes), len(lignes[0])
    img = moteur.nouvelle(w, h)
    for j, ligne in enumerate(lignes):
        for i, c in enumerate(ligne):
            if c == ".":
                continue
            if c == "O" and cligne:
                c = "C"
            rvb = {"O": (236, 231, 225), "S": (26, 7, 16), "C": (255, 138, 99)}.get(c) or degrade(i / (w - 1))
            img[j, i] = (*rvb, 255)
    return img


def ordre_de_dessin(img):
    """Ordre dans lequel les pixels « apparaissent » : la coquille en tournant autour de son
    centre, puis la spirale, puis le bernard-l'ermite. Ça ressemble à quelqu'un qui dessine."""
    cx, cy = 9.5, 5.5
    points = []
    for j, ligne in enumerate(COQUILLE):
        for i, c in enumerate(ligne):
            if c == ".":
                continue
            couche = {"X": 0, "S": 1}.get(c, 2)
            angle = np.arctan2(j - cy, i - cx)
            points.append((couche, angle if couche < 2 else -i, j, i))
    return [(j, i) for _, _, j, i in sorted(points)]


def toile(largeur, hauteur, grille=True):
    img = np.zeros((hauteur, largeur, 4), np.uint8)
    img[...] = (*FOND, 255)
    return img, grille


def poser(fond, sprite, x, y):
    opaque = sprite[..., 3] > 0
    h, w = sprite.shape[:2]
    zone = fond[y:y + h, x:x + w]
    zone[opaque] = sprite[opaque]
    return fond


def agrandir_avec_grille(img, echelle, grille):
    grand = moteur.agrandir(img, echelle)
    if grille:
        fond = np.all(grand[..., :3] == FOND, axis=2)
        lignes = np.zeros(grand.shape[:2], bool)
        lignes[::echelle, :] = True
        lignes[:, ::echelle] = True
        grand[fond & lignes] = (*LIGNE_GRILLE, 255)
    return grand


def etiquette(image, texte, x, y, taille=16):
    """Petite pastille sombre avec un nom, comme sur les images de Crunch Crab."""
    d = ImageDraw.Draw(image)
    d.fontmode = "1"  # police pixel : pas d'anticrénelage, des bords nets
    police = ImageFont.truetype(POLICE, taille)
    l, t, r, b = d.textbbox((0, 0), texte, font=police)
    pad = taille // 2
    d.rounded_rectangle((x, y, x + r - l + 2 * pad, y + b - t + 2 * pad), radius=6, fill=(17, 16, 20))
    d.text((x + pad - l, y + pad - t), texte, font=police, fill=(244, 238, 232))


def vers_palette(sprite, nom):
    palette = moteur.PALETTES[nom]
    return moteur.quantifier(sprite, palette)


def fond_de_palette(nom):
    """Le fond prend la couleur la plus sombre de la palette, pour que chaque case ait son ambiance."""
    rvb = [moteur.hex_vers_rgba(c)[:3] for c in moteur.PALETTES[nom]]
    return min(rvb, key=lambda c: sum(c))


def demo_gif(chemin):
    L, H, E = 40, 26, 12           # toile de 40 × 26 pixels, agrandie × 12 → 480 × 312
    x, y = 12, 7                    # mascotte centrée
    cadres = []                     # (image PIL, durée en ms)

    def ajouter(img, duree, grille=True, curseur=None, texte=None):
        grand = Image.fromarray(agrandir_avec_grille(img, E, grille), "RGBA").convert("RGB")
        if curseur:
            j, i = curseur
            d = ImageDraw.Draw(grand)
            d.rectangle(((x + i) * E - 2, (y + j) * E - 2, (x + i + 1) * E + 1, (y + j + 1) * E + 1),
                        outline=(244, 238, 232), width=2)
        if texte:
            etiquette(grand, texte, 14, H * E - 44)
        cadres.append((grand, duree))

    # 1. On dessine la mascotte, quelques pixels à la fois
    complet = mascotte()
    en_cours = moteur.nouvelle(*complet.shape[1::-1])
    ordre = ordre_de_dessin(complet)
    fond, _ = toile(L, H)
    ajouter(fond.copy(), 500)
    for k in range(0, len(ordre), 4):
        for j, i in ordre[k:k + 4]:
            en_cours[j, i] = complet[j, i]
        ajouter(poser(fond.copy(), en_cours, x, y), 55, curseur=ordre[min(k + 3, len(ordre) - 1)])
    ajouter(poser(fond.copy(), complet, x, y), 700)

    # 2. On cache la grille et on lance l'animation : il marche sur place, et cligne des yeux
    for pas in range(8):
        sprite = mascotte(jambes=pas % 2, cligne=(pas == 5))
        decale = 1 if pas % 2 else 0
        ajouter(poser(fond.copy(), sprite, x, y - decale), 160, grille=False)

    # 3. On change de palette : le dessin se recolore tout seul
    for nom in ["PICO-8", "Game Boy", "Sweetie 16", "Néon"]:
        f = np.zeros((H, L, 4), np.uint8)
        f[...] = (*fond_de_palette(nom), 255)
        for pas in range(4):
            sprite = vers_palette(mascotte(jambes=pas % 2), nom)
            ajouter(poser(f.copy(), sprite, x, y - (pas % 2)), 190, grille=False, texte=nom)
    ajouter(poser(fond.copy(), complet, x, y), 900, grille=False)

    images = [c for c, _ in cadres]
    # Une seule palette pour tout le GIF : aucune couleur ne bave d'une image à l'autre
    planche = Image.new("RGB", (images[0].width, images[0].height * len(images)))
    for n, im in enumerate(images):
        planche.paste(im, (0, n * im.height))
    pal = planche.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    sortie = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in images]
    sortie[0].save(chemin, save_all=True, append_images=sortie[1:], loop=0,
                   duration=[d for _, d in cadres], disposal=1, optimize=False)


def palettes_png(chemin):
    noms = ["PICO-8", "Game Boy", "Sweetie 16", "Endesga 32", "Crunch Crab",
            "Commodore 64", "NES (extrait)", "Néon", "Noir & blanc"]
    col, lig, E, ecart = 3, 3, 16, 10     # cases de 25 × 18 pixels × 16 = 400 × 288
    cw, ch = 25 * E, 18 * E
    image = Image.new("RGB", (col * cw + (col + 1) * ecart, lig * ch + (lig + 1) * ecart), FOND)
    for n, nom in enumerate(noms):
        case = np.zeros((18, 25, 4), np.uint8)
        case[...] = (*fond_de_palette(nom), 255)
        poser(case, vers_palette(mascotte(), nom), 5, 2)
        grand = Image.fromarray(moteur.agrandir(case, E), "RGBA").convert("RGB")
        etiquette(grand, nom, 12, ch - 56, taille=24)
        cx, cy = n % col, n // col
        image.paste(grand, (ecart + cx * (cw + ecart), ecart + cy * (ch + ecart)))
    image.save(chemin, optimize=True)


if __name__ == "__main__":
    docs = os.path.join(RACINE, "docs")
    os.makedirs(docs, exist_ok=True)
    demo_gif(os.path.join(docs, "demo.gif"))
    palettes_png(os.path.join(docs, "palettes.png"))
    print("Images créées : docs/demo.gif, docs/palettes.png")
