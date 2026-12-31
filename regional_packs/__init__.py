"""
Build the region packs a Backyard Chirps station downloads.

Importing anything from this package configures Django first, because everything here reaches
into `backyardchirps` and those modules read settings as they load.

The working directory is the part worth understanding. `backyardchirps` derives its `BASE_DIR`
from where its own settings module sits, so an installed copy resolves it inside `site-packages`.
Left alone, this tool would write its refreshed taxonomy and download the acoustic models in
there, and lose the lot on the next `uv sync`. Setting `BACKYARDCHIRPS_DATA_DIR` moves all of it
into `work/` beside this checkout instead: the models, the eBird rasters, and everything else a
station would keep in its own data directory. Point the variable somewhere else to share a
directory with a station checkout that has already downloaded the models.

There is no database in any of this. Nothing here reads or writes one, and `django.setup()` does
not open a connection.
"""

import json
import os
from pathlib import Path

import django
from backyardchirps.integrations.birdnet import download_taxonomy
from django.conf import settings

REPO_ROOT = Path(__file__).resolve().parent.parent

WORK_DIR = Path(os.environ.get("BACKYARDCHIRPS_DATA_DIR") or REPO_ROOT / "work")


def _ensure_taxonomy() -> None:
    """
    Download the BirdNET taxonomy into work/ when it is not there already.

    A station reads the taxonomy from its own package and a station checkout reads the
    committed seed, but this tool has neither: it installs `backyardchirps` as a wheel, and
    the wheel leaves the taxonomy out because a packaged station ships it as a separate
    package. Without one nothing here imports at all, since `Species` checks every name
    against the taxonomy as its module loads, which is why this runs on import rather than
    as a command somebody has to remember.

    `download_taxonomy` is what makes that possible: it imports nothing from the project, so
    it can run before `django.setup()`. `refresh_taxonomy`, which a station uses for the same
    job, reaches `Species` and would need the taxonomy that is missing.
    """
    taxonomy_file = Path(settings.SPECIES_TAXONOMY_RUNTIME_FILE)
    if taxonomy_file.exists():
        return

    taxa = download_taxonomy()
    taxonomy_file.parent.mkdir(parents=True, exist_ok=True)
    taxonomy_file.write_text(json.dumps(taxa, ensure_ascii=False, indent=2), encoding="utf-8")


WORK_DIR.mkdir(parents=True, exist_ok=True)

os.environ["BACKYARDCHIRPS_DATA_DIR"] = str(WORK_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backyardchirps.settings")
# The station refuses to start without one. Nothing here signs anything, so any value does.
os.environ.setdefault("SECRET_KEY", "not-used-by-this-tool")

_ensure_taxonomy()

django.setup()
