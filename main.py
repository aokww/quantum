"""Quantum — локальный зашифрованный менеджер паролей. Точка входа и меню."""
import getpass, sys, time

from actions import (act_change_master, act_console, act_delete, act_add, act_edit, act_list, act_show,
                     gen_card, gen_login, gen_password, gen_phone)
from ui import (GRAY, ask_new_master, ask_password, banner, err, go_fullscreen, info, load_theme, pick_language,
                read_line, read_menu, saved_language, say, screen, splash, st, paint, t)
from vault import VAULT, Vault, WrongPassword

LOCK_AFTER = 300  # секунд бездействия до блокировки


def login(v=None, note=None):
    """Открывает хранилище (или создаёт его); с v — повторная проверка после блокировки."""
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
        time.sleep(1)
        err(t("wrong"))
    sys.exit(t("too_many"))


def guard(v):
    if time.monotonic() - st.active > LOCK_AFTER:
        login(v, t("locked"))
    st.active = time.monotonic()


def page(key, action, height, mark=True, grow=False):
    """Пункт меню: экран с заголовком, действие, ожидание Enter."""
    def run(v):
        banner(t(key), height + (len(v.entries) if grow else 0), mark)
        action(v)
        say()
        read_line(paint(t("back"), GRAY))
    return key, run


def menu(vault, entries, per_col=None, root=False):
    """entries: [(ключ названия, обработчик)]; нумерация с 1, 0 — назад / выход."""
    while True:
        items = [(i, t(key)) for i, (key, _) in enumerate(entries, 1)] + [(0, t("m_exit" if root else "m_back"))]
        choice = read_menu(items, per_col)
        guard(vault)
        if choice == "0":
            return
        if choice.isdecimal() and 0 < int(choice) <= len(entries):
            entries[int(choice) - 1][1](vault)
        else:
            err(t("unknown"))
            time.sleep(0.8)


DATA = [page("m_list", act_list, 14, grow=True), page("m_add", act_add, 13), page("m_show", act_show, 14),
        page("m_edit", act_edit, 14), page("m_del", act_delete, 9), page("m_master", act_change_master, 10)]
GEN = [page("g_pass", gen_password, 14), page("g_phone", gen_phone, 18),
       page("g_login", gen_login, 12), page("g_card", gen_card, 12)]
FUNC = [("m_data", lambda v: menu(v, DATA, per_col=5)), ("m_gen", lambda v: menu(v, GEN))]
TOP = [("m_func", lambda v: menu(v, FUNC)), page("m_console", act_console, 12, mark=False),
       page("m_lang", pick_language, 9, mark=False)]


def main():
    load_theme()
    go_fullscreen()
    saved = saved_language()
    splash()
    if saved:
        st.lang = saved
    else:
        banner("Language  ·  Язык  ·  语言", 8, mark=False)
        pick_language()
    vault = login()
    st.active = time.monotonic()
    menu(vault, TOP, root=True)
    screen(1)
    info(t("goodbye"))


def cmd_data():
    """main.py --data: вывод записей в stdout (используется quantum_console)."""
    if not VAULT.exists():
        return
    try:
        v = Vault.open(getpass.getpass("Master password: "))
    except (WrongPassword, EOFError, KeyboardInterrupt):
        print("Wrong password.")
        return
    for name in sorted(v.entries):
        e = v.entries[name]
        print(f"{name}\t{e.get('username', '')}\t{e.get('url', '')}")


if __name__ == "__main__":
    if "--data" in sys.argv:
        cmd_data()
    else:
        try:
            main()
        except (KeyboardInterrupt, EOFError):
            print("\n" + t("bye"))
