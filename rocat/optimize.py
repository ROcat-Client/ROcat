"""Optimization profiles -> fast flags + process settings.

Roblox only honours fast flags on its allowlist (since Sept 2025). The graphics
controls below map to allowlisted flags; anything else can be added as a custom
flag and Roblox will simply ignore it if it isn't allowed. CPU limit, priority,
core count, memory trimming, window size and mute are applied by ROcat to
the process itself, so they always work.
"""
import copy
import json
from pathlib import Path

LOD = {
    "auto": None,
    "low": (100, 150, 200, 250),
    "lowest": (0, 0, 0, 0),
}
LOD_KEYS = ("DFIntCSGLevelOfDetailSwitchingDistance", "DFIntCSGLevelOfDetailSwitchingDistanceL12",
            "DFIntCSGLevelOfDetailSwitchingDistanceL23", "DFIntCSGLevelOfDetailSwitchingDistanceL34")
API = {"d3d11": "FFlagDebugGraphicsPreferD3D11", "vulkan": "FFlagDebugGraphicsPreferVulkan",
       "opengl": "FFlagDebugGraphicsPreferOpenGL"}

BASE = {
    "graphics": {"quality": 0, "texture": -1, "msaa": -1, "skyGray": False, "pauseVoxelizer": False,
                 "grass": -1, "lod": "auto", "noDpiScale": False, "api": "auto", "fpsTarget": 0},
    "process": {"priority": "normal", "cores": 0, "cpuLimit": 0, "trimSec": 0},
    "window": {"size": "keep", "mute": False},
    "custom": {},
}


def _p(pid, name, desc, level, g=None, pr=None, w=None):
    p = copy.deepcopy(BASE)
    p.update(id=pid, name=name, desc=desc, level=level, builtin=True)
    p["graphics"].update(g or {})
    p["process"].update(pr or {})
    p["window"].update(w or {})
    return p


BUILTIN = [
    _p("slight", "Slightly optimized", "Lighter visuals, full speed", 1,
       g={"quality": 12, "msaa": 0, "grass": 40}),
    _p("medium", "Medium optimized", "Low graphics, lower priority", 2,
       g={"quality": 6, "texture": 1, "msaa": 0, "grass": 0, "lod": "low", "noDpiScale": True},
       pr={"priority": "below", "trimSec": 120}),
    _p("hard", "Hard optimized", "Minimal graphics, 30 FPS, small window", 3,
       g={"quality": 1, "texture": 0, "msaa": 0, "skyGray": True, "pauseVoxelizer": True,
          "grass": 0, "lod": "lowest", "noDpiScale": True, "fpsTarget": 30},
       pr={"priority": "below", "cores": 2, "cpuLimit": 25, "trimSec": 60},
       w={"size": "800x600", "mute": True}),
    _p("max", "Max optimized", "Bare minimum to stay in game", 4,
       g={"quality": 1, "texture": 0, "msaa": 0, "skyGray": True, "pauseVoxelizer": True,
          "grass": 0, "lod": "lowest", "noDpiScale": True, "fpsTarget": 5},
       pr={"priority": "idle", "cores": 1, "cpuLimit": 4, "trimSec": 20},
       w={"size": "320x240", "mute": True}),
]
BUILTIN_IDS = {p["id"] for p in BUILTIN}


def builtin(pid):
    return copy.deepcopy(next(p for p in BUILTIN if p["id"] == pid))


def normalize(p):
    """Fill missing keys so older/edited profiles always have the full shape."""
    out = copy.deepcopy(BASE)
    for k in ("graphics", "process", "window"):
        out[k].update((p or {}).get(k) or {})
    out["custom"] = dict((p or {}).get("custom") or {})
    for k in ("id", "name", "desc", "level", "builtin"):
        if k in (p or {}):
            out[k] = p[k]
    return out


def _fmt(v):
    if isinstance(v, bool):
        return "True" if v else "False"
    return str(v)


def build_flags(profile):
    if not profile:
        return {}
    p = normalize(profile)
    g = p["graphics"]
    f = {}
    if g["quality"] and int(g["quality"]) > 0:
        f["DFIntDebugFRMQualityLevelOverride"] = int(g["quality"])
    if int(g["texture"]) >= 0:
        f["DFFlagTextureQualityOverrideEnabled"] = True
        f["DFIntTextureQualityOverride"] = int(g["texture"])
    if int(g["msaa"]) >= 0:
        f["FIntDebugForceMSAASamples"] = int(g["msaa"])
    if g["skyGray"]:
        f["FFlagDebugSkyGray"] = True
    if g["pauseVoxelizer"]:
        f["DFFlagDebugPauseVoxelizer"] = True
    if int(g["grass"]) >= 0:
        f["FIntFRMMinGrassDistance"] = 0
        f["FIntFRMMaxGrassDistance"] = int(g["grass"])
        if int(g["grass"]) == 0:
            f["FIntGrassMovementReducedMotionFactor"] = 0
    if LOD.get(g["lod"]):
        f.update(zip(LOD_KEYS, LOD[g["lod"]]))
    if g["noDpiScale"]:
        f["DFFlagDisableDPIScale"] = True
    if g["api"] in API:
        f[API[g["api"]]] = True
    if g["fpsTarget"] and int(g["fpsTarget"]) > 0:
        f["DFIntTaskSchedulerTargetFps"] = int(g["fpsTarget"])
    f.update(p["custom"])
    return {k: _fmt(v) if not isinstance(v, str) else v for k, v in f.items()}


def write_flags(version_dir, flags):
    d = Path(version_dir) / "ClientSettings"
    d.mkdir(parents=True, exist_ok=True)
    (d / "ClientAppSettings.json").write_text(json.dumps(flags, indent=2), encoding="utf-8")


def window_size(profile):
    s = normalize(profile)["window"]["size"] if profile else "keep"
    if s and s != "keep" and "x" in s:
        w, h = s.lower().split("x", 1)
        return int(w), int(h)
    return None
