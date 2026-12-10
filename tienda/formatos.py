def formatear_clp(valor):
    """12990 -> $12.990"""
    try:
        return "$" + f"{int(valor):,}".replace(",", ".")
    except (TypeError, ValueError):
        return valor
