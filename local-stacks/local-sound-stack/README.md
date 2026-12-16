# local-sound-stack : synthèse vocale et clonage de voix avec Chatterbox

Sert [Chatterbox Multilingual V3](https://github.com/resemble-ai/chatterbox) (Resemble AI, licence MIT) sur le GPU, avec une UI Gradio. Il gère 23 langues, dont le français, et clone une voix à partir d'un court extrait audio.

> Chatterbox n'est plus maintenu depuis août 2026 (le code reste public en archive). Le `Dockerfile` fige le dernier commit.

## Pourquoi une stack séparée

Comme `local-text-stack` et `local-image-stack`, elle expose **le port `8080`** : la VRAM est partagée, une seule stack tourne à la fois. Arrêter l'autre avant de démarrer celle-ci :

```powershell
cd ..\local-image-stack; docker compose down
cd ..\local-sound-stack; docker compose up -d
```

## Fichiers

| Fichier | Contenu |
|---|---|
| `Dockerfile` | Chatterbox construit depuis les sources, commit figé (`CHATTERBOX_COMMIT`). PyTorch CUDA 13 (`TORCH_VERSION`) imposé à la place du `torch==2.6.0` du projet, qui ne gère pas les RTX 50xx. |
| `docker-compose.yml` | Service `chatterbox` : GPU, port, cache des modèles, historique. |
| `output/` | Créé au démarrage, ignoré par git : historique des extraits chargés et des audios générés. |
| `patch_app.py` | Retouches de l'app appliquées au build : serveur MCP désactivé, seed toujours fixée et affichée. |
| `.env.example` | Variables à surcharger (`MODELS_DIR`, `CHATTERBOX_PORT`). Copier en `.env` si besoin. |

## Prérequis

- Docker Desktop (backend WSL2).
- Pilote NVIDIA ≥ 580 (PyTorch `cu130`), comme `local-image-stack`.

## Démarrage

```powershell
cd local-stacks/local-sound-stack
docker compose up -d --build   # construit l'image et démarre
docker compose logs -f         # suit les logs (téléchargement des poids au premier lancement)
docker compose down            # arrête la stack
```

UI : http://localhost:8080, une fois que les logs affichent `Model loaded successfully` puis `Running on local URL`.

Les poids (quelques Go, dépôt Hugging Face `ResembleAI/chatterbox`) sont téléchargés au premier lancement dans `S:\AI Models\Audio\huggingface`. Les lancements suivants ne retéléchargent rien.

## Historique

Gradio écrit tout ce qui passe par l'UI dans `output\` : extraits chargés (nom d'origine) et audios générés (`audio.wav`). Chaque fichier est dans un sous-dossier au nom aléatoire : trier par date dans l'Explorateur.

Rien n'est effacé automatiquement. Supprimer à la main ce qui ne sert plus, en évitant un fichier encore affiché dans la page ouverte (son lecteur ne marcherait plus).

## Cloner une voix

1. **Language** : `fr`.
2. **Reference Audio File** : remplacer l'exemple par ton extrait (upload ou micro).
3. **Text to synthesize** : le texte à dire (300 caractères max par génération).
4. **Generate**.

Avec **Random seed** à `0`, une seed est tirée au hasard et affichée sous le résultat (**Seed utilisée**). Pour refaire une prise réussie ou la comparer à d'autres réglages, recopier cette valeur dans **Random seed**.

Pour un bon résultat :
- un extrait de **10 secondes environ**, une seule voix, sans musique ni bruit de fond ;
- un extrait **dans la langue générée** : une référence anglaise pour un texte français donne un accent. Si c'est inévitable, mettre **CFG/Pace** à `0` ;
- **Exaggeration** (0,5 par défaut) règle l'expressivité ; la monter rend la voix plus théâtrale et plus rapide, baisser alors CFG/Pace vers `0,3`.

Chaque fichier généré contient un filigrane audio inaudible (Perth), ajouté par Chatterbox.
