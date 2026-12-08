"""Load the shared 2D tip-reel engine (tipreel/render.py) for the 3D retaining-wall reel WITHOUT editing shared files.
The script lines (display text with digits) are injected into script_display.json at load time; the reel is registered
in scenes.VIDEOS as 'W3'. Import this module, then use `R` (the loaded render module): R.BEATS, R.CHK, R.cap_layer,
R.WORDS, R.END, R.TC0, R.CUT, R.CLEAN, R.meta(), R.BG, R.HDR, R.DOTS, R.scene_img ..."""
import json, os, sys, importlib, re
HERE = os.path.dirname(os.path.abspath(__file__))
TIP = os.path.join(os.path.dirname(HERE), "tipreel")
REEL = os.environ.get("TIP3D_REEL", "tamfal")   # tamfal (posted, keep reproducible) | terko
if REEL == "tamfal":
    V = "W3"; KEYS = [f"w{i}" for i in range(1, 10)]
    CFG = json.load(open(os.path.join(HERE, "tamfal.json")))
    EXTRA = dict(topic="Kerti támfal", trade="kertépítő", icon="wall", take="T3b_har.mp3")
elif REEL == "tcsv":       # CLIENT video (UgyfelB), lives in projects/ugyfelb-video; not a SajatBrand reel
    PROJ = os.path.join(os.path.dirname(os.path.dirname(HERE)), "ugyfelb-video")
    V = "CSV1"; CFG = json.load(open(os.path.join(PROJ, "ugyfelb.json"))); KEYS = [f"c{i}" for i in range(1, len(CFG["display"]) + 1)]
    # take path relative to tipreel/el (render.py opens el/<take>); its Whisper words come from the project (injected below)
    EXTRA = dict(topic="", trade="", icon="wall", take="../../../ugyfelb-video/audio/" + os.environ.get("TIP3D_TAKE", "TCSV_har_p.wav"),
                 capstyle="box", continuous=True, scene=lambda cv, T, W: None)
    _A = json.load(open(os.path.join(PROJ, "tmp", "asr_tcsv.json")))
    ASR_INJECT = {"asr.json": _A["large"], "asr_medium.json": _A["medium"]}
elif REEL == "hcel":      # hungarocell 3D reel (HC2 take, 1:1 referencia-csatorna)
    V = "W5"; CFG = json.load(open(os.path.join(TIP, "topics", "hungarocell2.json"))); KEYS = [f"h{i}" for i in range(1, len(CFG["display"]) + 1)]
    EXTRA = dict(topic="Hungarocell szigetelés", trade="homlokzatszigetelő", icon="wall", take=os.environ.get("TIP3D_TAKE", "HC2_har.mp3"),
                 capstyle="box", continuous=True, scene=lambda cv, T, W: None)
elif REEL == "abl":       # huzatos ablak 3D remake (existing approved A take, 0 credits)
    V = "W6"; CFG = json.load(open(os.path.join(TIP, "topics", "ablak3d.json"))); KEYS = [f"a{i}" for i in range(1, len(CFG["display"]) + 1)]
    EXTRA = dict(topic="Huzatos ablak", trade="ablakos", icon="window", take=os.environ.get("TIP3D_TAKE", "A_har.mp3"),
                 capstyle="box", continuous=True, scene=lambda cv, T, W: None)
elif REEL == "etb":       # kerti cső mint légkondi 3D (ET take, 1:1 referencia-csatorna)
    V = "W7"; CFG = json.load(open(os.path.join(TIP, "topics", "earthtube3d.json"))); KEYS = [f"e{i}" for i in range(1, len(CFG["display"]) + 1)]
    EXTRA = dict(topic="Talaj-levegő hőcserélő", trade="épületgépész", icon="wall", take=os.environ.get("TIP3D_TAKE", "ET_har.mp3"),
                 capstyle="box", continuous=True, scene=lambda cv, T, W: None)
elif REEL in ("kav", "tfl", "kos"):   # fork B 12-06: penészes káva / tetőfólia+ellenléc / kerítésoszlop 3D (1:1 referencia-csatorna)
    _FB = dict(kav=("W8", "kava3d", "kv", "Penészes káva", "ablakbeépítő", "window", "KAV_har.mp3"),
               tfl=("W9", "tetofolia3d", "tf", "Tetőfólia és ellenléc", "tetőfedő", "wall", "TFL_har.mp3"),
               kos=("W10", "keritesoszlop3d", "ko", "Kerítésoszlop", "kerítésépítő", "wall", "KOS_har.mp3"))[REEL]
    V = _FB[0]; CFG = json.load(open(os.path.join(TIP, "topics", _FB[1] + ".json"))); KEYS = [f"{_FB[2]}{i}" for i in range(1, len(CFG["display"]) + 1)]
    EXTRA = dict(topic=_FB[3], trade=_FB[4], icon=_FB[5], take=os.environ.get("TIP3D_TAKE", _FB[6]),
                 capstyle="box", continuous=True, scene=lambda cv, T, W: None)
elif re.fullmatch(r"h\d\d", REEL):   # fork C 12-06: referencia-csatorna batch (1:1 chain), topics/<reel>3d.json, take el/HHnn_har.mp3, group W(10+n)
    _HHV = dict(h01="W11", h10="W12", h03="W13", h07="W14", h04="W15", h12="W16", h11="W17", h13="W18", h15="W19", h06="W20")
    V = _HHV.get(REEL, "W" + str(20 + int(REEL[1:]))); CFG = json.load(open(os.path.join(TIP, "topics", REEL + "3d.json")))
    KEYS = [f"{CFG['prefix']}{i}" for i in range(1, len(CFG["display"]) + 1)]
    EXTRA = dict(topic=CFG["topic"], trade=CFG.get("trade", "kertépítő"), icon="wall", take=os.environ.get("TIP3D_TAKE", f"HH{REEL[1:]}_har.mp3"),
                 capstyle="box", continuous=True, scene=lambda cv, T, W: None)
elif re.fullmatch(r"p\d\d", REEL):   # 12-07 Gazda msg 241: 8 referencia-csatorna trade topics p01..p08 (1:1 chain), topics/<reel>3d.json, take el/HPnn_har.mp3, group W(40+n)
    V = "W" + str(40 + int(REEL[1:])); CFG = json.load(open(os.path.join(TIP, "topics", REEL + "3d.json")))
    KEYS = [f"{CFG['prefix']}{i}" for i in range(1, len(CFG["display"]) + 1)]
    EXTRA = dict(topic=CFG["topic"], trade=CFG.get("trade", "szakember"), icon="wall", take=os.environ.get("TIP3D_TAKE", f"HP{REEL[1:]}_har.mp3"),
                 capstyle="box", continuous=True, scene=lambda cv, T, W: None)
else:
    V = "W4"; CFG = json.load(open(os.path.join(TIP, "topics", "terko.json"))); KEYS = [f"k{i}" for i in range(1, len(CFG["display"]) + 1)]
    # the voice path is configurable so a spliced retake can be dropped in (needs its own key in compose/asr.json)
    EXTRA = dict(topic="Térkő kocsibeálló", trade="térkövező", icon="wall", take=os.environ.get("TIP3D_TAKE", "TK_har_v3.mp3"),
                 capstyle="box", continuous=True, scene=lambda cv, T, W: None)
MY = dict(zip(KEYS, CFG["display"]))
ASR_INJECT = globals().get("ASR_INJECT", {})
sys.path.insert(0, TIP)
_cwd = os.getcwd()
os.chdir(TIP)
import scenes  # noqa: E402


def _none(cv, t, d, w): pass


scenes.VIDEOS[V] = dict(biz=CFG.get("biz", CFG.get("client", "")), keys=KEYS, beats={k: _none for k in KEYS}, pops={k: [] for k in KEYS}, sfx={k: [] for k in KEYS}, **EXTRA)
_orig = json.load


def _load(f, *a, **k):
    d = _orig(f, *a, **k)
    nm = str(getattr(f, "name", ""))
    if nm.endswith("script_display.json"): d.update(MY)
    for k_, v_ in ASR_INJECT.items():
        if nm.endswith("compose/" + k_): d[EXTRA["take"]] = v_
    return d


json.load = _load
_argv = sys.argv
sys.argv = ["render.py", V]
try:
    R = importlib.import_module("render")
finally:
    json.load = _orig; sys.argv = _argv; os.chdir(_cwd)
