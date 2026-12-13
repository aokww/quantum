"""Интерфейс: тексты, тема, ввод/вывод, экраны."""
import codecs, getpass, math, os, re, select, shutil, sys, time, unicodedata
from contextlib import contextmanager
from datetime import datetime
from types import SimpleNamespace

from vault import VAULT

CFG, THEME = VAULT.with_suffix(".cfg"), VAULT.with_name("theme.cfg")
MIN_MASTER = 8
FPS, FLOW_SPEED, FLOW_PERIOD = 30, 0.5, 8
GRAY, RED, YELLOW, GREEN = (125, 125, 135), (255, 90, 90), (255, 200, 60), (80, 220, 140)

THEMES = {
    "cyan":    ((64, 224, 255), (41, 98, 255)),
    "green":   ((80, 220, 140), (30, 150, 90)),
    "red":     ((255, 90, 90),  (170, 30, 30)),
    "yellow":  ((255, 200, 60), (170, 120, 20)),
    "blue":    ((64, 140, 255), (30, 60, 180)),
    "magenta": ((230, 120, 230), (150, 60, 160)),
    "white":   ((225, 225, 225), (130, 130, 150)),
    "orange":  ((255, 160, 60), (180, 90, 20)),
}

LOGO = [
    " ██████╗ ██╗   ██╗ █████╗ ███╗   ██╗████████╗██╗   ██╗███╗   ███╗",
    "██╔═══██╗██║   ██║██╔══██╗████╗  ██║╚══██╔══╝██║   ██║████╗ ████║",
    "██║   ██║██║   ██║███████║██╔██╗ ██║   ██║   ██║   ██║██╔████╔██║",
    "██║▄▄ ██║██║   ██║██╔══██║██║╚██╗██║   ██║   ██║   ██║██║╚██╔╝██║",
    "╚██████╔╝╚██████╔╝██║  ██║██║ ╚████║   ██║   ╚██████╔╝██║ ╚═╝ ██║",
    " ╚══▀▀═╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═══╝   ╚═╝    ╚═════╝ ╚═╝     ╚═╝",
]

LANGS, NAMES, ORDER = ("ru", "en", "zh"), ("Русский", "English", "中國人"), ("en", "ru", "zh")

# Изменяемое состояние: язык, цвета темы, буфер экрана, таймер бездействия
st = SimpleNamespace(lang="en", c1=THEMES["cyan"][0], c2=THEMES["cyan"][1],
                     buf=[], height=0, rebuild=None, active=0.0)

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
    "status": ("разблокировано  ·  {}", "unlocked  ·  {}", "已解锁  ·  {}"),
    "back": ("Нажмите Enter, чтобы вернуться в меню...", "Press Enter to return to the menu...", "按 Enter 键返回菜单..."),
    "unknown": ("Неизвестный пункт.", "Unknown option.", "未知选项。"),
    "goodbye": ("Хранилище заблокировано. До встречи.", "Vault locked. See you soon.", "保险库已锁定，再见。"),
    "bye": ("До свидания.", "Bye.", "再见。"),
    "m_list": ("Список / поиск", "List / search", "列表 / 搜索"),
    "m_add": ("Добавить запись", "Add entry", "添加记录"),
    "m_show": ("Показать запись", "Show entry", "查看记录"),
    "m_edit": ("Изменить запись", "Edit entry", "编辑记录"),
    "m_del": ("Удалить запись", "Delete entry", "删除记录"),
    "m_master": ("Мастер-пароль", "Master password", "主密码"),
    "m_lang": ("Язык", "Language", "语言"),
    "m_exit": ("Выход", "Exit", "退出"),
    "m_data": ("Управление данными", "Data management", "数据管理"),
    "m_gen": ("Генерация", "Generation", "生成"),
    "m_console": ("Консоль", "Console", "控制台"),
    "m_back": ("Назад", "Back", "返回"),
    "m_func": ("Функции", "Functions", "功能"),
    "g_pass": ("Пароль", "Password", "密码"),
    "g_phone": ("Телефон", "Phone", "电话"),
    "g_login": ("Логин", "Login", "登录名"),
    "g_card": ("Банковская карта", "Bank card", "银行卡"),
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
    "pick": ("Введите номер и нажмите Enter", "Type a number and press Enter", "输入编号后按 Enter"),
    "totp_bad": ("Неверный 2FA-ключ.", "Invalid 2FA key.", "2FA 密钥无效。"),
    "totp_edit": ("2FA-ключ (Enter — оставить, - — удалить)", "2FA key (Enter — keep, - — remove)", "2FA 密钥（回车保留，- 删除）"),
    "con_hint": ("Консоль. help — справка, exit — выход.", "Console. help — help, exit — quit.", "控制台。help — 帮助，exit — 退出。"),
    "con_unknown": ("Неизвестная команда.", "Unknown command.", "未知命令。"),
    "classes_hint": ("Классы символов: l=строчные, u=ПРОПИСНЫЕ, d=цифры, s=символы",
                     "Char classes: l=lowercase, u=UPPERCASE, d=digits, s=symbols",
                     "字符类别：l=小写，u=大写，d=数字，s=符号"),
    "classes_prompt": ("Классы [luds]", "Classes [luds]", "类别 [luds]"),
    "country": ("Страна", "Country", "国家"),
    "operator": ("Оператор", "Operator", "运营商"),
    "login_style": ("Тип логина", "Login style", "登录名样式"),
    "login_style_1": ("слово + число", "word + number", "单词 + 数字"),
    "login_style_2": ("слово_слово_число", "word_word_number", "单词_单词_数字"),
    "login_style_3": ("user + цифры", "user + digits", "user + 位数字"),
    "login_style_4": ("случайные строчные буквы", "random lowercase letters", "随机小写字母"),
    "card_system": ("Платёжная система", "Payment system", "支付系统"),
    "stats_total": ("всего", "total", "总计"),
    "stats_weak": ("слабые", "weak", "弱"),
    "stats_medium": ("средние", "medium", "中"),
    "stats_strong": ("сильные", "strong", "强"),
    "stats_2fa": ("с 2FA", "with 2FA", "带 2FA"),
    "ambiguous": ("Неоднозначно: {}", "Ambiguous: {}", "不明确：{}"),
    "usage_search": ("Использование: -search <запрос>", "Usage: -search <query>", "用法：-search <查询>"),
    "usage_show": ("Использование: -show <имя>", "Usage: -show <name>", "用法：-show <名称>"),
    "usage_del": ("Использование: -del <имя>", "Usage: -del <name>", "用法：-del <名称>"),
    "usage_rand": ("Использование: -rand <n> [набор]", "Usage: -rand <n> [set]", "用法：-rand <n> [集合]"),
    "usage_color": ("Использование: -color <имя>", "Usage: -color <name>", "用法：-color <名称>"),
    "usage_gp": ("Использование: -gp[N]", "Usage: -gp[N]", "用法：-gp[N]"),
    "empty_charset": ("Пустой набор символов", "Empty charset", "字符集为空"),
    "unknown_color": ("Неизвестный цвет: {}", "Unknown color: {}", "未知颜色：{}"),
    "theme_set": ("Тема: {}", "Theme: {}", "主题：{}"),
}



def tr(variants):
    return variants[LANGS.index(st.lang)]


def t(key, *args):
    return tr(TEXT[key]).format(*args)


# ---------- вывод ----------

def _ansi():
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return False
    if os.name == "nt":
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


def hl(text):
    """Текст цветом темы, жирным."""
    return paint(text, st.c1, True)


def lerp(a, b, k):
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def cw(ch):
    return 2 if unicodedata.east_asian_width(ch) in "WF" else 1


def width(text):
    return sum(map(cw, _ANSI.sub("", text)))


def term():
    return shutil.get_terminal_size((100, 30))


def lead(text, cols=None):
    return " " * max(0, ((cols or term().columns) - width(text)) // 2)


def fit(text, n):
    out, w = "", 0
    for ch in text:
        if w + cw(ch) > n:
            break
        out, w = out + ch, w + cw(ch)
    return out + " " * (n - w)


def say(text=""):
    st.buf.append(text)
    print(lead(text) + text)


def msg(sym, color, text):
    say(paint(sym + " ", color, True) + text)


def ok(text):
    msg("✔", GREEN, text)


def err(text):
    msg("✖", RED, text)


def info(text):
    say(paint(text, GRAY))


def clear():
    if COLOR:
        print("\033[2J\033[3J\033[H", end="", flush=True)
    elif sys.stdout.isatty():
        os.system("cls" if os.name == "nt" else "clear")


def screen(height):
    st.height = height
    st.buf.clear()
    clear()
    print("\n" * max(0, (term().lines - height) // 2), end="")


def redraw():
    clear()
    print("\n" * max(0, (term().lines - st.height) // 2), end="")
    for line in st.buf:
        print(lead(line) + line)


def wordmark():
    return "".join(paint(c, lerp(st.c1, st.c2, i / 6), True) for i, c in enumerate("QUANTUM"))


def banner(title="", height=12, mark=True):
    screen(height)
    if mark:
        say(wordmark())
    if title:
        info(title)
        say(paint("─" * (width(title) + 6), st.c2))
    say()


def go_fullscreen():
    """Alt+Enter для классической консоли (см. quantum.bat)."""
    if os.name == "nt" and os.environ.get("QUANTUM_FULLSCREEN") == "1":
        import ctypes
        for vk, flag in ((0x12, 0), (0x0D, 0), (0x0D, 2), (0x12, 2)):
            ctypes.windll.user32.keybd_event(vk, 0, flag, 0)
        time.sleep(0.6)


# ---------- ввод ----------

_decoder = codecs.getincrementaldecoder("utf-8")(errors="ignore")


@contextmanager
def no_echo():
    try:
        import termios, tty
        old = termios.tcgetattr(sys.stdin)
        tty.setcbreak(sys.stdin)
    except Exception:
        yield
        return
    try:
        yield
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old)


def _getch(timeout=0.1):
    if os.name == "nt":
        import msvcrt
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch in "\x00\xe0":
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
    if data == b"\x1b":
        while select.select([fd], [], [], 0.02)[0]:
            os.read(fd, 16)
        return ""
    return _decoder.decode(data)


def read_line(prompt, secret=False):
    if not sys.stdin.isatty():
        return (getpass.getpass if secret else input)(lead(prompt) + prompt)
    typed, size = [], term()

    def show():
        shown = paint("•" * len(typed), st.c1) if secret else "".join(typed)
        print("\r" + " " * (term().columns - 1) + "\r" + lead(prompt) + prompt + shown, end="", flush=True)

    with no_echo():
        show()
        while True:
            ch = _getch()
            if term() != size:
                size = term()
                (st.rebuild or redraw)()
                show()
            if not ch:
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
    st.buf.append(prompt + ("" if secret else "".join(typed)))
    return "".join(typed)


def ask(label):
    return read_line(paint("› ", GRAY) + label + ": ").strip()


def ask_password(label):
    return read_line(paint("› ", GRAY) + label + ": ", secret=True)


def confirm(label):
    return ask(f"{label} {t('yn')}").lower() in ("y", "д", "是")


def numbered_choice(items, title=None, back=True, prompt=None):
    """Нумерованный список; возвращает номер (с 1) или None (0 / неверный ввод)."""
    if title:
        say(paint(title, GRAY))
        say()
    for i, it in enumerate(items, 1):
        say(f"{hl(str(i))}  {it}")
    if back:
        say(f"{hl('0')}  {t('m_back')}")
    say()
    c = ask(prompt or (f"0-{len(items)}" if back else f"1-{len(items)}"))
    return int(c) if c.isdecimal() and 0 < int(c) <= len(items) else None


def ask_new_master():
    while True:
        pw = ask_password(t("new_master", MIN_MASTER))
        if len(pw) < MIN_MASTER:
            err(t("too_short"))
        elif ask_password(t("repeat")) != pw:
            err(t("mismatch"))
        else:
            return pw


# ---------- настройки на диске ----------

def _write(path, text):
    try:
        path.write_text(text)
    except OSError:
        pass


def set_theme(name, save=False):
    st.c1, st.c2 = THEMES[name]
    if save:
        _write(THEME, name)


def load_theme():
    try:
        name = THEME.read_text().strip().lower()
    except OSError:
        return
    if name in THEMES:
        set_theme(name)


def saved_language():
    try:
        code = CFG.read_text().strip()
    except OSError:
        return None
    return code if code in LANGS else None


def pick_language(_=None):
    for i, code in enumerate(ORDER, 1):
        say(f"{hl(str(i))}  {NAMES[LANGS.index(code)]}")
    say()
    choice = ask(f"1-3  [{ORDER.index(st.lang) + 1}]")
    if choice in ("1", "2", "3"):
        st.lang = ORDER[int(choice) - 1]
    _write(CFG, st.lang)


# ---------- меню и заставка ----------

def menu_grid(items, per_col=None):
    labw, gap = max(width(label) for _, label in items), 3
    cell, per_col = labw + 3, per_col or len(items)
    max_cols = max(1, (term().columns - 2 + gap) // (cell + gap))
    if -(-len(items) // per_col) > max_cols:
        per_col = -(-len(items) // max_cols)
    cols = [items[i:i + per_col] for i in range(0, len(items), per_col)]
    return [(" " * gap).join(
        hl(f"{c[r][0]:>2}") + " " + fit(c[r][1], labw) if r < len(c) else " " * cell for c in cols)
        for r in range(per_col if len(cols) > 1 else len(items))]


def home_logo(grid_rows):
    w, size = max(map(width, LOGO)), term()
    if size.columns <= w + 2 or size.lines < len(LOGO) + grid_rows + 9:
        return [wordmark()]
    return [paint(line + " " * (w - width(line)), lerp(st.c1, st.c2, i / (len(LOGO) - 1)), True)
            for i, line in enumerate(LOGO)]


def draw_menu(items, per_col=None):
    grid = menu_grid(items, per_col)
    logo = home_logo(len(grid))
    screen(len(logo) + len(grid) + 6)
    for line in logo:
        say(line)
    say()
    say(paint("● ", GREEN) + paint(t("status", datetime.now().strftime("%d.%m.%Y")), GRAY))
    say()
    for line in grid:
        say(line)
    say()
    info(t("pick"))


def read_menu(items, per_col=None):
    st.rebuild = lambda: draw_menu(items, per_col)
    st.rebuild()
    try:
        return read_line(hl("❯ ")).strip()
    finally:
        st.rebuild = None


def flow_color(row, k):
    return lerp(st.c1, st.c2, 0.5 + 0.5 * math.sin(2 * math.pi * (row / FLOW_PERIOD - k * FLOW_SPEED)))


def enter_pressed():
    if os.name == "nt":
        import msvcrt
        return msvcrt.kbhit() and msvcrt.getwch() in "\r\n"
    return bool(select.select([sys.stdin], [], [], 0)[0]) and sys.stdin.read(1) in "\r\n"


def splash():
    tail = ["", t("tagline"), "", t("press")]
    if not COLOR:
        cols, rows = term()
        clear()
        print("\n" * ((rows - len(LOGO) - len(tail)) // 2) + "\n".join(lead(l, cols) + l for l in LOGO + tail), end="")
        input()
        return
    sys.stdout.write("\033[?25l")
    size, start = None, time.monotonic()
    try:
        with no_echo():
            while True:
                if (cur := term()) != size:
                    size = cur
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
