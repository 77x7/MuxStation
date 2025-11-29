import os
import subprocess
import json
import shutil
import re  # Top-level import
import config
import utils

TEMP_FONT_DIR = "temp_opt_fonts"

# --- Font Helpers (Unchanged) ---
def get_smart_match(target_name, directory):
    if not os.path.exists(directory): return None
    files = [f for f in os.listdir(directory) if f.lower().endswith(('.ttf', '.otf', '.ttc'))]
    target_lower = target_name.lower()
    
    for f in files:
        if os.path.splitext(f)[0].lower() == target_lower: return os.path.join(directory, f)
    if target_lower in config.MANUAL_OVERRIDES:
        keyword = config.MANUAL_OVERRIDES[target_lower]
        matches = [f for f in files if keyword in f.lower()]
        if matches: return os.path.join(directory, min(matches, key=len))
    target_clean = re.sub(r'[^a-z0-9]', '', target_lower)
    for f in files:
        if re.sub(r'[^a-z0-9]', '', f.lower()) == target_clean: return os.path.join(directory, f)
    
    raw_words = re.split(r'[^a-zA-Z0-9]', target_name)
    keywords = [w.lower() for w in raw_words if len(w)>2 and w.lower() not in ['std','pro','otf','ttf','bold','regular']]
    cand = [f for f in files if all(k in f.lower() for k in keywords) and keywords]
    if cand: return os.path.join(directory, min(cand, key=len))
    return None

def find_font_globally(target_name, all_extracted_dirs, extra_dirs):
    for folder in extra_dirs:
        match = get_smart_match(target_name, folder)
        if match: return match
    for folder in all_extracted_dirs:
        match = get_smart_match(target_name, os.path.join(folder, "Fonts"))
        if match: return match
    return None

def subset_font(original, chars, temp_dir):
    if not os.path.exists(temp_dir): os.makedirs(temp_dir)
    fname = os.path.basename(original)
    out = os.path.join(temp_dir, fname)
    txt_path = os.path.join(temp_dir, "text_chars.txt")
    with open(txt_path, "w", encoding="utf-8") as f: f.write(chars)
    cmd = ["pyftsubset", original, f"--text-file={txt_path}", f"--output-file={out}", 
           "--layout-features=*", "--no-subset-tables+=FFTM", "--name-IDs=*"]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out if os.path.exists(out) else original
    except: return original

# --- Generators with Stop Logic ---

def process_extraction(conf, should_stop):
    if not conf['INPUT_DIR']: yield ("error", "Input dir not set"); return
    
    try:
        files = sorted([f for f in os.listdir(conf['INPUT_DIR']) if f.endswith(".mkv")])
    except FileNotFoundError:
        yield ("error", "Input directory does not exist"); return

    if not files: yield ("error", "No MKV files found"); return
    
    if not os.path.exists(conf['SUBS_DIR']): os.makedirs(conf['SUBS_DIR'])
    
    yield ("start", len(files))
    
    for i, f in enumerate(files):
        if should_stop():
            yield ("log", "[bold red]Process Stopped by User[/]")
            break

        yield ("progress", f"Extracting: {f}")
        mkv = os.path.join(conf['INPUT_DIR'], f)
        tf = os.path.join(conf['SUBS_DIR'], os.path.splitext(f)[0])
        ff = os.path.join(tf, "Fonts")
        os.makedirs(ff, exist_ok=True)

        try:
            res = subprocess.run([conf['MKVMERGE_EXE'], "-J", mkv], capture_output=True, text=True)
            data = json.loads(res.stdout)
            args = []
            for t in data.get("tracks", []):
                if t["type"] == "subtitles":
                    ext = ".ass" if "ASS" in t["properties"].get("codec_id", "") else ".srt"
                    args += ["tracks", f"{t['id']}:{os.path.join(tf, f'track_{t['id']}{ext}')}"]
            for a in data.get("attachments", []):
                is_font = "font" in a["content_type"] or a["file_name"].lower().endswith(("ttf", "otf"))
                args += ["attachments", f"{a['id']}:{os.path.join(ff if is_font else tf, a['file_name'])}"]
            
            if args: subprocess.run([conf['MKVEXTRACT_EXE'], mkv] + args, stdout=subprocess.DEVNULL)
            with open(os.path.join(tf, "chapters.xml"), "w") as cf:
                subprocess.run([conf['MKVEXTRACT_EXE'], mkv, "chapters"], stdout=cf, stderr=subprocess.DEVNULL)
            
            yield ("log", f"[green]Extracted:[/] {f}")
        except Exception as e:
            yield ("log", f"[red]Error:[/] {f} - {e}")
        
        yield ("step", 1)

def process_merge(conf, should_stop):
    if not conf['INPUT_DIR']: yield ("error", "Input not set"); return
    if os.path.exists(TEMP_FONT_DIR): shutil.rmtree(TEMP_FONT_DIR)
    if not os.path.exists(conf['OUTPUT_DIR']): os.makedirs(conf['OUTPUT_DIR'])

    try:
        vfiles = sorted([f for f in os.listdir(conf['INPUT_DIR']) if f.endswith(".mkv")])
        sdirs = [os.path.join(conf['SUBS_DIR'], d) for d in os.listdir(conf['SUBS_DIR']) if os.path.isdir(os.path.join(conf['SUBS_DIR'], d))]
    except FileNotFoundError:
        yield ("error", "Directory not found"); return
    
    yield ("start", len(vfiles))

    for vf in vfiles:
        if should_stop():
            yield ("log", "[bold red]Process Stopped by User[/]")
            break

        ep = utils.extract_episode_number(vf)
        if ep is None: yield ("step", 1); continue
        
        yield ("progress", f"Processing Ep {ep}...")
        
        # 1. Setup
        scheme = conf.get("NAMING_SCHEME", "{original}")
        out_name = scheme.replace("{ep}", f"{ep:02d}").replace("{original}", vf)
        if not out_name.endswith(".mkv"): out_name += ".mkv"

        cdir = next((d for d in sdirs if utils.extract_episode_number(os.path.basename(d)) == ep), None)
        if not cdir: yield ("log", f"[yellow]Ep {ep}:[/] No assets found"); yield ("step", 1); continue
            
        ass = next((os.path.join(cdir, f) for f in os.listdir(cdir) if f.lower().endswith('.ass')), None)
        if not ass: yield ("step", 1); continue

        # 2. Optimization
        chars_str = utils.extract_all_text_from_ass(ass)
        reqs = utils.parse_ass_fonts(ass)

        atts = []
        for fn in reqs:
            if should_stop(): break # Check mid-loop for faster stopping

            if fn.lower() == 'default': continue
            src = get_smart_match(fn, os.path.join(cdir, "Fonts")) or find_font_globally(fn, sdirs, conf['EXTRA_FONT_DIRS'])
            
            if src:
                yield ("log", f"  Opt: [cyan]{fn}[/]")
                atts.append(subset_font(src, chars_str, TEMP_FONT_DIR))
            else:
                yield ("log", f"  [bold red]Missing:[/] {fn}")

        if should_stop(): 
            yield ("log", "[bold red]Stopping before mux...[/]")
            break

        # 3. Muxing
        yield ("progress", f"Muxing Ep {ep}...")
        cmd = [conf['MKVMERGE_EXE'], "-o", os.path.join(conf['OUTPUT_DIR'], out_name),
               "--no-subtitles", "--no-attachments", "--no-chapters", "--no-global-tags",
               os.path.join(conf['INPUT_DIR'], vf)]
        cmd += ["--language", "0:eng", "--track-name", "0:English", "--default-track", "0:yes", ass]
        if os.path.exists(os.path.join(cdir, "chapters.xml")): cmd += ["--chapters", os.path.join(cdir, "chapters.xml")]

        for f in set(atts):
            mime = "application/vnd.ms-opentype" if f.lower().endswith("otf") else "application/x-truetype-font"
            cmd += ["--attachment-mime-type", mime, "--attach-file", f]
        
        for img in ["cover.jpg", "cover.png"]:
            if os.path.exists(os.path.join(cdir, img)):
                cmd += ["--attachment-mime-type", "image/jpeg", "--attach-file", os.path.join(cdir, img)]; break

        try: subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
        except: yield ("log", f"[red]Mux Failed Ep {ep}[/]")
        
        yield ("step", 1)

    if os.path.exists(TEMP_FONT_DIR): shutil.rmtree(TEMP_FONT_DIR)