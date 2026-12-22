# Modèle OpenPose BODY_25

Fichiers attendus :

- `pose_deploy.prototxt` : définition du réseau Caffe.
- `pose_iter_584000.caffemodel` : poids pré-entraînés BODY_25 (environ 100 Mio).

## Téléchargement

```powershell
python scripts/download_models.py
```

Le script utilise le miroir Hugging Face `camenduru/openpose` et vérifie la
taille ainsi que l'empreinte SHA-256. Source d'origine :
<https://github.com/CMU-Perceptual-Computing-Lab/openpose>.

## Licence

Les fichiers du modèle sont soumis à la licence OpenPose « Academic or
Non-Profit Organization Noncommercial Research Use Only ». Voir
`docs/LICENSE_OpenPose.txt` et `THIRD_PARTY_NOTICES.md`. **Ne pas les
rediffuser publiquement et ne pas les inclure dans une publication ou un dépôt
public sans vérifier les droits.**
