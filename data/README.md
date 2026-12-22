# Données du projet

## Contenu

| Élément | Rôle | Origine |
|---|---|---|
| `annotations/person_keypoints_val2017.json` | Vérité terrain COCO-17 | COCO 2017 |
| `annotations/instances_val2017.json` | Contexte / statistiques | COCO 2017 |
| `eval/manifest.json` | 24 images d'évaluation stratifiées | Généré par `scripts/prepare_coco_subset.py` |
| `eval/images/*.jpg` | Images d'évaluation | CDN COCO |
| `samples/opencv_pose.png` | Image de démonstration simple | `opencv_extra` |
| `samples/gallery/*.jpg` | 3 scènes multi-personnes | COCO val2017 |
| `samples/manifest.json` | Traçabilité de la galerie | Généré |

Le fichier `annotations_trainval2017.zip` (environ 241 Mio) n'est pas nécessaire
au fonctionnement de l'application une fois les fichiers extraits. Il peut être
supprimé pour alléger le dossier.

## Télécharger les annotations

```powershell
curl.exe -L -o data/annotations_trainval2017.zip http://images.cocodataset.org/annotations/annotations_trainval2017.zip
```

Extraire uniquement `annotations/person_keypoints_val2017.json` vers
`data/annotations/`, puis lancer :

```powershell
python scripts/prepare_coco_subset.py
```

## Protocole de sélection

Le sous-ensemble d'évaluation est **déterministe**. Les images admissibles
contiennent exactement une annotation personne non-`crowd`, au moins 12 points
annotés, et leur petite dimension est au moins 480 px. Elles sont réparties en
trois strates selon la surface relative de la boîte englobante :

| Strate | Surface relative | Nombre |
|---|---|---:|
| Grande | ≥ 30 % | 8 |
| Moyenne | 12 % à 30 % | 8 |
| Petite | 4 % à 12 % | 8 |

Dans chaque strate, les huit premières images selon un hachage SHA-256 stable
sont retenues. Aucune image n'est choisie d'après le résultat du modèle.

## Limites de l'échantillon

- 24 images ne constituent pas un benchmark complet ; les intervalles de
  confiance sont larges et ne décrivent que cet échantillon.
- Le modèle BODY_25 pré-entraîné a été entraîné sur COCO (entre autres). Il
  s'agit donc d'une évaluation **dans le domaine d'entraînement**, pas d'un test
  de généralisation à une nouvelle population.
- Les images sont issues de Flickr et ne représentent pas un échantillon
  démographiquement équilibré.
- L'évaluation ne mesure pas les faux positifs : pour chaque image, la
  prédiction retenue est celle qui maximise l'OKS avec l'unique personne
  annotée.

## Licences

Voir `THIRD_PARTY_NOTICES.md` à la racine. Les URL des images sont conservées
dans les manifestes (champs `coco_url`, `flickr_url`).
