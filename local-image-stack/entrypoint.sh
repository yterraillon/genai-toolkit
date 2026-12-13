#!/bin/sh
# Réinstalle les dépendances des custom nodes avant de lancer ComfyUI.
#
# Le code des nodes vit dans le volume custom_nodes et survit à la recréation
# du conteneur ; leurs dépendances Python vivent dans l'image et disparaissent.
# Ce script les remet en place à chaque démarrage. Le cache pip (volume) évite
# de tout retélécharger : quelques secondes quand rien n'a changé.
#
# Les contraintes figent torch/torchvision/torchaudio : un node ne peut pas
# remplacer la build CUDA. Un node dont les dépendances échouent est signalé,
# sans bloquer le démarrage.

for req in /opt/ComfyUI/custom_nodes/*/requirements.txt; do
    [ -f "$req" ] || continue
    node=$(basename "$(dirname "$req")")
    echo "[entrypoint] dépendances de $node"
    if ! pip install --quiet --root-user-action=ignore \
            -c /opt/constraints.txt -r "$req"; then
        echo "[entrypoint] ÉCHEC pour $node : ce node risque de ne pas se charger" >&2
    fi
done

exec "$@"
