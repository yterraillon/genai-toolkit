# local-image-stack : génération d'images avec ComfyUI

Sert [ComfyUI](https://github.com/Comfy-Org/ComfyUI) sur le GPU, avec les modèles de `S:\AI Models\Images`. Installation de base, sans custom nodes.

## Pourquoi une stack séparée

`local-text-stack` (llama-swap) et ComfyUI se partagent les 12 Go de VRAM sans se coordonner. Pour qu'ils ne se marchent pas dessus, les deux stacks exposent **le même port `8080`** : la seconde refuse de démarrer (`port is already allocated`) tant que la première tourne.

```powershell
cd ..\local-text-stack;  docker compose down
cd ..\local-image-stack; docker compose up -d
```

## Fichiers

| Fichier | Contenu |
|---|---|
| `Dockerfile` | ComfyUI construit depuis les sources (pas d'image officielle). Versions figées : `COMFYUI_VERSION`, `TORCH_VERSION`. |
| `docker-compose.yml` | Service `comfyui` : GPU, port, volumes. |
| `.env.example` | Variables à surcharger (`MODELS_DIR`, `WORKFLOWS_DIR`, `COMFYUI_PORT`). Copier en `.env` si besoin. |
| `output/`, `input/` | Créés au démarrage, ignorés par git : images générées et images importées. |

## Prérequis

- Docker Desktop (backend WSL2), disque des images Docker sur `S:` (l'image fait ~10 Go).
- Pilote NVIDIA ≥ 580 : l'image utilise PyTorch CUDA 13 (`cu130`), requis pour la RTX 5070 (Blackwell).

## Démarrage

```powershell
cd local-image-stack
docker compose up -d --build   # construit l'image (premier lancement ~10 min) et démarre
docker compose logs -f         # suit les logs
docker compose down            # arrête la stack
```

UI : http://localhost:8080

Mettre à jour ComfyUI : changer `COMFYUI_VERSION` dans le `Dockerfile` (et le tag `image:` du compose), puis `docker compose up -d --build`.

## Modèles

`S:\AI Models\Images` est monté comme dossier `models/` de ComfyUI. Ranger chaque fichier selon son type :

| Dossier | Contenu |
|---|---|
| `checkpoints\` | Checkpoints complets en un fichier (SD 1.5, SDXL : UNet + VAE + CLIP). |
| `diffusion_models\` | Modèle de diffusion seul (Z-Image, Flux, Qwen-Image…). |
| `text_encoders\` | Encodeurs de texte (CLIP, T5, Qwen…) des modèles en fichiers séparés. |
| `vae\` | VAE des modèles en fichiers séparés. |
| `loras\`, `upscale_models\`, `controlnet\`, `embeddings\`, `clip_vision\` | Compléments. |

Les nouveaux fichiers apparaissent après **R** (rafraîchir) dans l'UI, sans redémarrage.

Télécharger depuis Hugging Face avec les liens `/resolve/main/…` : les liens `/blob/main/…` donnent la page HTML, pas le fichier.

Pour démarrer : **Workflow → Browse Templates** propose un workflow prêt à l'emploi par modèle, avec la liste des fichiers attendus.

## Workflows

`S:\AI Models\Workflows` est monté comme dossier des workflows de ComfyUI (`user/default/workflows`). Un `.json` déposé dans ce dossier apparaît dans la liste **Workflows** de l'UI, et un workflow sauvegardé depuis l'UI arrive dans ce dossier.

Les workflows ne sont pas versionnés dans ce dépôt : ce sont souvent des fichiers lourds venus d'ailleurs.

## Dépannage

- **`port is already allocated`** : l'autre stack tourne. `docker compose down` dans `local-text-stack`.
- **Conteneur démarré mais `localhost:8080` refuse la connexion** : il a été créé pendant un conflit de port et n'a pas de redirection (`docker port comfyui` ne renvoie rien). `docker compose up -d --force-recreate`.
- **Premier chargement d'un modèle lent** : lecture depuis `S:` à travers le montage Windows → WSL2. Les suivants profitent du cache.
- **Manque de VRAM** : ComfyUI décharge vers la RAM automatiquement. Si ça ne suffit pas, ajouter `--lowvram` à la commande (`command:` dans le compose). WSL dispose de 24 Go de RAM (`%USERPROFILE%\.wslconfig`).
- **Vérifier que le GPU est vu** : `docker exec comfyui python -c "import torch; print(torch.cuda.get_device_name(0))"`.
