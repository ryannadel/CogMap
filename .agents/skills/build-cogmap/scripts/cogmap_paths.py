"""Central path resolver for the self-contained CogMap skill.

The *engine* (these scripts) lives in the skill's `scripts/` folder. Runtime data
lives in a *workspace* the user controls, so an installed skill never writes the
user's notes or generated output into a shared/global skill directory.

Workspace root (APP) resolution order:
  1. In demo mode, `COGMAP_DEMO_APP` or a dedicated `./cogmap-demo`.
  2. `COGMAP_APP` env var, if set (advanced / explicit relocation).
  3. Legacy repo layout: if these scripts sit in a folder literally named
     `pipeline`, the app is its parent (backward compatible with the original
     `cogmap-app/` checkout that kept sources/work/output beside `pipeline/`).
  4. Otherwise a project-local `./cogmap` folder under the current working dir.

Individual folders can still be overridden with `COGMAP_SOURCES`, `COGMAP_WORK`,
`COGMAP_OUTPUT` (legacy `OSLER_*` names are accepted as fallbacks).

Real workspaces are always created empty. The bundled synthetic corpus is copied
only when `COGMAP_DEMO=1` (normally set by `refresh.py --demo`), and the CLI puts
that explicit demo in a separate `./cogmap-demo` workspace by default.
"""
import os
import pathlib
import shutil


def _env(*names):
    for n in names:
        v = os.environ.get(n)
        if v:
            return pathlib.Path(v)
    return None


def _env_enabled(*names):
    for n in names:
        value = os.environ.get(n, "").strip().lower()
        if value in {"1", "true", "yes", "on"}:
            return True
    return False


# Where these scripts live (the skill's scripts/ dir). refresh.py runs its
# sibling stage scripts from here; PIPELINE is kept as a backward-compatible alias.
SCRIPTS = pathlib.Path(__file__).resolve().parent
PIPELINE = SCRIPTS

# Bundled demo corpus + prebuilt artifacts (present only in the packaged skill).
_DEMO = SCRIPTS.parent / "assets" / "demo"
DEMO_MODE = _env_enabled("COGMAP_DEMO")


def _resolve_app():
    if DEMO_MODE:
        return _env("COGMAP_DEMO_APP") or pathlib.Path.cwd() / "cogmap-demo", True
    env = _env("COGMAP_APP", "OSLER_APP")
    if env:
        return env, False
    if SCRIPTS.name == "pipeline":
        # Legacy cogmap-app/ checkout: data lives beside pipeline/.
        return SCRIPTS.parent, False
    # Installed self-contained skill: keep the workspace out of the skill dir.
    return pathlib.Path.cwd() / "cogmap", True


APP, _project_local = _resolve_app()
APP = APP.expanduser().resolve()

# Pin the resolved app into the environment so child processes (refresh.py spawns
# the stage scripts with a different cwd) resolve to the SAME workspace instead of
# re-deriving a project-local path from their own cwd.
os.environ["COGMAP_APP"] = str(APP)
if DEMO_MODE:
    os.environ["COGMAP_DEMO_APP"] = str(APP)

if DEMO_MODE:
    # Demo mode must never inherit path overrides that point at a real corpus.
    SOURCES, WORK, OUTPUT = APP / "sources", APP / "work", APP / "output"
else:
    SOURCES = _env("COGMAP_SOURCES", "OSLER_SOURCES") or APP / "sources"
    WORK = _env("COGMAP_WORK", "OSLER_WORK") or APP / "work"
    OUTPUT = _env("COGMAP_OUTPUT", "OSLER_OUTPUT") or APP / "output"


def _seed_from_demo():
    """Copy the bundled demo into an explicitly selected demo workspace once."""
    marker = APP / ".cogmap_initialized"
    if marker.exists() or not _DEMO.exists():
        return
    APP.mkdir(parents=True, exist_ok=True)
    for sub, dest in (("sources", SOURCES), ("work", WORK), ("output", OUTPUT)):
        src = _DEMO / sub
        if src.exists():
            shutil.copytree(src, dest, dirs_exist_ok=True)
    marker.write_text("seeded from bundled demo\n", encoding="utf-8")


if DEMO_MODE:
    _seed_from_demo()

for _d in (SOURCES, WORK, OUTPUT):
    _d.mkdir(parents=True, exist_ok=True)


def contains_bundled_sample():
    """Return whether the real source folder contains the exact synthetic corpus."""
    bundled = _DEMO / "sources" / "sample-notes.txt"
    candidate = SOURCES / "sample-notes.txt"
    if not bundled.is_file() or not candidate.is_file():
        return False
    return bundled.read_bytes() == candidate.read_bytes()


def load_resolved(path):
    """Load v3_resolved.json tolerantly and return {'concepts': [...]}.

    The resolve agent writes this file, sometimes as a bare JSON array of concept
    records instead of the expected object with a 'concepts' key (especially on a
    fresh corpus where the foreign-corpus reset deleted the demo file, leaving no
    template to copy the wrapper from). Normalize both shapes so the pipeline never
    breaks on that variation.
    """
    import json
    p = pathlib.Path(path)
    if not p.exists():
        return {"concepts": []}
    data = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {"concepts": data}
    if isinstance(data, dict):
        if isinstance(data.get("concepts"), list):
            return data
        # Some agents nest it under another key or write a mapping of
        # canonical -> record; recover a concepts list where possible.
        for v in data.values():
            if isinstance(v, list):
                return {"concepts": v}
        return {"concepts": []}
    return {"concepts": []}
