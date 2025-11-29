import re

def extract_episode_number(filename):
    """Finds episode number in filename (e.g. S01E01 -> 1)."""
    match = re.search(r'(?:E| - | )(\d{1,2})(?:v\d| |\.|$)', filename, re.IGNORECASE)
    if match: return int(match.group(1))
    return None

def extract_all_text_from_ass(ass_path):
    """Scans subtitle file for every unique character used."""
    # Basic safety set (Numbers, punctuation, English chars)
    all_text = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,!?()[]{}:;-+=\"'/%$#@&_`^|~\\")
    try:
        with open(ass_path, 'r', encoding='utf-8-sig', errors='ignore') as f:
            lines = f.readlines()
        events = False
        idx = 9 # Default Text index
        for line in lines:
            line = line.strip()
            if line == '[Events]': events = True; continue
            
            # Dynamic column finding
            if events and line.startswith('Format:'):
                parts = [p.strip().lower() for p in line[7:].split(',')]
                if 'text' in parts: idx = parts.index('text')
            
            if events and line.startswith('Dialogue:'):
                parts = line.split(',', idx)
                if len(parts) > idx:
                    raw = parts[idx]
                    # Strip tags and special commands
                    clean = re.sub(r'{[^}]+}', '', raw).replace(r'\N', ' ').replace(r'\n', ' ').replace(r'\h', ' ')
                    for c in clean: all_text.add(c)
    except: pass
    return "".join(sorted(all_text))

def parse_ass_fonts(ass_path):
    """Finds all font names requested by the subtitle file."""
    fonts = set()
    try:
        with open(ass_path, 'r', encoding='utf-8-sig', errors='ignore') as f:
            for line in f:
                if 'Dialogue:' in line:
                    for m in re.findall(r'\\fn([^\\}]+)', line): fonts.add(m.strip())
                if line.startswith('Style:'):
                    parts = line.split(',')
                    if len(parts) > 1: fonts.add(parts[1].strip())
    except: pass
    return fonts