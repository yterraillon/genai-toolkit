# local-image-stack : génération d'images avec ComfyUI

Sert [ComfyUI](https://github.com/Comfy-Org/ComfyUI) sur le GPU, avec les modèles de `S:\AI Models\Images`. ComfyUI-Manager est activé pour installer des custom nodes.

## Pourquoi une stack séparée

`local-text-stack` (llama-swap) et ComfyUI se partagent les 12 Go de VRAM sans se coordonner. Pour qu'ils ne se marchent pas dessus, les deux stacks exposent **le même port `8080`** : la seconde refuse de démarrer (`port is already allocated`) tant que la première tourne.

```powershell
cd ..\local-text-stack;  docker compose down
cd ..\local-image-stack; docker compose up -d
```

## Fichiers

| Fichier | Contenu |
|---|---|
| `Dockerfile` | ComfyUI construit depuis les sources (pas d'image officielle), avec ComfyUI-Manager, ffmpeg (utilisé par les custom nodes vidéo/audio) et gcc (requis par Triton pour compiler ses kernels GPU). Versions figées : `COMFYUI_VERSION`, `TORCH_VERSION`. |
| `entrypoint.sh` | Réinstalle les dépendances des custom nodes au démarrage, puis lance ComfyUI. |
| `docker-compose.yml` | Service `comfyui` : GPU, port, volumes. |
| `.env.example` | Variables à surcharger (`MODELS_DIR`, `WORKFLOWS_DIR`, `COMFYUI_PORT`). Copier en `.env` si besoin. |
| `output/`, `input/` | Créés au démarrage, ignorés par git : images générées et images importées. |

## Prérequis

- Docker Desktop (backend WSL2), disque des images Docker sur `S:` (l'image fait ~10 Go).
- Pilote NVIDIA ≥ 580 : l'image utilise PyTorch CUDA 13 (`cu130`), requis pour la RTX 5070 (Blackwell).

## Démarrage

```powershell
cd local-stacks/local-image-stack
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

## Custom nodes

Un workflow venu d'ailleurs utilise souvent des nodes absents de ComfyUI de base (cadres rouges, « missing nodes »). Pour les installer : **Manager → Install Missing Custom Nodes**, installer chaque node proposé, puis **Restart** dans le Manager.

Un pack affiché avec **Search** au lieu d'**Install** : l'ID noté dans le workflow ne correspond pas à celui du registre (ex. `comfyui-pixaroma` contre `ComfyUI-Pixaroma`). Le chercher par son nom dans **Manager → Custom Nodes Manager**.

Les nodes désactivés (bypass, muet) d'un workflow n'apparaissent pas dans la liste des manquants : il faut installer leur pack avant de les réactiver.

Ce qui persiste, et où :

| Partie | Emplacement | Persistance |
|---|---|---|
| Code des nodes | volume `comfyui-custom-nodes` (`custom_nodes/`) | Survit à tout, y compris `--build` et `down`. |
| Dépendances Python | `site-packages` de l'image | Perdues à la recréation du conteneur : `entrypoint.sh` les réinstalle à chaque démarrage. |
| Téléchargements pip | volume `comfyui-pip-cache` | Rend cette réinstallation rapide. |

`torch`, `torchvision` et `torchaudio` sont figés (`/opt/constraints.txt`) lors de cette réinstallation : un node ne peut pas remplacer la build CUDA. Un node qui exige une autre version est signalé dans les logs (`[entrypoint] ÉCHEC pour …`) sans bloquer le démarrage.

**« This action is not allowed by the current security configuration »** : voir le terminal (`docker compose logs comfyui`).
- `flagged CNR version is blocked` : la version est signalée sur le registre Comfy (souvent par son scanner automatique, même pour des packs très utilisés). ComfyUI écoute sur `0.0.0.0` dans le conteneur, donc le Manager bloque ces versions. Après vérification du pack, ajouter son ID registre dans `user/__manager/nodepack-whitelist.list` (volume `comfyui-user`, pris en compte sans redémarrage) :
  `docker exec comfyui sh -c 'echo comfyui-kjnodes >> /opt/ComfyUI/user/__manager/nodepack-whitelist.list'`
  Statut d'un pack : `https://api.comfy.org/nodes/<id>/install`.
- Pack absent du registre : installation par URL git, bloquée par `allow_git_url_install = False` (`config.ini`). Plutôt que de l'autoriser, relire le dépôt puis le cloner à la main, au commit voulu ; `entrypoint.sh` installe ses dépendances au redémarrage :
  `docker exec comfyui git clone https://github.com/<auteur>/<pack>.git /opt/ComfyUI/custom_nodes/<pack>` puis `docker compose restart`.

Supprimer un node : le désinstaller depuis le Manager, ou `docker exec comfyui rm -rf /opt/ComfyUI/custom_nodes/<node>` puis `docker compose restart`.

Repartir de zéro : `docker compose down` puis `docker volume rm local-image-stack_comfyui-custom-nodes`.

## Dépannage

- **`port is already allocated`** : l'autre stack tourne. `docker compose down` dans `local-text-stack`.
- **Conteneur démarré mais `localhost:8080` refuse la connexion** : il a été créé pendant un conflit de port et n'a pas de redirection (`docker port comfyui` ne renvoie rien). `docker compose up -d --force-recreate`.
- **Premier chargement d'un modèle lent** : lecture depuis `S:` à travers le montage Windows → WSL2. Les suivants profitent du cache.
- **Manque de VRAM** : ComfyUI décharge vers la RAM automatiquement. Si ça ne suffit pas, ajouter `--lowvram` à la commande (`command:` dans le compose). WSL dispose de 24 Go de RAM (`%USERPROFILE%\.wslconfig`).
- **Un custom node ne se charge pas** (`IMPORT FAILED` dans les logs) : chercher `[entrypoint] ÉCHEC` dans `docker compose logs` ; souvent un conflit de version avec torch. Le supprimer ou chercher une alternative.
- **Vérifier que le GPU est vu** : `docker exec comfyui python -c "import torch; print(torch.cuda.get_device_name(0))"`.
