"""Retouches de multilingual_app.py, appliquées au build (voir Dockerfile).

Chaque remplacement doit trouver son texte exactement une fois : sinon le build
échoue, plutôt que de produire une app à moitié modifiée.
"""
import sys
from pathlib import Path

PATCHES = [
    # Serveur MCP inutile ici, et il exigerait l'extra gradio[mcp].
    ("demo.launch(mcp_server=True)", "demo.launch()"),
    # Seed 0 : l'app d'origine ne fixe aucune seed, la génération n'est donc pas
    # reproductible. On tire une vraie seed, qu'on applique et qu'on renvoie.
    (
        "    if seed_num_input != 0:\n        set_seed(int(seed_num_input))\n",
        "    seed_used = int(seed_num_input) if seed_num_input else random.randint(1, 2**31 - 1)\n"
        "    set_seed(seed_used)\n"
        "    print(f\"Seed: {seed_used}\")\n",
    ),
    (
        "    return (current_model.sr, wav.squeeze(0).numpy())\n",
        "    return (current_model.sr, wav.squeeze(0).numpy()), seed_used\n",
    ),
    # Affiche la seed utilisée sous le lecteur audio.
    (
        '            audio_output = gr.Audio(label="Output Audio")\n',
        '            audio_output = gr.Audio(label="Output Audio")\n'
        '            seed_output = gr.Number(label="Seed utilisée (à recopier dans Random seed pour reproduire)", precision=0, interactive=False)\n',
    ),
    ("        outputs=[audio_output],\n", "        outputs=[audio_output, seed_output],\n"),
]

path = Path(sys.argv[1])
source = path.read_text(encoding="utf-8")
for old, new in PATCHES:
    count = source.count(old)
    if count != 1:
        sys.exit(f"patch_app.py : {count} occurrence(s) au lieu d'une pour :\n{old}")
    source = source.replace(old, new)
path.write_text(source, encoding="utf-8")
print(f"{len(PATCHES)} retouches appliquées à {path}")
