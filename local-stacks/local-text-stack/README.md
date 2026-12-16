# local-text-stack : LLM locaux avec llama.cpp + llama-swap

Sert les modèles GGUF de `S:\AI Models` derrière **une seule API compatible OpenAI**, sur le GPU, avec chargement et déchargement automatiques des modèles.

## Les briques

| Brique | Rôle |
|---|---|
| [llama.cpp](https://github.com/ggml-org/llama.cpp) / `llama-server` | Moteur d'inférence. Charge **un** fichier GGUF sur le GPU et expose une API OpenAI. |
| [llama-swap](https://github.com/mostlygeek/llama-swap) | Proxy devant `llama-server`. Lit le champ `model` de chaque requête, lance le `llama-server` correspondant, arrête le précédent (swap) et le décharge après une période d'inactivité (`ttl`). Fournit aussi une UI web. |

Les deux tournent dans **un seul conteneur** : l'image `ghcr.io/mostlygeek/llama-swap:unified-cuda13` contient llama-swap et un `llama-server` compilé depuis les sources. llama-swap lance `llama-server` en sous-processus.

```
 client (curl, IDE, Open WebUI…)
        │  http://localhost:8080/v1/chat/completions  {"model": "qwen3", …}
        ▼
┌──────────────── conteneur llama-swap (unified-cuda13) ───────────────┐
│  llama-swap :8080  ── UI /ui, API OpenAI, /running, /logs            │
│      │ lance / arrête selon "model"                                  │
│      ▼                                                               │
│  llama-server --port 1000x -m /models/…gguf   (un modèle à la fois)  │
└──────────────────────────────────────────────────────────────────────┘
        │ GPU (RTX 5070, CUDA 13)           ▲ /models (lecture seule)
        ▼                                   │
     NVIDIA                          S:\AI Models
```

## Fichiers

| Fichier | Contenu |
|---|---|
| `docker-compose.yml` | Service `llama-swap` : image, GPU, port, volumes. |
| `config.yaml` | Config llama-swap : liste des modèles et flags `llama-server`. Rechargée à chaud. |
| `.env.example` | Variables à surcharger (`MODELS_DIR`, `LLAMA_SWAP_PORT`). Copier en `.env` si besoin. |

## Prérequis

- Docker Desktop avec le backend WSL2.
- Pilote NVIDIA récent (≥ 580, pour CUDA 13). La RTX 5070 (Blackwell) **exige** l'image `cuda13` ; l'image `unified-cuda` (CUDA 12) ne couvre que Pascal → Ada.
- Vérifier que Docker voit le GPU :
  ```powershell
  docker run --rm --gpus all ubuntu nvidia-smi
  ```

## Démarrage

Partage le port `8080` (et la VRAM) avec [`local-image-stack`](../local-image-stack/README.md) : arrêter l'autre stack avant de démarrer celle-ci.

```powershell
cd local-stacks/local-text-stack
docker compose up -d          # démarre la stack
docker compose logs -f        # suit les logs
docker compose down           # arrête la stack
docker compose pull; docker compose up -d   # met à jour l'image
```

Aucun modèle n'est chargé au démarrage : le premier appel à un modèle le charge.

## Utilisation

- **UI** : http://localhost:8080/ui (playground, modèles chargés, logs, déchargement manuel).
- **API OpenAI** : `http://localhost:8080/v1` (sans clé API).

```powershell
# Modèles disponibles
curl.exe http://localhost:8080/v1/models

# Chat
Invoke-RestMethod -Method Post -Uri http://localhost:8080/v1/chat/completions `
  -ContentType 'application/json' `
  -Body '{"model":"qwen3","messages":[{"role":"user","content":"Bonjour !"}]}' |
  ForEach-Object { $_.choices[0].message.content }

# Modèle chargé en ce moment
curl.exe http://localhost:8080/running

# Décharger tous les modèles (libère la VRAM)
curl.exe -X POST http://localhost:8080/api/models/unload
```

Modèles configurés :

| ID | Alias | Fichier | Contexte |
|---|---|---|---|
| `qwen2.5-coder-14b` | `coder` | `Coding/qwen2.5-coder-14b-instruct-q4_k_m.gguf` | 16k |
| `qwen3-14b` | `qwen3` | `Generaliste/Qwen3-14B-Q4_K_M.gguf` | 16k |
| `qwen3.5-9b-uncensored` | `uncensored` | `Generaliste/Qwen3.5-9B-Ultra-Uncensored-Heretic-Q4_K_M.gguf` | 32k |
| ~~`olala-7a1b`~~ | `olala` | `Generaliste/Olala-v1.0-mini-7A1B-q8_0-safe2.gguf` | désactivé : architecture `olala` inconnue de llama.cpp |

Pour Qwen3, ajouter `/no_think` au message désactive le raisonnement.
Pour Qwen3.5, passer `"chat_template_kwargs": {"enable_thinking": false}` dans le corps de la requête.

### Brancher un client

Tout client compatible OpenAI fonctionne (Continue, Open WebUI, Aider, SDK `openai`…) avec :
- base URL : `http://localhost:8080/v1`
- clé API : n'importe quelle valeur (non vérifiée)
- modèle : un ID ou un alias du tableau ci-dessus

llama-swap expose aussi `/v1/messages` (format Anthropic).

## Ajouter un modèle

1. Déposer le `.gguf` dans `S:\AI Models` (sous-dossier au choix).
2. Ajouter une entrée dans `config.yaml` :
   ```yaml
     mon-modele:
       name: Mon modèle (Q4_K_M)
       cmd: ${server} -m /models/Dossier/mon-modele.gguf -c 16384
       aliases:
         - mm
       ttl: 600
   ```
3. Enregistrer : llama-swap recharge la config tout seul (pas de redémarrage).

Le chemin dans `cmd` est celui **du conteneur** : `S:\AI Models\X\y.gguf` → `/models/X/y.gguf`.

## Réglages

Flags communs (macro `server` dans `config.yaml`) :

| Flag | Effet |
|---|---|
| `-ngl 99` | Toutes les couches sur le GPU. Baisser pour déborder sur le CPU (plus lent). |
| `--flash-attn on` | Attention plus rapide, moins de VRAM. |
| `--jinja` | Utilise le chat template du GGUF (nécessaire pour le tool calling). |
| `-ctk q8_0 -ctv q8_0` | KV cache quantifié : ~2× moins de VRAM pour le contexte, perte négligeable. |

Par modèle :
- `-c` : taille du contexte. C'est le principal levier de VRAM. Avec 12 Go, un 14B en Q4_K_M (~8,4 Go) tient avec 16k de contexte.
- `ttl` : secondes d'inactivité avant déchargement (600 = 10 min ; 0 = jamais).

Un seul modèle tourne à la fois. Pour en garder plusieurs chargés simultanément (petits modèles), voir `groups` dans la [doc de configuration](https://github.com/mostlygeek/llama-swap/blob/main/docs/config.example.yaml).

## Dépannage

- **`port is already allocated`** : `local-image-stack` tourne. `docker compose down` dans ce dossier-là d'abord.
- **Conteneur démarré mais `localhost:8080` refuse la connexion** : il a été créé pendant un conflit de port et n'a pas de redirection (`docker port llama-swap` ne renvoie rien). `docker compose up -d --force-recreate`.
- **Premier chargement lent (~80 s pour un 14B)** : les modèles sont lus sur `S:` à travers le montage Windows → WSL2, qui est lent. Les chargements suivants profitent du cache. Pour aller plus vite, copier les modèles dans le système de fichiers WSL (par ex. un volume Docker) et pointer `MODELS_DIR` dessus.
- **`upstream command exited prematurely`** : `llama-server` a planté au démarrage. Lancer la commande à la main pour voir l'erreur :
  ```powershell
  docker exec llama-swap llama-server -ngl 99 -m /models/Dossier/modele.gguf -c 4096 --port 10099
  ```
  Causes fréquentes : chemin faux, architecture non supportée par llama.cpp, VRAM insuffisante.
- **Manque de VRAM (OOM)** : baisser `-c`, ou `-ngl`, ou prendre une quantification plus petite. Fermer les autres applis qui utilisent le GPU.
- **Logs** : `docker compose logs -f`, ou http://localhost:8080/ui, ou `curl.exe http://localhost:8080/logs`.
- **Figer la version** : remplacer `unified-cuda13` par un tag épinglé (voir les [tags publiés](https://github.com/mostlygeek/llama-swap/pkgs/container/llama-swap)) pour éviter qu'un `pull` change llama.cpp.
- **Accès réseau** : le port est publié sur `127.0.0.1` seulement. Pour ouvrir au LAN, changer le mapping dans `docker-compose.yml` **et** ajouter des `apiKeys` dans `config.yaml`.
