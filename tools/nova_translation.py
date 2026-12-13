"""Optional Arks-Layer translation for the packaged desktop installer."""
import argparse
from html.parser import HTMLParser
from http.client import HTTPException
import os
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
import zipfile

PAGE = 'https://arks-layer.com/nova.html'
PATCH = 'NOVA_FileList_Vita_patch.cpk'
MOVIE = 'NOVA_FileList_Vita_movie.cpk'
TITLE = 'PCSG00351'
LIMIT = 1024 ** 3


def official(url):
    url = urljoin(PAGE, url)
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.netloc != 'arks-layer.com':
        raise ValueError('Expected an HTTPS link on arks-layer.com')
    return url


class DirectLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}
        self.href = None

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.href = dict(attrs).get('href')
            self.label = ''

    def handle_data(self, data):
        if self.href:
            self.label += data

    def handle_endtag(self, tag):
        if tag == 'a' and self.href:
            name = {'patch zip (direct)': PATCH, 'cutscene cpk (direct)': MOVIE}.get(
                ' '.join(self.label.lower().split()))
            if name:
                self.links[name] = official(self.href)
            self.href = None


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, official(newurl))


def fetch(url, dest, limit=LIMIT):
    req = Request(official(url), headers={'User-Agent': 'Re-NOVA Setup/1.0'})
    with build_opener(Redirect).open(req, timeout=60) as response, dest.open('wb') as out:
        while chunk := response.read(1024 ** 2):
            if out.tell() + len(chunk) > limit:
                raise ValueError(f'{dest.name} exceeds the download size limit')
            out.write(chunk)
        length = response.headers.get('Content-Length')
        if length and out.tell() != int(length):
            raise ValueError(f'Incomplete download of {dest.name}')


def stage(source, movie, work):
    """Copy only the named archives into temporary storage, never extract arbitrary paths."""
    if source == 'download':
        page = work / 'nova.html'
        fetch(PAGE, page, 2 ** 20)
        parser = DirectLinks()
        parser.feed(page.read_text(encoding='utf-8'))
        if not {PATCH, MOVIE} <= parser.links.keys():
            raise ValueError('Direct links unavailable. Please select a local copy instead.')
        source = work / 'English.zip'
        movie = work / 'cutscenes.cpk'
        for name, dest in [(PATCH, source), (MOVIE, movie)]:
            print(f'Downloading {parser.links[name]}', flush=True)
            fetch(parser.links[name], dest)
    src = Path(source)
    if src.is_dir():
        folder = next((p for p in (src, src / TITLE, src / 'rePatch' / TITLE)
                       if (p / PATCH).is_file()), src)
        src = folder / PATCH
        if not movie and (folder / MOVIE).is_file():
            movie = folder / MOVIE
    if src.name.lower() == MOVIE.lower() or (movie and Path(movie).name.lower() == PATCH.lower()):
        raise ValueError('The patch and cutscene archives are swapped.')
    if src.suffix.lower() == '.zip':
        with zipfile.ZipFile(src) as z:
            for name in (PATCH, MOVIE):
                matches = [i for i in z.infolist() if Path(i.filename).name.lower() == name.lower()]
                if len(matches) > 1:
                    raise ValueError(f'Multiple copies of {name}. Select a single patch.')
                if matches and not (name == MOVIE and movie):
                    if matches[0].file_size > LIMIT:
                        raise ValueError(f'{name} is too large')
                    with z.open(matches[0]) as data, (work / name).open('wb') as output:
                        shutil.copyfileobj(data, output)
    else:
        shutil.copyfile(src, work / PATCH)
    if movie:
        shutil.copyfile(movie, work / MOVIE)
    if not (work / PATCH).is_file():
        raise ValueError(f'The ZIP does not contain {PATCH}')
    for name in (PATCH, MOVIE):
        if (work / name).exists():
            with (work / name).open('rb') as f:
                if f.read(4) != b'CPK ':
                    raise ValueError(f'Invalid CPK archive for {name}')


def repatch_setting(text, enabled):
    value = 'repatch = ' + ('true' if enabled else 'false')
    if re.search(r'(?im)^[ \t]*repatch[ \t]*=', text):
        return re.sub(r'(?im)^[ \t]*repatch[ \t]*=.*$', value, text)
    if re.search(r'(?im)^\[game\][ \t]*$', text):
        return re.sub(r'(?im)^\[game\][ \t]*$', '[game]\n' + value, text, count=1)
    return text + '\n[game]\n' + value + '\n'


def apply(out, work, english):
    folder = out / 'fs' / 'ux0' / 'rePatch' / TITLE
    ini = out / 're-nova.ini'
    original = ini.read_text(encoding='utf-8-sig') if ini.exists() else ''
    config = work / ini.name
    config.write_text(repatch_setting(original, english), encoding='utf-8')
    changes = []
    if english:
        folder.mkdir(parents=True, exist_ok=True)
        changes = [(work / n, folder / n) for n in (PATCH, MOVIE) if (work / n).exists()]
    changes.append((config, ini))
    # Keep the old files until every replacement succeeds.
    saved = []
    try:
        for new, target in changes:
            backup = work / (target.name + '.old') if target.exists() else None
            if backup:
                os.replace(target, backup)
            saved.append((target, backup))
            os.replace(new, target)
    except OSError:
        for target, backup in reversed(saved):
            if backup:
                os.replace(backup, target)
            else:
                target.unlink(missing_ok=True)
        raise


def run(argv, out, install):
    # With no explicit choice, preserve setup's handling of bundled mods and updates.
    if '--translation' not in argv and '--cutscenes' not in argv:
        return install(argv)
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument('--translation', required=True, metavar='download|japanese|PATH')
    parser.add_argument('--cutscenes', type=Path)
    args, rest = parser.parse_known_args(argv)
    out = Path(out)
    if args.cutscenes and args.translation in ('download', 'japanese'):
        parser.error('--cutscenes requires a local translation')
    if any(flag in rest for flag in ('--update', '--download-only', '--add-to-steam')):
        parser.error('Choose the translation separately from updating native code or downloading tools.')
    if '--install' not in rest and not (out / 're-nova' / 'build.json').is_file():
        parser.error('Install the game first or supply --install with the game dump.')
    english = args.translation != 'japanese'
    print(f'English translation by Arks-Layer ({PAGE})' if english else
          'Japanese: disabling all rePatch overrides without removing files.', flush=True)
    with tempfile.TemporaryDirectory(dir=out) as folder:
        work = Path(folder)
        if english:
            try:
                stage(args.translation, args.cutscenes, work)
            except (OSError, ValueError, zipfile.BadZipFile, RuntimeError, HTTPException) as exc:
                raise SystemExit(f'English patch unavailable: {exc}. Check your files or visit {PAGE}') from exc
        if '--install' in rest:
            result = install(rest)
            if result:
                return result
        try:
            apply(out, work, english)
        except OSError as exc:
            raise SystemExit(f'Could not apply the language selection. Close the game and retry: {exc}') from exc
    print('Translation settings saved.', flush=True)


def options(parent, out):
    """Desktop choices. File prompts are shown only for the local option."""
    import tkinter as tk
    from tkinter import filedialog, ttk
    import webbrowser

    box = ttk.LabelFrame(parent, text='English translation by Arks-Layer', padding=6)
    box.grid(sticky='ew', pady=(6, 0))
    link = ttk.Label(box, text=PAGE, cursor='hand2', foreground='#1963AE')
    link.grid(row=0, column=0, columnspan=4, sticky='w')
    link.bind('<Button-1>', lambda event: webbrowser.open(PAGE))
    built = (Path(out) / 're-nova' / 'build.json').is_file()
    choice = tk.StringVar(value='keep' if built else 'japanese')
    choices = [('download', 'Download patch + movies'), ('local', 'Local files'),
               ('japanese', 'Japanese (disable rePatch)')]
    if built:
        choices.insert(0, ('keep', 'Keep current'))
    for i, (value, label) in enumerate(choices):
        ttk.Radiobutton(box, text=label, variable=choice, value=value).grid(row=1, column=i, sticky='w', padx=4)

    def arguments():
        if choice.get() == 'keep':
            return []
        if choice.get() != 'local':
            return ['--translation', choice.get()]
        patch = filedialog.askopenfilename(parent=parent, title='Arks-Layer patch ZIP or patch CPK',
                                            filetypes=[('Patch', '*.zip *.cpk')])
        if not patch:
            raise ValueError('Select the English patch or choose another language option.')
        movie = filedialog.askopenfilename(parent=parent, title='Cutscene CPK (Cancel to skip)',
                                            filetypes=[('Movie', '*.cpk')])
        return ['--translation', patch] + (['--cutscenes', movie] if movie else [])

    return arguments
