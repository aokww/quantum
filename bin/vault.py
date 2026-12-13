"""Хранилище: шифрование, файл на диске, генерация паролей, 2FA-ключи."""
import base64, hashlib, hmac, json, os, re, secrets, shutil, string, urllib.parse
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # папка с quantum.bat; код лежит в ROOT/bin
VAULT = Path(os.environ.get("PM_VAULT") or ROOT / "vault.dat")
SYMBOLS = "!@#$%^&*()-_=+"
POOLS = {"l": string.ascii_lowercase, "u": string.ascii_uppercase, "d": string.digits, "s": SYMBOLS}


class WrongPassword(Exception):
    pass


def derive_keys(password, salt):
    k = hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64 * 2**20, dklen=64)
    return k[:32], k[32:]


def xor_stream(key, nonce, data):
    n, base = len(data), hmac.new(key, nonce, "sha256")

    def block(i):
        h = base.copy()
        h.update(i.to_bytes(8, "big"))
        return h.digest()

    stream = b"".join(block(i) for i in range(n // 32 + 1))[:n]
    return (int.from_bytes(data, "big") ^ int.from_bytes(stream, "big")).to_bytes(n, "big")


def tag(mac_key, salt, nonce, ct):
    return hmac.new(mac_key, salt + nonce + ct, "sha256").digest()


def unseal(blob, enc_key, mac_key):
    if len(blob) < 64:
        raise WrongPassword
    salt, nonce, mac, ct = blob[:16], blob[16:32], blob[32:64], blob[64:]
    if not hmac.compare_digest(mac, tag(mac_key, salt, nonce, ct)):
        raise WrongPassword
    return json.loads(xor_stream(enc_key, nonce, ct))


class Vault:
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
        keys = derive_keys(password, blob[:16])
        return cls(unseal(blob, *keys), keys, blob[:16])

    def save(self):
        nonce = os.urandom(16)
        ct = xor_stream(self.keys[0], nonce, json.dumps(self.entries, ensure_ascii=False).encode())
        tmp = VAULT.with_suffix(".tmp")
        with open(tmp, "wb") as f:
            f.write(self.salt + nonce + tag(self.keys[1], self.salt, nonce, ct) + ct)
            f.flush()
            os.fsync(f.fileno())
        if VAULT.exists():
            shutil.copy2(VAULT, VAULT.with_suffix(".bak"))
        os.replace(tmp, VAULT)

    def change_master(self, password):
        self.salt = os.urandom(16)
        self.keys = derive_keys(password, self.salt)
        self.save()

    def check_master(self, password):
        return hmac.compare_digest(derive_keys(password, self.salt)[1], self.keys[1])

    def find(self, query):
        q = query.lower()
        return [n for n in self.entries if n.lower() == q] or [n for n in self.entries if q in n.lower()]

    def search(self, query):
        q = query.lower()
        return sorted(n for n, e in self.entries.items() if q in (n + e.get("username", "") + e.get("url", "")).lower())


def stamp():
    return datetime.now().isoformat(timespec="seconds")


def make_password(n=20, classes="luds"):
    """Пароль длины n (1..256); из каждого выбранного класса (l/u/d/s) минимум по символу."""
    pools = [POOLS[c] for c in dict.fromkeys(classes) if c in POOLS] or [string.ascii_letters, string.digits]
    n, rng, pool = max(1, min(256, n)), secrets.SystemRandom(), "".join(pools)
    chars = [secrets.choice(p) for p in rng.sample(pools, min(n, len(pools)))]
    chars += [secrets.choice(pool) for _ in range(n - len(chars))]
    rng.shuffle(chars)
    return "".join(chars)


def rate(pw):
    kinds = sum(any(map(f, pw)) for f in (str.islower, str.isupper, str.isdigit, lambda c: not c.isalnum()))
    if len(pw) >= 14 and kinds >= 3:
        return "strong"
    return "medium" if len(pw) >= 10 and kinds >= 2 else "weak"


def totp_secret(text):
    """Нормализует 2FA-ключ (или otpauth://-ссылку); None, если ключ некорректен."""
    text = text.strip()
    if text.lower().startswith("otpauth://"):
        text = urllib.parse.parse_qs(urllib.parse.urlparse(text).query).get("secret", [""])[0]
    key = re.sub(r"[\s-]", "", text).upper()
    try:
        base64.b32decode(key + "=" * (-len(key) % 8))
    except ValueError:
        return None
    return key or None
