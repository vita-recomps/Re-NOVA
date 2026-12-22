"""Optional Arks-Layer translation for the packaged desktop installer."""
import argparse
from functools import lru_cache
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

# Kept in this extension so the shared installer can package it as one module.
@lru_cache(maxsize=1)
def catalog():
    import json
    return json.loads(_STRINGS)


@lru_cache(maxsize=1)
def default_language():
    selected = os.environ.get('VITA_RECOMP_SETUP_LANGUAGE')
    if selected in catalog():
        return selected
    try:
        from setup_i18n import match_language, system_languages
        return next((lang for tag in system_languages() if (lang := match_language(tag))), 'en')
    except ImportError:
        return 'en'


def tr(key, language=None, **fields):
    strings = catalog().get(language or default_language(), catalog()['en'])
    return strings.get(key, catalog()['en'][key]).format(**fields)


def official(url):
    url = urljoin(PAGE, url)
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.netloc != 'arks-layer.com':
        raise ValueError(tr('official'))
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
                raise ValueError(tr('size_limit', name=dest.name))
            out.write(chunk)
        length = response.headers.get('Content-Length')
        if length and out.tell() != int(length):
            raise ValueError(tr('incomplete', name=dest.name))


def stage(source, movie, work):
    """Copy only the named archives into temporary storage, never extract arbitrary paths."""
    if source == 'download':
        page = work / 'nova.html'
        fetch(PAGE, page, 2 ** 20)
        parser = DirectLinks()
        parser.feed(page.read_text(encoding='utf-8'))
        if not {PATCH, MOVIE} <= parser.links.keys():
            raise ValueError(tr('direct_unavailable'))
        source = work / 'English.zip'
        movie = work / 'cutscenes.cpk'
        for name, dest in [(PATCH, source), (MOVIE, movie)]:
            print(tr('downloading', url=parser.links[name]), flush=True)
            fetch(parser.links[name], dest)
    src = Path(source)
    if src.is_dir():
        folder = next((p for p in (src, src / TITLE, src / 'rePatch' / TITLE)
                       if (p / PATCH).is_file()), src)
        src = folder / PATCH
        if not movie and (folder / MOVIE).is_file():
            movie = folder / MOVIE
    if src.name.lower() == MOVIE.lower() or (movie and Path(movie).name.lower() == PATCH.lower()):
        raise ValueError(tr('swapped'))
    if src.suffix.lower() == '.zip':
        with zipfile.ZipFile(src) as z:
            for name in (PATCH, MOVIE):
                matches = [i for i in z.infolist() if Path(i.filename).name.lower() == name.lower()]
                if len(matches) > 1:
                    raise ValueError(tr('multiple', name=name))
                if matches and not (name == MOVIE and movie):
                    if matches[0].file_size > LIMIT:
                        raise ValueError(tr('size_limit', name=name))
                    with z.open(matches[0]) as data, (work / name).open('wb') as output:
                        shutil.copyfileobj(data, output)
    else:
        shutil.copyfile(src, work / PATCH)
    if movie:
        shutil.copyfile(movie, work / MOVIE)
    if not (work / PATCH).is_file():
        raise ValueError(tr('missing', name=PATCH))
    for name in (PATCH, MOVIE):
        if (work / name).exists():
            with (work / name).open('rb') as f:
                if f.read(4) != b'CPK ':
                    raise ValueError(tr('invalid_cpk', name=name))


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
    # RecompLauncher passes optional files through prepare.env. Only consume
    # them during a dump import, and let explicit installer options win.
    if '--install' in argv and '--translation' not in argv and '--cutscenes' not in argv:
        patch = os.environ.get('RENOVA_PATCH_ZIP', '')
        movie = os.environ.get('RENOVA_MOVIE_CPK', '')
        if patch == '{input:english}':
            patch = ''
        if movie == '{input:movies}':
            movie = ''
        if movie and not patch:
            raise SystemExit(tr('local_required'))
        if patch:
            argv = [*argv, '--translation', patch]
            if movie:
                argv.extend(['--cutscenes', movie])
    # With no explicit choice, preserve setup's handling of bundled mods and updates.
    if '--translation' not in argv and '--cutscenes' not in argv:
        return install(argv)
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument('--translation', required=True, metavar='download|japanese|PATH')
    parser.add_argument('--cutscenes', type=Path)
    args, rest = parser.parse_known_args(argv)
    out = Path(out)
    if args.cutscenes and args.translation in ('download', 'japanese'):
        parser.error(tr('local_required'))
    if any(flag in rest for flag in ('--update', '--download-only', '--add-to-steam')):
        parser.error(tr('separate'))
    if '--install' not in rest and not (out / 're-nova' / 'build.json').is_file():
        parser.error(tr('install_first'))
    english = args.translation != 'japanese'
    print(tr('english_status', url=PAGE) if english else tr('japanese_status'), flush=True)
    with tempfile.TemporaryDirectory(dir=out) as folder:
        work = Path(folder)
        if english:
            try:
                stage(args.translation, args.cutscenes, work)
            except (OSError, ValueError, zipfile.BadZipFile, RuntimeError, HTTPException) as exc:
                raise SystemExit(tr('patch_unavailable', error=exc, url=PAGE)) from exc
        if '--install' in rest:
            result = install(rest)
            if result:
                return result
        try:
            apply(out, work, english)
        except OSError as exc:
            raise SystemExit(tr('apply_failed', error=exc)) from exc
    print(tr('saved'), flush=True)


def options(parent, out):
    """Desktop choices. File prompts are shown only for the local option."""
    import tkinter as tk
    from tkinter import filedialog, ttk
    import webbrowser
    from setup_i18n import LANGUAGES, SetupLanguage

    language = SetupLanguage(Path(out) / 're-nova' / 'setup-language')
    def label(key):
        return tr(key, language.effective_language)

    box = ttk.LabelFrame(parent, text=label('credit'), padding=6)
    box.grid(sticky='ew', pady=(6, 0))
    link = ttk.Label(box, text=PAGE, cursor='hand2', foreground='#1963AE')
    link.grid(row=0, column=0, columnspan=2, sticky='w')
    link.bind('<Button-1>', lambda event: webbrowser.open(PAGE))
    built = (Path(out) / 're-nova' / 'build.json').is_file()
    choice = tk.StringVar(value='keep' if built else 'japanese')
    choices = [('download', 'download'), ('local', 'local'), ('japanese', 'japanese')]
    if built:
        choices.insert(0, ('keep', 'keep'))
    buttons = []
    for i, (value, key) in enumerate(choices):
        button = ttk.Radiobutton(box, text=label(key), variable=choice, value=value)
        button.grid(row=1 + i // 2, column=i % 2, sticky='w', padx=4)
        buttons.append((button, key))

    def change_language(event):
        # The shared setup window handles the picker first, then this toplevel binding.
        widget = event.widget
        if not isinstance(widget, ttk.Combobox) or list(widget['values'])[1:] != list(LANGUAGES.values()):
            return
        index = widget.current()
        if index < 0:
            return
        language.selection = ['auto', *LANGUAGES][index]
        box['text'] = label('credit')
        for button, key in buttons:
            button['text'] = label(key)

    parent.winfo_toplevel().bind('<<ComboboxSelected>>', change_language, add='+')

    def arguments():
        if choice.get() == 'keep':
            return []
        if choice.get() != 'local':
            return ['--translation', choice.get()]
        patch = filedialog.askopenfilename(parent=parent, title=label('patch_title'),
                                            filetypes=[(label('patch_type'), '*.zip *.cpk')])
        if not patch:
            raise ValueError(label('select_patch'))
        movie = filedialog.askopenfilename(parent=parent, title=label('movie_title'),
                                            filetypes=[(label('movie_type'), '*.cpk')])
        return ['--translation', patch] + (['--cutscenes', movie] if movie else [])

    return arguments


_STRINGS = r'''{
  "en": {
    "credit": "English translation by Arks-Layer",
    "download": "Download patch + movies", "local": "Local files",
    "japanese": "Japanese (disable rePatch)", "keep": "Keep current",
    "patch_title": "Arks-Layer patch ZIP or patch CPK", "patch_type": "Patch",
    "movie_title": "Cutscene CPK (Cancel to skip)", "movie_type": "Movie",
    "select_patch": "Select the English patch or choose another language option.",
    "official": "Expected an HTTPS link on arks-layer.com",
    "size_limit": "{name} exceeds the size limit",
    "incomplete": "Incomplete download of {name}",
    "direct_unavailable": "Direct links unavailable. Please select a local copy instead.",
    "downloading": "Downloading {url}",
    "swapped": "The patch and cutscene archives are swapped.",
    "multiple": "Multiple copies of {name}. Select a single patch.",
    "missing": "The ZIP does not contain {name}",
    "invalid_cpk": "Invalid CPK archive for {name}",
    "local_required": "--cutscenes requires a local translation",
    "separate": "Choose the translation separately from updating native code or downloading tools.",
    "install_first": "Install the game first or supply --install with the game dump.",
    "english_status": "English translation by Arks-Layer ({url})",
    "japanese_status": "Japanese: disabling all rePatch overrides without removing files.",
    "patch_unavailable": "English patch unavailable: {error}. Check your files or visit {url}",
    "apply_failed": "Could not apply the language selection. Close the game and retry: {error}",
    "saved": "Translation settings saved."
  },
  "fr": {
    "credit": "Traduction anglaise par Arks-Layer",
    "download": "Télécharger le patch et les vidéos", "local": "Fichiers locaux",
    "japanese": "Japonais (désactiver rePatch)", "keep": "Conserver le choix actuel",
    "patch_title": "ZIP ou CPK du patch Arks-Layer", "patch_type": "Patch",
    "movie_title": "CPK des cinématiques (Annuler pour ignorer)", "movie_type": "Vidéo",
    "select_patch": "Sélectionnez le patch anglais ou une autre option.",
    "official": "Un lien HTTPS sur arks-layer.com est attendu",
    "size_limit": "{name} dépasse la taille maximale",
    "incomplete": "Téléchargement incomplet de {name}",
    "direct_unavailable": "Liens directs indisponibles. Sélectionnez une copie locale.",
    "downloading": "Téléchargement de {url}",
    "swapped": "Les archives du patch et des cinématiques sont inversées.",
    "multiple": "Plusieurs copies de {name}. Sélectionnez un seul patch.",
    "missing": "Le ZIP ne contient pas {name}",
    "invalid_cpk": "Archive CPK invalide pour {name}",
    "local_required": "--cutscenes nécessite une traduction locale",
    "separate": "Choisissez la traduction séparément de la mise à jour du code ou du téléchargement des outils.",
    "install_first": "Installez d’abord le jeu ou fournissez --install avec le dump.",
    "english_status": "Traduction anglaise par Arks-Layer ({url})",
    "japanese_status": "Japonais : désactivation des modifications rePatch sans supprimer de fichiers.",
    "patch_unavailable": "Patch anglais indisponible : {error}. Vérifiez les fichiers ou consultez {url}",
    "apply_failed": "Impossible d’appliquer la langue. Fermez le jeu et réessayez : {error}",
    "saved": "Paramètres de traduction enregistrés."
  },
  "es": {
    "credit": "Traducción al inglés de Arks-Layer",
    "download": "Descargar parche y vídeos", "local": "Archivos locales",
    "japanese": "Japonés (desactivar rePatch)", "keep": "Mantener actual",
    "patch_title": "ZIP o CPK del parche de Arks-Layer", "patch_type": "Parche",
    "movie_title": "CPK de escenas (Cancelar para omitir)", "movie_type": "Vídeo",
    "select_patch": "Selecciona el parche inglés u otra opción.",
    "official": "Se esperaba un enlace HTTPS de arks-layer.com",
    "size_limit": "{name} supera el límite de tamaño",
    "incomplete": "Descarga incompleta de {name}",
    "direct_unavailable": "Enlaces directos no disponibles. Selecciona una copia local.",
    "downloading": "Descargando {url}",
    "swapped": "Los archivos del parche y las escenas están intercambiados.",
    "multiple": "Varias copias de {name}. Selecciona un solo parche.",
    "missing": "El ZIP no contiene {name}",
    "invalid_cpk": "Archivo CPK no válido para {name}",
    "local_required": "--cutscenes requiere una traducción local",
    "separate": "Elige la traducción por separado de la actualización del código o la descarga de herramientas.",
    "install_first": "Instala primero el juego o proporciona --install con el volcado.",
    "english_status": "Traducción al inglés de Arks-Layer ({url})",
    "japanese_status": "Japonés: desactivando rePatch sin eliminar archivos.",
    "patch_unavailable": "Parche inglés no disponible: {error}. Revisa los archivos o visita {url}",
    "apply_failed": "No se pudo aplicar el idioma. Cierra el juego y reintenta: {error}",
    "saved": "Configuración de traducción guardada."
  },
  "de": {
    "credit": "Englische Übersetzung von Arks-Layer",
    "download": "Patch und Videos laden", "local": "Lokale Dateien",
    "japanese": "Japanisch (rePatch deaktivieren)", "keep": "Aktuelle Auswahl behalten",
    "patch_title": "Arks-Layer Patch als ZIP oder CPK", "patch_type": "Patch",
    "movie_title": "Film-CPK (Abbrechen zum Überspringen)", "movie_type": "Film",
    "select_patch": "Wählen Sie den englischen Patch oder eine andere Option.",
    "official": "Ein HTTPS-Link auf arks-layer.com wird erwartet",
    "size_limit": "{name} überschreitet die Größenbegrenzung",
    "incomplete": "Unvollständiger Download von {name}",
    "direct_unavailable": "Direktlinks fehlen. Bitte eine lokale Kopie wählen.",
    "downloading": "{url} wird heruntergeladen",
    "swapped": "Patch und Filmarchiv sind vertauscht.",
    "multiple": "Mehrere Kopien von {name}. Wählen Sie einen Patch.",
    "missing": "Das ZIP enthält {name} nicht",
    "invalid_cpk": "Ungültiges CPK-Archiv für {name}",
    "local_required": "--cutscenes erfordert eine lokale Übersetzung",
    "separate": "Wählen Sie die Übersetzung getrennt von Code-Updates oder Werkzeug-Downloads.",
    "install_first": "Installieren Sie zuerst das Spiel oder geben Sie --install mit dem Dump an.",
    "english_status": "Englische Übersetzung von Arks-Layer ({url})",
    "japanese_status": "Japanisch: rePatch wird deaktiviert, Dateien bleiben erhalten.",
    "patch_unavailable": "Englischer Patch nicht verfügbar: {error}. Prüfen Sie die Dateien oder besuchen Sie {url}",
    "apply_failed": "Sprache konnte nicht angewendet werden. Spiel schließen und erneut versuchen: {error}",
    "saved": "Übersetzungseinstellungen gespeichert."
  },
  "it": {
    "credit": "Traduzione inglese di Arks-Layer",
    "download": "Scarica patch e filmati", "local": "File locali",
    "japanese": "Giapponese (disattiva rePatch)", "keep": "Mantieni attuale",
    "patch_title": "ZIP o CPK della patch Arks-Layer", "patch_type": "Patch",
    "movie_title": "CPK dei filmati (Annulla per saltare)", "movie_type": "Filmato",
    "select_patch": "Seleziona la patch inglese o un’altra opzione.",
    "official": "È richiesto un collegamento HTTPS su arks-layer.com",
    "size_limit": "{name} supera il limite di dimensione",
    "incomplete": "Download incompleto di {name}",
    "direct_unavailable": "Link diretti non disponibili. Seleziona una copia locale.",
    "downloading": "Download di {url}",
    "swapped": "Gli archivi della patch e dei filmati sono scambiati.",
    "multiple": "Più copie di {name}. Seleziona una sola patch.",
    "missing": "Lo ZIP non contiene {name}",
    "invalid_cpk": "Archivio CPK non valido per {name}",
    "local_required": "--cutscenes richiede una traduzione locale",
    "separate": "Scegli la traduzione separatamente dagli aggiornamenti del codice o dal download degli strumenti.",
    "install_first": "Installa prima il gioco o fornisci --install con il dump.",
    "english_status": "Traduzione inglese di Arks-Layer ({url})",
    "japanese_status": "Giapponese: disattivazione di rePatch senza rimuovere file.",
    "patch_unavailable": "Patch inglese non disponibile: {error}. Controlla i file o visita {url}",
    "apply_failed": "Impossibile applicare la lingua. Chiudi il gioco e riprova: {error}",
    "saved": "Impostazioni della traduzione salvate."
  },
  "pt-BR": {
    "credit": "Tradução inglesa de Arks-Layer",
    "download": "Baixar patch e vídeos", "local": "Arquivos locais",
    "japanese": "Japonês (desativar rePatch)", "keep": "Manter atual",
    "patch_title": "ZIP ou CPK do patch Arks-Layer", "patch_type": "Patch",
    "movie_title": "CPK de cenas (Cancelar para pular)", "movie_type": "Vídeo",
    "select_patch": "Selecione o patch inglês ou outra opção.",
    "official": "É necessário um link HTTPS de arks-layer.com",
    "size_limit": "{name} excede o limite de tamanho",
    "incomplete": "Download incompleto de {name}",
    "direct_unavailable": "Links diretos indisponíveis. Selecione uma cópia local.",
    "downloading": "Baixando {url}",
    "swapped": "Os arquivos do patch e das cenas estão trocados.",
    "multiple": "Várias cópias de {name}. Selecione um único patch.",
    "missing": "O ZIP não contém {name}",
    "invalid_cpk": "Arquivo CPK inválido para {name}",
    "local_required": "--cutscenes requer uma tradução local",
    "separate": "Escolha a tradução separadamente da atualização do código ou do download de ferramentas.",
    "install_first": "Instale o jogo primeiro ou forneça --install com o dump.",
    "english_status": "Tradução inglesa de Arks-Layer ({url})",
    "japanese_status": "Japonês: desativando rePatch sem remover arquivos.",
    "patch_unavailable": "Patch inglês indisponível: {error}. Verifique os arquivos ou visite {url}",
    "apply_failed": "Não foi possível aplicar o idioma. Feche o jogo e tente novamente: {error}",
    "saved": "Configurações de tradução salvas."
  },
  "zh-Hant": {
    "credit": "英文翻譯由 Arks-Layer 提供",
    "download": "下載補丁與影片", "local": "本機檔案",
    "japanese": "日文（停用 rePatch）", "keep": "保留目前設定",
    "patch_title": "Arks-Layer 補丁 ZIP 或 CPK", "patch_type": "補丁",
    "movie_title": "過場動畫 CPK（取消以略過）", "movie_type": "影片",
    "select_patch": "請選擇英文補丁或其他選項。",
    "official": "需要 arks-layer.com 的 HTTPS 連結",
    "size_limit": "{name} 超過大小限制",
    "incomplete": "{name} 下載不完整",
    "direct_unavailable": "直接連結無法使用。請選擇本機副本。",
    "downloading": "正在下載 {url}",
    "swapped": "補丁和過場動畫封存檔選反了。",
    "multiple": "{name} 有多個副本。請選擇單一補丁。",
    "missing": "ZIP 不包含 {name}",
    "invalid_cpk": "{name} 的 CPK 封存檔無效",
    "local_required": "--cutscenes 需要本機翻譯檔案",
    "separate": "請將翻譯選擇與程式碼更新或工具下載分開進行。",
    "install_first": "請先安裝遊戲，或使用 --install 提供遊戲映像。",
    "english_status": "英文翻譯由 Arks-Layer 提供（{url}）",
    "japanese_status": "日文：停用 rePatch 覆寫，保留檔案。",
    "patch_unavailable": "英文補丁無法使用：{error}。請檢查檔案或前往 {url}",
    "apply_failed": "無法套用語言設定。請關閉遊戲後重試：{error}",
    "saved": "翻譯設定已儲存。"
  },
  "zh-Hans": {
    "credit": "英文翻译由 Arks-Layer 提供",
    "download": "下载补丁和视频", "local": "本地文件",
    "japanese": "日文（禁用 rePatch）", "keep": "保留当前设置",
    "patch_title": "Arks-Layer 补丁 ZIP 或 CPK", "patch_type": "补丁",
    "movie_title": "过场动画 CPK（取消以跳过）", "movie_type": "视频",
    "select_patch": "请选择英文补丁或其他选项。",
    "official": "需要 arks-layer.com 的 HTTPS 链接",
    "size_limit": "{name} 超过大小限制",
    "incomplete": "{name} 下载不完整",
    "direct_unavailable": "直接链接不可用。请选择本地副本。",
    "downloading": "正在下载 {url}",
    "swapped": "补丁和过场动画归档选反了。",
    "multiple": "{name} 有多个副本。请选择单个补丁。",
    "missing": "ZIP 不包含 {name}",
    "invalid_cpk": "{name} 的 CPK 归档无效",
    "local_required": "--cutscenes 需要本地翻译文件",
    "separate": "请将翻译选择与代码更新或工具下载分开进行。",
    "install_first": "请先安装游戏，或使用 --install 提供游戏镜像。",
    "english_status": "英文翻译由 Arks-Layer 提供（{url}）",
    "japanese_status": "日文：禁用 rePatch 覆盖，保留文件。",
    "patch_unavailable": "英文补丁不可用：{error}。请检查文件或访问 {url}",
    "apply_failed": "无法应用语言设置。请关闭游戏后重试：{error}",
    "saved": "翻译设置已保存。"
  },
  "ko": {
    "credit": "영어 번역: Arks-Layer",
    "download": "패치와 영상 다운로드", "local": "로컬 파일",
    "japanese": "일본어 (rePatch 비활성화)", "keep": "현재 설정 유지",
    "patch_title": "Arks-Layer 패치 ZIP 또는 CPK", "patch_type": "패치",
    "movie_title": "영상 CPK (취소하여 건너뛰기)", "movie_type": "영상",
    "select_patch": "영어 패치 또는 다른 옵션을 선택하세요.",
    "official": "arks-layer.com의 HTTPS 링크가 필요합니다",
    "size_limit": "{name}의 크기가 제한을 초과합니다",
    "incomplete": "{name} 다운로드가 완료되지 않았습니다",
    "direct_unavailable": "직접 링크를 사용할 수 없습니다. 로컬 파일을 선택하세요.",
    "downloading": "{url} 다운로드 중",
    "swapped": "패치와 영상 파일이 바뀌었습니다.",
    "multiple": "{name}의 복사본이 여러 개입니다. 패치 하나를 선택하세요.",
    "missing": "ZIP에 {name}이 없습니다",
    "invalid_cpk": "{name}의 CPK 파일이 올바르지 않습니다",
    "local_required": "--cutscenes에는 로컬 번역 파일이 필요합니다",
    "separate": "코드 업데이트나 도구 다운로드와 별도로 번역을 선택하세요.",
    "install_first": "게임을 먼저 설치하거나 --install로 게임 덤프를 지정하세요.",
    "english_status": "영어 번역: Arks-Layer ({url})",
    "japanese_status": "일본어: 파일을 삭제하지 않고 rePatch를 비활성화합니다.",
    "patch_unavailable": "영어 패치를 사용할 수 없습니다: {error}. 파일을 확인하거나 {url}을 방문하세요",
    "apply_failed": "언어 설정을 적용할 수 없습니다. 게임을 닫고 다시 시도하세요: {error}",
    "saved": "번역 설정을 저장했습니다."
  },
  "ru": {
    "credit": "Английский перевод от Arks-Layer",
    "download": "Скачать патч и видео", "local": "Локальные файлы",
    "japanese": "Японский (отключить rePatch)", "keep": "Сохранить текущий выбор",
    "patch_title": "ZIP или CPK патча Arks-Layer", "patch_type": "Патч",
    "movie_title": "CPK роликов (Отмена, чтобы пропустить)", "movie_type": "Видео",
    "select_patch": "Выберите английский патч или другой вариант.",
    "official": "Требуется HTTPS-ссылка на arks-layer.com",
    "size_limit": "{name} превышает ограничение размера",
    "incomplete": "Загрузка {name} не завершена",
    "direct_unavailable": "Прямые ссылки недоступны. Выберите локальную копию.",
    "downloading": "Загрузка {url}",
    "swapped": "Архивы патча и роликов перепутаны.",
    "multiple": "Найдено несколько копий {name}. Выберите один патч.",
    "missing": "В ZIP нет {name}",
    "invalid_cpk": "Недопустимый архив CPK: {name}",
    "local_required": "Для --cutscenes нужна локальная версия перевода",
    "separate": "Выберите перевод отдельно от обновления кода или загрузки инструментов.",
    "install_first": "Сначала установите игру или укажите --install с дампом.",
    "english_status": "Английский перевод от Arks-Layer ({url})",
    "japanese_status": "Японский: отключение rePatch без удаления файлов.",
    "patch_unavailable": "Английский патч недоступен: {error}. Проверьте файлы или посетите {url}",
    "apply_failed": "Не удалось применить язык. Закройте игру и повторите: {error}",
    "saved": "Настройки перевода сохранены."
  },
  "ja": {
    "credit": "英語翻訳：Arks-Layer",
    "download": "パッチと動画をダウンロード", "local": "ローカルファイル",
    "japanese": "日本語（rePatch を無効化）", "keep": "現在の設定を維持",
    "patch_title": "Arks-Layer パッチの ZIP または CPK", "patch_type": "パッチ",
    "movie_title": "動画 CPK（キャンセルで省略）", "movie_type": "動画",
    "select_patch": "英語パッチまたは別の選択肢を選んでください。",
    "official": "arks-layer.com の HTTPS リンクが必要です",
    "size_limit": "{name} はサイズ制限を超えています",
    "incomplete": "{name} のダウンロードが完了していません",
    "direct_unavailable": "直接リンクが利用できません。ローカルのコピーを選択してください。",
    "downloading": "{url} をダウンロード中",
    "swapped": "パッチと動画のアーカイブが逆です。",
    "multiple": "{name} が複数あります。パッチを一つ選択してください。",
    "missing": "ZIP に {name} がありません",
    "invalid_cpk": "{name} の CPK アーカイブが無効です",
    "local_required": "--cutscenes にはローカルの翻訳ファイルが必要です",
    "separate": "コードの更新やツールの取得とは別に翻訳を選択してください。",
    "install_first": "先にゲームをインストールするか、--install でダンプを指定してください。",
    "english_status": "英語翻訳：Arks-Layer（{url}）",
    "japanese_status": "日本語：ファイルを削除せずに rePatch を無効化します。",
    "patch_unavailable": "英語パッチを利用できません：{error}。ファイルを確認するか {url} を参照してください",
    "apply_failed": "言語設定を適用できません。ゲームを終了して再試行してください：{error}",
    "saved": "翻訳設定を保存しました。"
  }
}'''
