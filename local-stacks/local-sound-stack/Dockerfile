# Chatterbox Multilingual (Resemble AI) : synthèse vocale et clonage de voix.
# Projet archivé depuis août 2026 (plus maintenu) : on fige un commit.
FROM python:3.12-slim

# Versions figées : changer ces valeurs puis `docker compose build`.
# Dernier commit du dépôt (4 nov. 2026), version 0.1.7.
ARG CHATTERBOX_COMMIT=ab55923c27757c90cfcc407baa57dc25a7d25217
# Chatterbox fige torch==2.6.0, sans support Blackwell (RTX 50xx).
# On impose la même build CUDA 13 que local-image-stack.
ARG TORCH_VERSION=2.14.1
ARG TORCH_INDEX=https://download.pytorch.org/whl/cu130

# - git : dépendance resemble-perth installée depuis GitHub.
# - gcc/g++ : compilation de spacy-pkuseg si aucune wheel n'est dispo.
# - ffmpeg : décodage des fichiers audio de référence (mp3, m4a…).
RUN apt-get update \
    && apt-get install -y --no-install-recommends git gcc g++ ffmpeg libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

# PyTorch CUDA d'abord, puis ses versions exactes deviennent des « overrides »
# pour que Chatterbox ne réinstalle pas torch 2.6.0.
RUN uv pip install --system --no-cache "torch==${TORCH_VERSION}" torchaudio \
        --index-url ${TORCH_INDEX} \
    && pip freeze | grep -E '^(torch|torchaudio)==' > /opt/overrides.txt

RUN git clone https://github.com/resemble-ai/chatterbox.git /opt/chatterbox \
    && git -C /opt/chatterbox checkout ${CHATTERBOX_COMMIT}

WORKDIR /opt/chatterbox

RUN uv pip install --system --no-cache --override /opt/overrides.txt \
        --extra-index-url ${TORCH_INDEX} --index-strategy unsafe-best-match \
        -e .

# Retouches de l'app : serveur MCP désactivé, seed toujours fixée et affichée.
# Détail dans patch_app.py.
COPY patch_app.py /opt/patch_app.py
RUN python /opt/patch_app.py multilingual_app.py

# Gradio lit son adresse et son port dans ces variables.
ENV GRADIO_SERVER_NAME=0.0.0.0 \
    GRADIO_SERVER_PORT=7860 \
    GRADIO_ANALYTICS_ENABLED=False \
    # V3 = dernier modèle multilingue (l'app charge V2 par défaut).
    CHATTERBOX_MULTILINGUAL_T3_MODEL=v3 \
    # Poids téléchargés depuis Hugging Face au premier lancement, dans le volume monté.
    HF_HOME=/models/huggingface

EXPOSE 7860

CMD ["python", "multilingual_app.py"]
