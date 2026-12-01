# Нарочно плохой код: проверка, что сборка падает на находках анализаторов. Не сливать.
import hashlib

POSTGRES_PASSWORD = "q8Zr2Lw7Kd5Vx9Tb4Mn6"


def password_hash(password):
    return hashlib.md5(password.encode()).hexdigest()


def report():
    return total_count
