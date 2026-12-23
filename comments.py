"""Escritura de los comentarios manuales. Solo el administrador puede escribir."""
from auth import User, require_admin
from data.source import DataSource, now_iso

COLORES = ["Verde", "Amarillo", "Rojo", "Gris"]
MAX_CHARS = 1000


def save_section(source: DataSource, user: User, empresa: str, anio: int, mes: int, seccion: int, *,
                 mensajes=None, semaforos=None, lectura=None):
    """Reemplaza las filas de esa sección. mensajes: [str]; semaforos: [(color, texto)]; lectura: str."""
    require_admin(user)  # verificación en el servidor
    delete, new, ts = [], [], now_iso()
    base = (empresa, int(anio), int(mes), int(seccion))

    def check(t):
        t = (t or "").strip()
        if len(t) > MAX_CHARS:
            raise ValueError(f"Cada texto admite máximo {MAX_CHARS} caracteres.")
        return t

    if mensajes is not None and seccion == 1:
        delete.append(base + ("mensaje_clave",))
        for i, t in enumerate([check(x) for x in mensajes if (x or "").strip()], 1):
            new.append([empresa, int(anio), int(mes), seccion, "mensaje_clave", i, "", t, user.email, ts])
    if semaforos is not None:
        delete.append(base + ("semaforo",))
        items = [(c, check(t)) for c, t in semaforos if (t or "").strip()]
        for i, (c, t) in enumerate(items, 1):
            if c not in COLORES:
                raise ValueError("Color de semáforo no válido.")
            new.append([empresa, int(anio), int(mes), seccion, "semaforo", i, c, t, user.email, ts])
    if lectura is not None and 2 <= seccion <= 8:
        delete.append(base + ("lectura",))
        if check(lectura):
            new.append([empresa, int(anio), int(mes), seccion, "lectura", 1, "", check(lectura), user.email, ts])
    source.replace_comments(delete, new)
