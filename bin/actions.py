"""Действия меню: записи, генераторы данных, консоль."""
import secrets, string
from collections import Counter

from ui import (GRAY, GREEN, RED, THEMES, YELLOW, ask, ask_new_master, ask_password, confirm, err, fit, hl, info,
                numbered_choice, ok, paint, say, set_theme, t, tr)
from vault import POOLS, make_password, rate, stamp, totp_secret

LEVEL_COLOR = {"strong": GREEN, "medium": YELLOW, "weak": RED}
FIELDS = (("username", "username"), ("website", "url"), ("note", "notes"), ("updated", "updated"))


def strength(pw):
    level = rate(pw)
    return paint(t(level), LEVEL_COLOR[level], True)


def show_result(text):
    say()
    say(hl(text))


def table(v, names):
    say(paint("  ".join(fit(t(k), w) for k, w in (("h_name", 18), ("h_user", 16), ("h_url", 24))), GRAY, True))
    for n in names:
        e = v.entries[n]
        say(fit(n, 18) + "  " + fit(e.get("username", ""), 16) + "  " + paint(fit(e.get("url", ""), 24), GRAY))


def show_entry(v, name):
    e = v.entries[name]
    say(paint(name, bold=True))
    for label, key in FIELDS:
        say(paint(t(label) + ": ", GRAY) + e.get(key, "—"))
    say(paint(t("password") + ": ", GRAY) + hl(e["password"]))


def pick(v):
    query = ask(t("p_entry"))
    hits = v.find(query) if query else []
    if not hits:
        if query:
            err(t("nf"))
        return None
    if len(hits) == 1:
        return hits[0]
    i = numbered_choice(hits, back=False, prompt=t("number"))
    return hits[i - 1] if i else None


# ---------- записи ----------

def act_list(v):
    rows = v.search(ask(t("search")))
    say()
    if rows:
        table(v, rows)
    else:
        info(t("nothing"))


def act_add(v):
    name = ask(t("p_name"))
    if not name:
        return err(t("empty"))
    old = [n for n in v.entries if n.lower() == name.lower()]
    if old and not confirm(t("exists")):
        return
    e = {"username": ask(t("username")), "url": ask(t("p_site"))}
    e["password"] = ask_password(t("p_pass")) or make_password()
    e["notes"] = ask(t("p_note"))
    e["created"] = e["updated"] = stamp()
    for n in old:
        del v.entries[n]
    v.entries[name] = e
    v.save()
    say()
    ok(t("saved", strength(e["password"])))


def act_show(v):
    if name := pick(v):
        say()
        show_entry(v, name)
        say()
        info(t("hint"))


def act_edit(v):
    if not (name := pick(v)):
        return
    e = v.entries[name]
    info(t("keep"))
    for label, key in FIELDS[:3]:
        e[key] = ask(f"{t(label)} [{e.get(key, '')}]") or e.get(key, "")
    if pw := ask_password(t("p_new")):
        e["password"] = make_password() if pw == "g" else pw
    if secret := ask(t("totp_edit")):
        if secret == "-":
            e.pop("totp", None)
        elif key := totp_secret(secret):
            e["totp"] = key
        else:
            err(t("totp_bad"))
    e["updated"] = stamp()
    v.save()
    say()
    ok(t("upd_ok"))


def act_delete(v):
    if (name := pick(v)) and confirm(t("del_q", name)):
        del v.entries[name]
        v.save()
        say()
        ok(t("del_ok"))


def act_change_master(v):
    if not v.check_master(ask_password(t("cur_master"))):
        return err(t("wrongpw"))
    v.change_master(ask_new_master())
    say()
    ok(t("master_ok"))


# ---------- генераторы ----------

def _codes(spec):
    """'910-912 919' -> ['910', '911', '912', '919']"""
    out = []
    for part in spec.split():
        a, _, b = part.partition("-")
        out += [str(i) for i in range(int(a), int(b or a) + 1)]
    return out


# код: (название ru/en/zh, префикс страны, длина номера без префикса страны, {оператор: коды})
COUNTRIES = {
    "ru": (("Россия", "Russia", "俄罗斯"), "+7", 10, {
        "МТС": "910-917 919 980-989", "Билайн": "903 905 906 909 962-969", "МегаФон": "920-934 936-939",
        "Tele2": "900 901 902 904 908 950 951 952 953 977 991 995 999", "Yota": "999 958"}),
    "kz": (("Казахстан", "Kazakhstan", "哈萨克斯坦"), "+7", 10, {
        "Beeline": "700-709 747 771 777 778", "Kcell": "701 702 705 707 747 771 775 776 777 778",
        "Tele2": "707 747 771"}),
    "by": (("Беларусь", "Belarus", "白俄罗斯"), "+375", 9, {"A1": "29 33 44", "МТС": "29 33", "life:)": "25"}),
    "ua": (("Украина", "Ukraine", "乌克兰"), "+380", 9, {
        "Киевстар": "67 68 96 97 98", "Vodafone": "50 66 95 99", "lifecell": "63 73 93"}),
    "uz": (("Узбекистан", "Uzbekistan", "乌兹别克斯坦"), "+998", 9, {
        "Beeline": "90 91", "Ucell": "93 94", "Uzmobile": "99", "Mobiuz": "97 88"}),
    "am": (("Армения", "Armenia", "亚美尼亚"), "+374", 8, {
        "VivaCell": "77 93 94 98", "Beeline": "91 99", "Ucom": "55 95 96"}),
    "az": (("Азербайджан", "Azerbaijan", "阿塞拜疆"), "+994", 9, {
        "Azercell": "50 51 55", "Bakcell": "50 55 99", "Nar": "70 77"}),
    "kg": (("Киргизия", "Kyrgyzstan", "吉尔吉斯斯坦"), "+996", 9, {
        "Beeline": "77 55 70", "MegaCom": "55 75 76", "O!": "70 50 77"}),
    "md": (("Молдова", "Moldova", "摩尔多瓦"), "+373", 8, {
        "Orange": "60 69", "Moldcell": "60 78", "Unité": "62"}),
    "tj": (("Таджикистан", "Tajikistan", "塔吉克斯坦"), "+992", 9, {
        "Tcell": "90 93", "МегаФон": "98", "Beeline": "90 91 92"}),
}

# платёжная система: (название, префиксы, длина номера)
CARD_TYPES = {
    "visa": ("Visa", "4", 16),
    "mastercard": ("Mastercard", "51-55 2221-2229", 16),
    "mir": ("Мир", "2200-2204", 16),
    "maestro": ("Maestro", "5018 5020 5038 6304", 16),
    "amex": ("American Express", "34 37", 15),
    "unionpay": ("UnionPay", "62", 16),
}

LOGIN_WORDS = ("nova echo lumen orbit pixel cipher vector radian quartz flint ember cobalt cosmo lyra vega atlas "
               "zen flux titan aurora storm shadow frost neon pulse wander raven maple stone river wind sky star "
               "moon sun ice fire wolf hawk lion").split()


def digits(n):
    return "".join(str(secrets.randbelow(10)) for _ in range(n))


def luhn_digit(body):
    total = sum(sum(divmod(int(d) * (2 if i % 2 == 0 else 1), 10)) for i, d in enumerate(reversed(body)))
    return str((10 - total % 10) % 10)


def gen_password(v=None):
    n = ask(t("length"))
    say()
    info(t("classes_hint"))
    classes = (ask(t("classes_prompt")) or "luds").lower()
    show_result(make_password(int(n) if n.isdecimal() else 20, classes))


def gen_phone(v=None):
    codes = list(COUNTRIES)
    i = numbered_choice([f"{tr(COUNTRIES[c][0])} ({COUNTRIES[c][1]})" for c in codes], t("country") + ":")
    if i is None:
        return
    cc, total, ops = COUNTRIES[codes[i - 1]][1:]
    say()
    names = list(ops)
    j = numbered_choice(names, t("operator") + ":")
    if j is None:
        return
    prefix = secrets.choice(_codes(ops[names[j - 1]]))
    rest = digits(total - len(prefix))
    if len(rest) >= 7:
        rest = f"{rest[:3]}-{rest[3:5]}-{rest[5:7]}"
    elif len(rest) >= 4:
        rest = f"{rest[:2]}-{rest[2:4]}-{rest[4:]}"
    show_result(f"{cc} {prefix} {rest}")


def gen_login(v=None):
    styles = [t(f"login_style_{k}") for k in range(1, 5)]
    i = numbered_choice(styles, t("login_style") + ":", back=False)
    if i is None:
        return
    word, rnd = lambda: secrets.choice(LOGIN_WORDS), secrets.randbelow
    if i == 1:
        name = f"{word()}{rnd(900) + 100}"
    elif i == 2:
        name = f"{word()}_{word()}{rnd(90) + 10}"
    elif i == 3:
        name = f"user{rnd(9000000) + 1000000}"
    else:
        name = "".join(secrets.choice(string.ascii_lowercase) for _ in range(rnd(5) + 8))
    show_result(name)


def gen_card(v=None):
    keys = list(CARD_TYPES)
    i = numbered_choice([CARD_TYPES[k][0] for k in keys], t("card_system") + ":")
    if i is None:
        return
    key = keys[i - 1]
    prefixes, length = CARD_TYPES[key][1:]
    prefix = secrets.choice(_codes(prefixes))
    body = prefix + digits(length - len(prefix) - 1)
    num = body + luhn_digit(body)
    if key == "amex":
        show_result(f"{num[:4]} {num[4:10]} {num[10:]}")
    else:
        show_result(" ".join(num[k:k + 4] for k in range(0, len(num), 4)))


# ---------- консоль ----------

HELP = (
    ("-data", ("показать все записи", "show all entries", "显示所有记录")),
    ("-search <q>", ("поиск по имени/логину/сайту", "search by name/username/url", "按名称/登录名/网站搜索")),
    ("-show <name>", ("показать запись полностью", "show entry in full", "完整显示记录")),
    ("-del <name>", ("удалить запись", "delete entry", "删除记录")),
    ("-stats", ("статистика по паролям", "password statistics", "密码统计")),
    ("-rand <n> [set]", ("случайная строка (set: l/u/d/s, по умолчанию all)",
                         "random string (set: l/u/d/s, default all)", "随机字符串（set: l/u/d/s，默认 all）")),
    ("-color <name>", ("сменить цвет темы", "change theme color", "切换主题颜色")),
    ("-gp[N]", ("пароль длины N (по умолчанию 8)", "password of length N (default 8)", "生成长度为 N 的密码（默认 8）")),
    ("help", ("эта справка", "this help", "此帮助")),
    ("exit", ("выход из консоли", "quit console", "退出控制台")),
)


def find_hits(v, name, usage):
    """Совпадения для консольной команды; при пустом запросе или промахе печатает ошибку и возвращает None."""
    if not name:
        return err(t(usage))
    return v.find(name) or err(t("nf"))


def console_stats(v):
    if not v.entries:
        return info(t("nothing"))
    counts = Counter(rate(e.get("password", "")) for e in v.entries.values())
    rows = (("stats_total", len(v.entries), None), ("stats_weak", counts["weak"], RED),
            ("stats_medium", counts["medium"], YELLOW), ("stats_strong", counts["strong"], GREEN),
            ("stats_2fa", sum(bool(e.get("totp")) for e in v.entries.values()), None))
    for key, n, color in rows:
        say(fit(t(key) + ":", 12) + (paint(str(n), color, True) if color else str(n)))


def run_console(v, cmd):
    head, *args = cmd.split()
    head, arg = head.lower(), " ".join(args)
    if head in ("help", "-help", "?"):
        for name, desc in HELP:
            info(f"{name:<19}{tr(desc)}")
        info(f"{tr(('цвета', 'colors', '颜色'))}: {', '.join(THEMES)}")
    elif head == "-data":
        if v.entries:
            table(v, v.search(""))
    elif head == "-search":
        if not arg:
            return err(t("usage_search"))
        rows = v.search(arg)
        table(v, rows) if rows else err(t("nf"))
    elif head == "-show":
        if hits := find_hits(v, arg, "usage_show"):
            show_entry(v, hits[0]) if len(hits) == 1 else err(t("ambiguous", ", ".join(hits)))
    elif head == "-del":
        if hits := find_hits(v, arg, "usage_del"):
            i = 1 if len(hits) == 1 else numbered_choice(hits, back=False, prompt=t("number"))
            if i and confirm(t("del_q", hits[i - 1])):
                del v.entries[hits[i - 1]]
                v.save()
                ok(t("del_ok"))
    elif head == "-stats":
        console_stats(v)
    elif head == "-rand":
        if not args or not args[0].isdecimal():
            return err(t("usage_rand"))
        spec = args[1].lower() if len(args) > 1 else "all"
        classes = "luds" if spec == "all" else spec
        if not any(c in POOLS for c in classes):
            return err(t("empty_charset"))
        say(hl(make_password(int(args[0]), classes)))
    elif head == "-color":
        if not args:
            return err(t("usage_color"))
        name = args[0].lower()
        if name not in THEMES:
            return err(t("unknown_color", name))
        set_theme(name, save=True)
        ok(t("theme_set", name))
    elif head.startswith("-gp"):
        n = head[3:] or (args[0] if args and args[0].isdecimal() else "")
        if n and not n.isdecimal():
            return err(t("usage_gp"))
        show_result(make_password(int(n or 8), "lud"))
    else:
        err(t("con_unknown"))


def act_console(v):
    info(t("con_hint"))
    say()
    while True:
        cmd = ask("console")
        if not cmd:
            continue
        if cmd.lower() in ("exit", "quit", "-exit", "-quit"):
            return
        run_console(v, cmd)
        say()
