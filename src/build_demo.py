from ctypes import *
import wave
import espeakng_loader as es

lib = CDLL(es.get_library_path())
freq = lib.espeak_Initialize(2, 0, str(es.get_data_path()).encode(), 0)
print(freq)
buf = []


@CFUNCTYPE(c_int, POINTER(c_short), c_int, c_void_p)
def cb(ptr, n, ev):
    if ptr and n:
        buf.append(string_at(ptr, 2 * n))
    return 0


lib.espeak_SetSynthCallback(cb)
lib.espeak_SetVoiceByName(b"en-us")
lib.espeak_SetParameter(1, 152, 0)


def speak(s, path):
    buf.clear()
    txt = s.encode()
    lib.espeak_Synth(c_char_p(txt), len(txt) + 1, 0, 1, 0, 1, None, None)
    lib.espeak_Synchronize()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(freq)
        w.writeframes(b"".join(buf))
    return sum(map(len, buf)) / 2 / freq


from pathlib import Path
import os, subprocess, tempfile
from playwright.sync_api import sync_playwright
from prepare import ROOT

D = ROOT / "demo"
scenes = [
    x.split("|") for x in (D / "scenes.txt").read_text(encoding="utf-8").splitlines()
]


def run(*cmd):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *map(str, cmd)], check=True)


def capture(pg, i, file):
    # Each scene uses a real dashboard state. Anchors keep the evidence in view above the caption.
    if i == 4:
        pg.check("#coverage")
    if i == 5:
        pg.locator("#rank button").first.click()
    if i == 6:
        pg.locator("#seasonchart button").first.click()
    if i in [7, 12]:
        pg.click("#reset")
    if i == 8:
        pg.click("#tab1")
    if i == 9:
        el = pg.locator("#breach .barlayer path").nth(1)
        el.scroll_into_view_if_needed()
        box = el.bounding_box()
        pg.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        assert pg.input_value("#poll") == "PM10"
    if i == 11:
        pg.locator('#heat button[aria-label^="Delhi · Winter"]').click()
    if i == 13:
        pg.select_option("#flagdate", "2018-02-19")
    if i == 14:
        pg.click("#tab2")
    if i == 15:
        pg.select_option("#city", "Delhi")
    if i == 16:
        pg.locator("#stationtable button").first.click()
    if i == 17:
        pg.click("#tab3")
    if i == 18:
        pg.select_option("#scenario", index=3)
    if i == 20:
        pg.select_option("#cutoff", "20")
    anchor, focus = [
        ("header", "h1"),
        ("#scope", "#cards"),
        ("#cards", "#rank button"),
        ("#cards", ".inline"),
        ("#seasonchart", "#seasonchart"),
        (".tabs", "#cards"),
        ("#seasonchart", "#bands"),
        ("#cards", "#breach"),
        ("#scope", "#poll"),
        ("#pairs", "#pairs"),
        (".tabs", "#cards"),
        ("#anomaly", "#anomaly"),
        ("#flagdate", "#review"),
        ("#map", "#map"),
        ("#station", "#stationtable button"),
        ("#localtitle", "#local"),
        ("#v3", "#audit"),
        ("#v3", "#compare"),
        ("#cutoff", "#importance"),
        ("#cutoff", "#modelmatrix"),
    ][i - 1]
    pg.mouse.move(3, 3)
    pg.wait_for_timeout(180)
    pg.evaluate(
        """([a,f,i,title,text])=>{
 document.querySelectorAll('[data-hl]').forEach(e=>{e.style.outline='';e.removeAttribute('data-hl')});
 document.getElementById('subtitle')?.remove();
 let el=document.querySelector(f);
 el.dataset.hl='true';el.style.outline='3px solid #d48728';el.style.outlineOffset='3px';
 document.body.style.paddingBottom='440px';
 let offset=['#seasonchart','#pairs','#map','#station','#anomaly','#localtitle','#cutoff'].includes(a)?85:14;
 window.scrollBy(0,document.querySelector(a).getBoundingClientRect().top-offset);
 let box=document.createElement('div');box.id='subtitle';box.style.cssText='position:fixed;z-index:20000;background:#102d3b;color:white;bottom:0;left:0;right:0;height:131px;padding:14px 34px;font:20px/1.36 Arial,sans-serif;border-top:4px solid #65d1c0';
 box.innerHTML='<b style="font-size:22px;color:#a0e8d8"></b><span style="font-size:15px;float:right;letter-spacing:1px">DSC327 &nbsp; / &nbsp; GROUP 02 &nbsp; · &nbsp; '+String(i).padStart(2,'0')+' / 20</span><div style="margin-top:5px"></div>';
 box.firstChild.textContent=title;box.lastChild.textContent=text;document.body.appendChild(box);
 if(box.scrollHeight>box.clientHeight)box.style.fontSize='18px';
 if(box.scrollHeight>box.clientHeight)throw Error('Caption overflow '+i);
 }""",
        [anchor, focus, i, *scenes[i - 1]],
    )
    pg.screenshot(path=str(file))


def clock(t, sep=","):
    return f"00:{t//60:02d}:{t%60:02d}{sep}000"


with tempfile.TemporaryDirectory() as td, sync_playwright() as p:
    t = Path(td)
    b = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.goto((ROOT / "dashboard/Air_Quality_Atlas.html").as_uri())
    clips = []
    subtitles = []
    script = [
        "# Five-minute demonstration",
        "The video uses synthetic narration over actual dashboard states. Each chapter lasts 15 seconds.",
        "",
    ]
    for i, (title, words) in enumerate(scenes, 1):
        capture(pg, i, t / f"{i}.png")
        subtitles.append(f"{i}\n{clock((i-1)*15)} --> {clock(i*15)}\n{words}\n")
        script.extend([f"## {clock((i-1)*15)[:8]} · {title}", words, ""])
        duration = speak(words, t / f"{i}.wav")
        print(i, round(duration, 1), flush=True)
    b.close()
    (D / "Air_Quality_Atlas_5min_Demo.srt").write_text(
        "\n".join(subtitles), encoding="utf-8"
    )
    (D / "Presentation_Script.md").write_text("\n".join(script), encoding="utf-8")
    for i in range(1, len(scenes) + 1):
        with wave.open(str(t / f"{i}.wav")) as w:
            duration = w.getnframes() / w.getframerate()
        clip = t / f"{i}.mp4"
        run(
            "-loop",
            1,
            "-framerate",
            6,
            "-i",
            t / f"{i}.png",
            "-i",
            t / f"{i}.wav",
            "-af",
            f"atempo={max(.92,duration/14.3):.5f},adelay=260,apad",
            "-t",
            15,
            "-c:v",
            "libx264",
            "-threads",
            3,
            "-crf",
            17,
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "80k",
            "-ar",
            48000,
            clip,
        )
        clips.append(clip)
    manifest = t / "list.txt"
    manifest.write_text(
        "".join("file '" + c.as_posix() + "'\nduration 15\n" for c in clips)
    )
    run(
        "-f",
        "concat",
        "-safe",
        0,
        "-i",
        manifest,
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "80k",
        "-t",
        300,
        "-movflags",
        "+faststart",
        D / "Air_Quality_Atlas_5min_Demo.mp4",
    )
