"""Quantum — encrypted password vault. One file, no external libraries. Run: python main.py

Master password -> scrypt -> two keys -> HMAC-SHA256 stream cipher + HMAC tag (encrypt-then-MAC).
Vault: vault.dat next to this script (or $PM_VAULT); language is saved in vault.cfg.
A forgotten master password CANNOT be recovered.
The cipher is built from standard primitives (fine for learning); for serious use prefer AES-GCM.
"""
import codecs, getpass, hashlib, hmac, json, math, os, re, secrets, select, shutil, string, sys, time, unicodedata
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

VAULT = Path(os.environ.get("PM_VAULT") or Path(__file__).with_name("vault.dat"))
CFG = VAULT.with_suffix(".cfg")                                # remembers the chosen language
LOCK_AFTER, CLIP_SECONDS, MIN_MASTER = 300, 20, 8              # seconds, seconds, chars
FPS, FLOW_SPEED, FLOW_PERIOD = 30, 0.5, 8                      # splash animation
CYAN, BLUE, GRAY = (64, 224, 255), (41, 98, 255), (125, 125, 135)    # theme
RED, YELLOW, GREEN = (255, 90, 90), (255, 200, 60), (80, 220, 140)   # status colours
LOGO = [
    " ██████╗ ██╗   ██╗ █████╗ ███╗   ██╗████████╗██╗   ██╗███╗   ███╗",
    "██╔═══██╗██║   ██║██╔══██╗████╗  ██║╚══██╔══╝██║   ██║████╗ ████║",
    "██║   ██║██║   ██║███████║██╔██╗ ██║   ██║   ██║   ██║██╔████╔██║",
    "██║▄▄ ██║██║   ██║██╔══██║██║╚██╗██║   ██║   ██║   ██║██║╚██╔╝██║",
    "╚██████╔╝╚██████╔╝██║  ██║██║ ╚████║   ██║   ╚██████╔╝██║ ╚═╝ ██║",
    " ╚══▀▀═╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═══╝   ╚═╝    ╚═════╝ ╚═╝     ╚═╝",
]

# ---------------------------------------------------------------- translations: (Russian, English, Chinese)
LANG, LANGS, NAMES = "ru", {"ru": 0, "en": 1, "zh": 2}, ["Русский", "English", "中文"]   # Russian by default
TEXT = {
    "tagline": ("зашифровано  ·  локально  ·  только ваше", "encrypted  ·  local  ·  yours", "加密  ·  本地  ·  属于你"),
    "press": ("Нажмите Enter, чтобы продолжить...", "Press Enter to continue...", "按 Enter 键继续..."),
    "unlock": ("Разблокируйте хранилище", "Unlock your vault", "解锁你的保险库"),
    "create": ("Хранилище не найдено — создадим новое.", "No vault found — let's create one.", "未找到保险库，现在创建一个。"),
    "master": ("Мастер-пароль", "Master password", "主密码"),
    "wrong": ("Неверный пароль (или файл повреждён).", "Wrong password (or corrupted file).", "密码错误（或文件已损坏）。"),
    "too_many": ("Слишком много попыток.", "Too many attempts.", "尝试次数过多。"),
    "locked": ("Сессия заблокирована из-за бездействия.", "Session locked due to inactivity.", "因长时间无操作，会话已锁定。"),
    "new_master": ("Новый мастер-пароль (минимум {} символов)", "New master password (min {} chars)", "新主密码（至少 {} 个字符）"),
    "repeat": ("Повторите пароль", "Repeat it", "再输入一次"),
    "too_short": ("Слишком короткий пароль.", "Too short.", "密码太短。"),
    "mismatch": ("Пароли не совпадают.", "Passwords don't match.", "两次输入的密码不一致。"),
    "status": ("разблокировано  ·  записей: {}", "unlocked  ·  entries: {}", "已解锁  ·  记录数：{}"),
    "back": ("Нажмите Enter, чтобы вернуться в меню...", "Press Enter to return to the menu...", "按 Enter 键返回菜单..."),
    "unknown": ("Неизвестный пункт.", "Unknown option.", "未知选项。"),
    "goodbye": ("Хранилище заблокировано. До встречи.", "Vault locked. See you soon.", "保险库已锁定，再见。"),
    "bye": ("До свидания.", "Bye.", "再见。"),
    "m_list": ("Список / поиск", "List / search", "列表 / 搜索"),
    "m_add": ("Добавить запись", "Add entry", "添加记录"),
    "m_copy": ("Копировать пароль", "Copy password", "复制密码"),
    "m_show": ("Показать запись", "Show entry", "查看记录"),
    "m_edit": ("Изменить запись", "Edit entry", "编辑记录"),
    "m_del": ("Удалить запись", "Delete entry", "删除记录"),
    "m_gen": ("Генератор паролей", "Password generator", "密码生成器"),
    "m_master": ("Сменить мастер-пароль", "Change master password", "更改主密码"),
    "m_lang": ("Язык", "Language", "语言"),
    "m_exit": ("Выход", "Exit", "退出"),
    "search": ("Поиск (Enter — показать все)", "Search (Enter — show all)", "搜索（回车显示全部）"),
    "nothing": ("Пока ничего нет.", "Nothing here yet.", "这里还没有内容。"),
    "h_name": ("НАЗВАНИЕ", "NAME", "名称"),
    "h_user": ("ЛОГИН", "USERNAME", "用户名"),
    "h_url": ("САЙТ", "URL", "网址"),
    "p_name": ("Название (например, GitHub)", "Name (e.g. GitHub)", "名称（例如 GitHub）"),
    "empty": ("Название не может быть пустым.", "Name can't be empty.", "名称不能为空。"),
    "exists": ("Запись уже есть. Перезаписать?", "Entry exists. Overwrite?", "记录已存在，要覆盖吗？"),
    "username": ("Логин", "Username", "用户名"),
    "p_site": ("Сайт (необязательно)", "Website (optional)", "网站（可选）"),
    "p_pass": ("Пароль (Enter — сгенерировать)", "Password (Enter — generate)", "密码（回车自动生成）"),
    "p_note": ("Заметка (необязательно)", "Note (optional)", "备注（可选）"),
    "saved": ("Сохранено. Надёжность пароля: {}", "Saved. Password strength: {}", "已保存。密码强度：{}"),
    "weak": ("слабый", "weak", "弱"),
    "medium": ("средний", "medium", "中"),
    "strong": ("сильный", "strong", "强"),
    "p_entry": ("Название записи (или его часть)", "Entry name (or part of it)", "记录名称（或其一部分）"),
    "nf": ("Не найдено.", "Not found.", "未找到。"),
    "number": ("Номер", "Number", "编号"),
    "copied": ("Пароль скопирован в буфер обмена.", "Password copied to clipboard.", "密码已复制到剪贴板。"),
    "clears": ("Очистка через {} с  ·  Ctrl+C — очистить сейчас", "Clears in {}s  ·  Ctrl+C to clear now", "{} 秒后清除  ·  按 Ctrl+C 立即清除"),
    "clip_done": ("Буфер обмена очищен.", "Clipboard cleared.", "剪贴板已清除。"),
    "no_clip": ("Буфер обмена недоступен. Ваш пароль:", "Clipboard unavailable. Your password:", "剪贴板不可用，你的密码是："),
    "website": ("Сайт", "Website", "网站"),
    "note": ("Заметка", "Note", "备注"),
    "updated": ("Изменено", "Updated", "更新时间"),
    "password": ("Пароль", "Password", "密码"),
    "hint": ("Экран очистится при возврате в меню.", "The screen is cleared when you return to the menu.", "返回菜单时屏幕会被清除。"),
    "keep": ("Enter — оставить текущее значение.", "Press Enter to keep the current value.", "按回车保留当前值。"),
    "p_new": ("Новый пароль (Enter — оставить, g — сгенерировать)", "New password (Enter — keep, g — generate)", "新密码（回车保留，g 自动生成）"),
    "upd_ok": ("Запись обновлена.", "Entry updated.", "记录已更新。"),
    "del_q": ("Удалить «{}»?", "Delete “{}”?", "删除「{}」吗？"),
    "del_ok": ("Запись удалена.", "Entry deleted.", "记录已删除。"),
    "yn": ("[д/Н]", "[y/N]", "[y/N]"),
    "length": ("Длина [20]", "Length [20]", "长度 [20]"),
    "cur_master": ("Текущий мастер-пароль", "Current master password", "当前主密码"),
    "wrongpw": ("Неверный пароль.", "Wrong password.", "密码错误。"),
    "master_ok": ("Мастер-пароль изменён.", "Master password changed.", "主密码已更改。"),
}


def t(key, *args):
    return TEXT[key][LANGS[LANG]].format(*args)


# ---------------------------------------------------------------- terminal helpers
def _ansi():
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return False
    if os.name == "nt":  # enable ANSI escape codes on Windows 10+
        try:
            import ctypes
            k, mode = ctypes.windll.kernel32, ctypes.c_uint32()
            h = k.GetStdHandle(-11)
            return bool(k.GetConsoleMode(h, ctypes.byref(mode)) and k.SetConsoleMode(h, mode.value | 4))
        except Exception:
            os.system("")
    return True


COLOR = _ansi()
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def paint(text, rgb=None, bold=False):
    if not COLOR:
        return text
    return ("\033[1m" if bold else "") + ("\033[38;2;%d;%d;%dm" % rgb if rgb else "") + text + "\033[0m"


def lerp(a, b, k):
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def cw(ch):  # display width of one character (Chinese characters take two columns)
    return 2 if unicodedata.east_asian_width(ch) in "WF" else 1


def width(text):
    return sum(map(cw, _ANSI.sub("", text)))


def term():
    return shutil.get_terminal_size((100, 30))


def lead(text, cols=None):
    """Spaces that put `text` in the horizontal middle."""
    return " " * max(0, ((cols or term().columns) - width(text)) // 2)


_buf, _height = [], 0   # lines of the current screen: lets us redraw it when the window is resized
_decoder = codecs.getincrementaldecoder("utf-8")(errors="ignore")


def say(text=""):
    _buf.append(text)
    print(lead(text) + text)


def msg(sym, color, text):
    say(paint(sym + " ", color, True) + text)


ok = lambda text: msg("✔", GREEN, text)
err = lambda text: msg("✖", RED, text)
info = lambda text: say(paint(text, GRAY))


def fit(text, n):  # cut / pad to exactly n display columns
    out, w = "", 0
    for ch in text:
        if w + cw(ch) > n:
            break
        out, w = out + ch, w + cw(ch)
    return out + " " * (n - w)


def clear():
    if COLOR:
        print("\033[2J\033[3J\033[H", end="", flush=True)  # also wipes scrollback (old passwords)
    elif sys.stdout.isatty():
        os.system("cls" if os.name == "nt" else "clear")


def screen(height):
    """Start a new screen: clear it and leave blank lines on top so `height` lines end up vertically centred."""
    global _height
    _height = height
    _buf.clear()
    clear()
    print("\n" * max(0, (term().lines - height) // 2), end="")


def redraw():
    """Draw the current screen again for the new window size."""
    clear()
    print("\n" * max(0, (term().lines - _height) // 2), end="")
    for line in _buf:
        print(lead(line) + line)


def _getch(timeout=0.1):
    """Next typed character; None if nothing was typed in `timeout` seconds; "" for ignored keys."""
    if os.name == "nt":
        import msvcrt
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch in "\x00\xe0":  # arrows / F-keys: skip the second code
                    msvcrt.getwch()
                    return ""
                return ch
            time.sleep(0.02)
        return None
    fd = sys.stdin.fileno()
    if not select.select([fd], [], [], timeout)[0]:
        return None
    data = os.read(fd, 1)
    if not data:
        raise EOFError
    if data == b"\x1b":  # arrow keys etc.: drop the rest of the escape sequence
        while select.select([fd], [], [], 0.02)[0]:
            os.read(fd, 16)
        return ""
    return _decoder.decode(data)


def read_line(prompt, secret=False):
    """Read one line. The prompt is centred; if the window is resized the whole screen is redrawn."""
    if not sys.stdin.isatty():  # piped input (tests, scripts)
        return (getpass.getpass if secret else input)(lead(prompt) + prompt)
    typed, size = [], term()

    def show():
        shown = paint("•" * len(typed), CYAN) if secret else "".join(typed)
        print("\r" + " " * (term().columns - 1) + "\r" + lead(prompt) + prompt + shown, end="", flush=True)

    with no_echo():
        show()
        while True:
            ch = _getch()
            if term() != size:  # window resized -> lay the screen out again
                size = term()
                redraw()
                show()
            if ch is None or ch == "":
                continue
            if ch in "\r\n":
                break
            if ch == "\x03":
                raise KeyboardInterrupt
            if ch == "\x04":
                raise EOFError
            if ch in "\x7f\b":
                if typed:
                    typed.pop()
            elif ch.isprintable():
                typed.append(ch)
            show()
    print()
    _buf.append(prompt + ("" if secret else "".join(typed)))
    return "".join(typed)


ask = lambda label: read_line(paint("› ", GRAY) + label + ": ").strip()
ask_password = lambda label: read_line(paint("› ", GRAY) + label + ": ", secret=True)
confirm = lambda label: ask(f"{label} {t('yn')}").lower() in ("y", "д", "是")


def wordmark():
    return "".join(paint(c, lerp(CYAN, BLUE, i / 6), True) for i, c in enumerate("QUANTUM"))


def banner(title="", height=12, mark=True):
    screen(height)
    if mark:
        say(wordmark())
    if title:
        info(title)
    say()


def go_fullscreen():
    """Classic console only (set by quantum.bat): press Alt+Enter once to enter full screen."""
    if os.name == "nt" and os.environ.get("QUANTUM_FULLSCREEN") == "1":
        import ctypes
        for vk, flag in ((0x12, 0), (0x0D, 0), (0x0D, 2), (0x12, 2)):
            ctypes.windll.user32.keybd_event(vk, 0, flag, 0)
        time.sleep(0.6)


# ---------------------------------------------------------------- crypto + vault
class WrongPassword(Exception):
    pass


def derive_keys(password, salt):
    k = hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64 * 2**20, dklen=64)
    return k[:32], k[32:]  # (encryption key, integrity key)


def xor_stream(key, nonce, data):
    """Keystream = HMAC(key, nonce + counter) XOR data."""
    base, n = hmac.new(key, nonce, "sha256"), len(data)
    blocks = []
    for i in range(n // 32 + 1):
        h = base.copy()
        h.update(i.to_bytes(8, "big"))
        blocks.append(h.digest())
    stream = b"".join(blocks)[:n]
    return (int.from_bytes(data, "big") ^ int.from_bytes(stream, "big")).to_bytes(n, "big")


def tag(mac_key, salt, nonce, ct):
    return hmac.new(mac_key, salt + nonce + ct, "sha256").digest()


class Vault:
    """File: salt(16) | nonce(16) | tag(32) | ciphertext."""

    def __init__(self, entries, keys, salt):
        self.entries, self.keys, self.salt = entries, keys, salt

    @classmethod
    def create(cls, password):
        salt = os.urandom(16)
        vault = cls({}, derive_keys(password, salt), salt)
        vault.save()
        return vault

    @classmethod
    def open(cls, password):
        blob = VAULT.read_bytes()
        salt, nonce, mac, ct = blob[:16], blob[16:32], blob[32:64], blob[64:]
        enc_key, mac_key = derive_keys(password, salt)
        if len(blob) < 64 or not hmac.compare_digest(mac, tag(mac_key, salt, nonce, ct)):
            raise WrongPassword  # wrong password OR modified file
        return cls(json.loads(xor_stream(enc_key, nonce, ct)), (enc_key, mac_key), salt)

    def save(self):
        nonce = os.urandom(16)  # a NEW nonce on every save
        ct = xor_stream(self.keys[0], nonce, json.dumps(self.entries, ensure_ascii=False).encode())
        tmp = VAULT.with_suffix(".tmp")
        with open(tmp, "wb") as f:
            f.write(self.salt + nonce + tag(self.keys[1], self.salt, nonce, ct) + ct)
            f.flush()
            os.fsync(f.fileno())
        if VAULT.exists():
            shutil.copy2(VAULT, VAULT.with_suffix(".bak"))
        os.replace(tmp, VAULT)  # atomic: a crash can't corrupt the vault

    def change_master(self, password):
        self.salt = os.urandom(16)
        self.keys = derive_keys(password, self.salt)
        self.save()

    def check_master(self, password):
        return hmac.compare_digest(derive_keys(password, self.salt)[1], self.keys[1])

    def find(self, query):
        q = query.lower()
        return [n for n in self.entries if n.lower() == q] or [n for n in self.entries if q in n.lower()]


# ---------------------------------------------------------------- helpers
def generate_password(n=20):
    pools = [string.ascii_lowercase, string.ascii_uppercase, string.digits, "!@#$%^&*()-_=+"]
    chars = [secrets.choice(p) for p in pools] + [secrets.choice("".join(pools)) for _ in range(max(n, 4) - 4)]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def strength(pw):
    kinds = sum(any(f(c) for c in pw) for f in (str.islower, str.isupper, str.isdigit, lambda c: not c.isalnum()))
    key, color = (("strong", GREEN) if len(pw) >= 14 and kinds >= 3 else
                  ("medium", YELLOW) if len(pw) >= 10 and kinds >= 2 else ("weak", RED))
    return paint(t(key), color, True)


def clip(text):
    """Copy via tkinter, auto-clear later. Returns False if no clipboard is available."""
    try:
        import tkinter
        root = tkinter.Tk()
        root.withdraw()
    except Exception:
        return False
    try:
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        ok(t("copied"))
        try:
            for left in range(CLIP_SECONDS, 0, -1):
                line = t("clears", f"{left:>2}")
                print("\r" + lead(line) + paint(line, GRAY), end="", flush=True)
                time.sleep(1)
                root.update()
        except KeyboardInterrupt:
            pass
        print()
        try:
            if root.clipboard_get() == text:  # leave it alone if you copied something else
                root.clipboard_clear()
                root.update()
        except Exception:
            pass
        ok(t("clip_done"))
    finally:
        root.destroy()
    return True


def pick(v):
    """Find an entry by part of its name (asks for a number if several match)."""
    query = ask(t("p_entry"))
    hits = v.find(query) if query else []
    if not hits:
        query and err(t("nf"))
        return None
    if len(hits) == 1:
        return hits[0]
    for i, n in enumerate(hits, 1):
        say(f"{paint(str(i), CYAN, True)}  {n}")
    c = ask(t("number"))
    return hits[int(c) - 1] if c.isdigit() and 0 < int(c) <= len(hits) else None


def pick_language():
    global LANG
    for i, name in enumerate(NAMES, 1):
        say(f"{paint(str(i), CYAN, True)}  {name}")
    say()
    choice = ask(f"1-3  [{LANGS[LANG] + 1}]")
    if choice in ("1", "2", "3"):
        LANG = list(LANGS)[int(choice) - 1]
    try:
        CFG.write_text(LANG)
    except OSError:
        pass


def load_language():
    global LANG
    try:
        code = CFG.read_text().strip()
    except OSError:
        return False
    if code in LANGS:
        LANG = code
    return code in LANGS


# ---------------------------------------------------------------- menu actions
def act_list(v):
    q = ask(t("search")).lower()
    rows = sorted(n for n, e in v.entries.items() if q in (n + e.get("username", "") + e.get("url", "")).lower())
    say()
    if not rows:
        return info(t("nothing"))
    say(paint(fit(t("h_name"), 18) + "  " + fit(t("h_user"), 16) + "  " + fit(t("h_url"), 20), GRAY, True))
    for n in rows:
        e = v.entries[n]
        say(fit(n, 18) + "  " + fit(e.get("username", ""), 16) + "  " + paint(fit(e.get("url", ""), 20), GRAY))


def act_add(v):
    name = ask(t("p_name"))
    if not name:
        return err(t("empty"))
    old = [n for n in v.entries if n.lower() == name.lower()]
    if old and not confirm(t("exists")):
        return
    e = {"username": ask(t("username")), "url": ask(t("p_site"))}
    e["password"] = ask_password(t("p_pass")) or generate_password()
    e["notes"], e["created"], e["updated"] = ask(t("p_note")), now(), now()
    for n in old:
        del v.entries[n]
    v.entries[name] = e
    v.save()
    say()
    ok(t("saved", strength(e["password"])))


def act_copy(v):
    if name := pick(v):
        say()
        if not clip(v.entries[name]["password"]):
            err(t("no_clip"))
            say(paint(v.entries[name]["password"], CYAN, True))


def act_show(v):
    if not (name := pick(v)):
        return
    e = v.entries[name]
    say()
    say(paint(name, bold=True))
    for label, key in (("username", "username"), ("website", "url"), ("note", "notes"), ("updated", "updated")):
        say(paint(t(label) + ": ", GRAY) + e.get(key, "—"))
    say(paint(t("password") + ": ", GRAY) + paint(e["password"], CYAN, True))
    say()
    info(t("hint"))


def act_edit(v):
    if not (name := pick(v)):
        return
    e = v.entries[name]
    info(t("keep"))
    for key, label in (("username", "username"), ("url", "website"), ("notes", "note")):
        e[key] = ask(f"{t(label)} [{e.get(key, '')}]") or e.get(key, "")
    if pw := ask_password(t("p_new")):
        e["password"] = generate_password() if pw == "g" else pw
    e["updated"] = now()
    v.save()
    say()
    ok(t("upd_ok"))


def act_delete(v):
    if (name := pick(v)) and confirm(t("del_q", name)):
        del v.entries[name]
        v.save()
        say()
        ok(t("del_ok"))


def act_generate(v):
    n = ask(t("length"))
    say()
    say(paint(generate_password(int(n) if n.isdigit() else 20), CYAN, True))


def act_change_master(v):
    if not v.check_master(ask_password(t("cur_master"))):
        return err(t("wrongpw"))
    v.change_master(ask_new_master())
    say()
    ok(t("master_ok"))


# (text key, action, screen height used for vertical centring)
MENU = [("m_list", act_list, 14), ("m_add", act_add, 13), ("m_copy", act_copy, 10), ("m_show", act_show, 14),
        ("m_edit", act_edit, 13), ("m_del", act_delete, 9), ("m_gen", act_generate, 8),
        ("m_master", act_change_master, 10), ("m_lang", lambda v: pick_language(), 9)]
now = lambda: datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------- screens
def flow_color(row, k):
    """Cyan <-> blue; the pattern slides from top to bottom over time."""
    return lerp(CYAN, BLUE, 0.5 + 0.5 * math.sin(2 * math.pi * (row / FLOW_PERIOD - k * FLOW_SPEED)))


def enter_pressed():
    if os.name == "nt":
        import msvcrt
        return msvcrt.kbhit() and msvcrt.getwch() in "\r\n"
    return bool(select.select([sys.stdin], [], [], 0)[0]) and sys.stdin.read(1) in "\r\n"


@contextmanager
def no_echo():
    """Unix: don't echo keys typed during the animation (does nothing on Windows)."""
    try:
        import termios, tty
        old = termios.tcgetattr(sys.stdin)
        tty.setcbreak(sys.stdin)
    except Exception:  # Windows or stdin is not a terminal
        yield
        return
    try:
        yield
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old)


def splash():
    tail = ["", t("tagline"), "", t("press")]
    if not COLOR:  # no colours -> no animation
        cols, rows = term()
        clear()
        print("\n" * ((rows - len(LOGO) - len(tail)) // 2) + "\n".join(lead(l, cols) + l for l in LOGO + tail), end="")
        return input() and None
    sys.stdout.write("\033[?25l")  # hide cursor
    size, start = None, time.monotonic()
    try:
        with no_echo():
            while True:
                if (now_size := term()) != size:  # first frame or window resized -> lay everything out again
                    size = now_size
                    cols, rows = size
                    logo = LOGO if cols > len(LOGO[0]) else ["Q U A N T U M"]
                    top, left = max(0, (rows - len(logo) - len(tail)) // 2), (cols - len(logo[0])) // 2 + 1
                    print("\033[2J\033[3J\033[H" + "\n" * (top + len(logo)) + "\n".join(
                        lead(l, cols) + paint(l, GRAY if i < 3 else None) for i, l in enumerate(tail)), end="")
                k = time.monotonic() - start
                sys.stdout.write("".join(f"\033[{top + i + 1};{left}H{paint(l, flow_color(i, k), True)}"
                                         for i, l in enumerate(logo)))
                sys.stdout.flush()
                if enter_pressed():
                    break
                time.sleep(1 / FPS)
    finally:
        sys.stdout.write("\033[?25h")


def ask_new_master():
    while True:
        pw = ask_password(t("new_master", MIN_MASTER))
        if len(pw) < MIN_MASTER:
            err(t("too_short"))
        elif ask_password(t("repeat")) != pw:
            err(t("mismatch"))
        else:
            return pw


def login(v=None, note=None):
    """Open the vault (v=None) or re-check the master password of an open one."""
    if v is None and not VAULT.exists():
        banner(t("create"), 8, mark=False)
        return Vault.create(ask_new_master())
    banner(note or t("unlock"), 6, mark=False)
    for _ in range(3):
        try:
            pw = ask_password(t("master"))
            if v is None:
                return Vault.open(pw)
            if v.check_master(pw):
                return v
        except WrongPassword:
            pass
        time.sleep(1)  # slows down brute force
        err(t("wrong"))
    sys.exit(t("too_many"))


def draw_home(v):
    screen(len(MENU) + 7)
    say(wordmark())
    say(paint("● ", GREEN) + paint(t("status", len(v.entries)), GRAY))
    say()
    for i, label in [*enumerate((t(m[0]) for m in MENU), 1), (0, t("m_exit"))]:
        say(f"{paint(str(i), CYAN, True)}  {label}")
    say()


def main():
    go_fullscreen()
    first_run = not load_language()
    splash()
    if first_run:  # first launch: choose the language (Enter keeps Russian)
        banner("Язык  ·  Language  ·  语言", 8, mark=False)
        pick_language()
    vault, last = login(), time.monotonic()
    while True:
        draw_home(vault)
        choice = read_line(paint("❯ ", CYAN, True)).strip()
        if time.monotonic() - last > LOCK_AFTER:
            login(vault, t("locked"))
        last = time.monotonic()
        if choice == "0":
            break
        if choice.isdigit() and 0 < int(choice) <= len(MENU):
            key, action, height = MENU[int(choice) - 1]
            banner(t(key), height + (len(vault.entries) if key == "m_list" else 0))
            action(vault)
            say()
            read_line(paint(t("back"), GRAY))
        else:
            err(t("unknown"))
            time.sleep(0.8)
    screen(1)
    info(t("goodbye"))


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n" + t("bye"))