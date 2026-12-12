# ComfyUI de base, sans custom nodes.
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

EXPOSE 8188

CMD ["python", "main.py", "--listen", "0.0.0.0", "--port", "8188"]
