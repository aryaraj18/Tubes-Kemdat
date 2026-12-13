"""
==========================================================================
 Alfonsus Betta A.R  --  pembantu SDV (dipakai juga oleh Anggota 2 untuk CTGAN)
==========================================================================
"""
import config as cfg


def sdv2():
    import sdv
    return int(sdv.__version__.split(".")[0]) >= 2


def latih(model, data):
    model.fit({cfg.DOMAIN: data} if sdv2() else data)
    return model


def sampel(model, n):
    s = model.sample(n)
    return s[cfg.DOMAIN] if isinstance(s, dict) else s


def simpan_model(model, nama):
    """Model generator = aset sensitif: simpan di folder model/ (zona asli), TIDAK PERNAH di bucket rilis / Git."""
    cfg.DIR_MODEL.mkdir(exist_ok=True)
    p = cfg.DIR_MODEL / f"{nama}.pkl"
    model.save(str(p))
    return p
