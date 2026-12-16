# ComfyUI de base + ComfyUI-Manager. Les custom nodes vivent dans un volume.
# Pas d'image Docker officielle Comfy-Org : on construit depuis les sources.
FROM python:3.12-slim

# Versions figées : changer ces valeurs puis `docker compose build`.
ARG COMFYUI_VERSION=v0.48.2
# cu130 = CUDA 13, requis pour les GPU Blackwell (RTX 50xx). Les wheels
# PyTorch embarquent CUDA : seul le pilote NVIDIA de l'hôte est nécessaire.
ARG TORCH_VERSION=2.14.1
ARG TORCH_INDEX=https://download.pytorch.org/whl/cu130

RUN apt-get update \
    && apt-get install -y --no-install-recommends git libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth 1 --branch ${COMFYUI_VERSION} \
    https://github.com/Comfy-Org/ComfyUI.git /opt/ComfyUI

WORKDIR /opt/ComfyUI

# PyTorch CUDA d'abord, sinon requirements.txt installerait la version PyPI.
RUN pip install --no-cache-dir "torch==${TORCH_VERSION}" torchvision torchaudio \
        --index-url ${TORCH_INDEX} \
    && pip install --no-cache-dir -r requirements.txt

# Couche séparée, après PyTorch, pour ne pas invalider son cache.
# - ffmpeg : appelé directement par des custom nodes vidéo/audio (MAINodes, h3-editor…).
# - gcc + libc6-dev : Triton (utilisé par PyTorch pour certains kernels GPU)
#   compile un module C au premier lancement ; sans compilateur, « Failed to find C compiler ».
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*

# ComfyUI-Manager intégré (activé par --enable-manager). Contraintes : figent la
# build CUDA de torch pour les dépendances des custom nodes (entrypoint.sh).
RUN pip install --no-cache-dir -r manager_requirements.txt \
    && pip freeze | grep -E '^(torch|torchvision|torchaudio)==' > /opt/constraints.txt

# Réinstalle les dépendances des custom nodes à chaque démarrage (voir le script).
COPY --chmod=755 entrypoint.sh /usr/local/bin/entrypoint.sh

EXPOSE 8188

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
# --enable-manager : ComfyUI-Manager intégré (installation des custom nodes).
CMD ["python", "main.py", "--listen", "0.0.0.0", "--port", "8188", "--enable-manager"]
