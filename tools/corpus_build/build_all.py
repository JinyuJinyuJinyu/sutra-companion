"""Regenerate corpus/*.json and corpus/programs/*.json from the generators in this directory.

Usage (from anywhere): python tools/corpus_build/build_all.py
Set SUTRA_CORPUS_OUT=/some/dir to write elsewhere, e.g. to check that a rebuild is identical:
    SUTRA_CORPUS_OUT=/tmp/c python tools/corpus_build/build_all.py && diff -r /tmp/c corpus
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# generator -> corpus files it writes
GENERATORS = {
    "heart.py": ["heart_sutra"],
    "dabei.py": ["great_compassion_mantra"],
    "verses.py": ["incense_praise", "sutra_opening_verse", "three_refuges", "dedication_verse", "universal_dedication",
                  "praise_amitabha", "nianfo", "four_great_vows", "repentance_verse", "samantabhadra_admonition"],
    "rebirth.py": ["rebirth_mantra"],
    "amitabha.py": ["amitabha_sutra"],
    "pumen.py": ["universal_gate"],
    "liturgy2.py": ["lotus_pool_invocation", "shurangama_invocation", "pure_land_vow", "weituo_praise", "qielan_praise"],
    "tsm.py": ["ten_small_mantras"],
    "lyz.py": ["shurangama_mantra"],          # reads data/corpus_src/web/zhws_lengyan_shenzhou.wiki
    "dcf.py": ["great_repentance"],
    "diamond.py": ["diamond_sutra"],
    "gcr.py": ["great_compassion_invocation", "willow_water_praise", "great_compassion_repentance_1",
               "great_compassion_repentance_2", "great_compassion_repentance_3", "great_compassion_repentance_4",
               "avalokitesvara_praise"],
    "chant_book.py": ["rebirth_preface", "amitabha_recitation", "bowing_vows", "pure_land_prayer",
                      "ten_directions_homage", "vow_completion", "pure_land_dedication", "compassion_dedication",
                      "offering_invocation", "offering_homages", "food_transformation_mantra",
                      "food_offering_verse", "heavenly_offering_praise"],
    "programs.py": ["programs/morning_service", "programs/evening_service", "programs/great_compassion_repentance_service",
                    "programs/nianfo_service", "programs/refuges_dedication", "programs/food_offering",
                    "programs/test1219"],  # last
}

for script in GENERATORS:
    print(f"== {script}", flush=True)
    subprocess.run([sys.executable, str(HERE / script)], cwd=HERE, check=True)
