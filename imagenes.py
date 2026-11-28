"""Ilustraciones de interfaz generadas con Pillow."""

try:
    from PIL import Image, ImageDraw, ImageTk
except ImportError:
    Image = None
    ImageDraw = None
    ImageTk = None


_ESCALA = 4
_CACHE_CABECERA: dict[tuple[int, int], object] = {}
_CACHE_LOGO: dict[int, object] = {}
_CACHE_ESTADO_VACIO: dict[tuple[int, int], object] = {}


def _lanczos():
    resampling = getattr(Image, "Resampling", None)
    return resampling.LANCZOS if resampling is not None else Image.LANCZOS


def _photo_image(imagen, tamano: tuple[int, int]):
    imagen_reducida = imagen.resize(tamano, _lanczos())
    return ImageTk.PhotoImage(imagen_reducida)


def degradado_cabecera(ancho: int, alto: int):
    if Image is None:
        return None

    ancho, alto = max(1, int(ancho)), max(1, int(alto))
    clave = (ancho, alto)
    if clave in _CACHE_CABECERA:
        return _CACHE_CABECERA[clave]

    factor = _ESCALA
    ancho_alto, alto_alto = ancho * factor, alto * factor
    inicio = (11, 95, 216)
    fin = (10, 79, 179)
    lienzo = Image.new("RGB", (ancho_alto, alto_alto))
    dibujo = ImageDraw.Draw(lienzo)
    divisor = max(1, ancho_alto - 1)
    for x in range(ancho_alto):
        proporcion = x / divisor
        color = tuple(round(a + (b - a) * proporcion) for a, b in zip(inicio, fin))
        dibujo.line((x, 0, x, alto_alto), fill=color)

    zona = min(520, ancho) * factor
    izquierda = ancho_alto - zona
    centro_x = ancho_alto - min(85, ancho) * factor
    centro_y = alto_alto // 2
    radio = min(112, max(12, zona // (2 * factor))) * factor

    decoracion = Image.new("RGBA", (ancho_alto, alto_alto), (0, 0, 0, 0))
    dibujo_decoracion = ImageDraw.Draw(decoracion)
    for radio_actual in (radio, round(radio * 0.72)):
        dibujo_decoracion.ellipse(
            (centro_x - radio_actual, centro_y - radio_actual,
             centro_x + radio_actual, centro_y + radio_actual),
            outline=(255, 255, 255, 36),
            width=2 * factor,
        )

    base_y = round(alto_alto * 0.56)
    amplitud = max(factor * 4, round(alto_alto * 0.31))
    forma = (
        (0.00, 0.00), (0.12, 0.00), (0.17, -0.10), (0.20, 0.12),
        (0.24, 0.00), (0.36, 0.00), (0.405, -0.95), (0.45, 0.78),
        (0.49, -0.28), (0.54, 0.00), (0.68, 0.00), (0.73, -0.16),
        (0.76, 0.14), (0.80, 0.00), (1.00, 0.00),
    )
    puntos = [
        (round(izquierda + x * zona), round(base_y + y * amplitud))
        for x, y in forma
    ]
    dibujo_decoracion.line(
        puntos, fill=(255, 255, 255, 97), width=2 * factor, joint="curve"
    )
    lienzo = Image.alpha_composite(lienzo.convert("RGBA"), decoracion).convert("RGB")
    foto = _photo_image(lienzo, (ancho, alto))
    _CACHE_CABECERA[clave] = foto
    return foto


def logo_cruz(tamano: int):
    if Image is None:
        return None

    tamano = max(1, int(tamano))
    if tamano in _CACHE_LOGO:
        return _CACHE_LOGO[tamano]

    factor = _ESCALA
    lado = tamano * factor
    imagen = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    dibujo = ImageDraw.Draw(imagen)
    margen = max(factor, round(tamano * 0.04) * factor)
    dibujo.rounded_rectangle(
        (margen, margen, lado - margen - 1, lado - margen - 1),
        radius=max(factor, round(tamano * 0.18) * factor),
        fill=(255, 255, 255, 255),
    )
    centro = lado // 2
    ancho_cruz = max(factor * 3, round(tamano * 0.25) * factor)
    largo_cruz = round(tamano * 0.60) * factor
    inicio = centro - largo_cruz // 2
    fin = centro + largo_cruz // 2
    dibujo.rounded_rectangle(
        (centro - ancho_cruz // 2, inicio, centro + ancho_cruz // 2, fin),
        radius=ancho_cruz // 5,
        fill=(11, 95, 216, 255),
    )
    dibujo.rounded_rectangle(
        (inicio, centro - ancho_cruz // 2, fin, centro + ancho_cruz // 2),
        radius=ancho_cruz // 5,
        fill=(11, 95, 216, 255),
    )
    foto = _photo_image(imagen, (tamano, tamano))
    _CACHE_LOGO[tamano] = foto
    return foto


def estado_vacio(alto: int = 300):
    if Image is None:
        return None

    alto = max(10, ((max(1, int(alto)) + 5) // 10) * 10)
    ancho = round(alto * 1.4)
    clave = (ancho, alto)
    if clave in _CACHE_ESTADO_VACIO:
        return _CACHE_ESTADO_VACIO[clave]

    factor = _ESCALA
    ancho_alto, alto_alto = ancho * factor, alto * factor
    escala = alto / 300

    def medida(valor):
        return max(1, round(valor * escala * factor))

    imagen = Image.new("RGBA", (ancho_alto, alto_alto), (255, 255, 255, 255))
    marca = Image.new("RGBA", (ancho_alto, alto_alto), (0, 0, 0, 0))
    dibujo_marca = ImageDraw.Draw(marca)

    diametro = max(
        1,
        min(medida(280), ancho_alto - medida(12), alto_alto - medida(12)),
    )
    centro_x, centro_y = ancho_alto // 2, alto_alto // 2
    radio = diametro // 2
    tinta_marca = (11, 95, 216, 17)
    dibujo_marca.ellipse(
        (centro_x - radio, centro_y - radio, centro_x + radio, centro_y + radio),
        outline=tinta_marca, width=medida(4),
    )
    ancho_cruz = max(medida(3), diametro // 12)
    largo_cruz = diametro // 3
    dibujo_marca.rounded_rectangle(
        (centro_x - ancho_cruz // 2, centro_y - largo_cruz // 2,
         centro_x + ancho_cruz // 2, centro_y + largo_cruz // 2),
        radius=medida(1), fill=tinta_marca,
    )
    dibujo_marca.rounded_rectangle(
        (centro_x - largo_cruz // 2, centro_y - ancho_cruz // 2,
         centro_x + largo_cruz // 2, centro_y + ancho_cruz // 2),
        radius=medida(1), fill=tinta_marca,
    )
    amplitud = diametro // 12
    puntos_marca = (
        (centro_x - radio * 3 // 4, centro_y + amplitud),
        (centro_x - radio // 2, centro_y + amplitud),
        (centro_x - radio // 3, centro_y),
        (centro_x - radio // 5, centro_y + amplitud * 2),
        (centro_x - radio // 10, centro_y - amplitud),
        (centro_x + radio // 10, centro_y + amplitud),
        (centro_x + radio // 4, centro_y),
        (centro_x + radio // 3, centro_y + amplitud),
        (centro_x + radio * 3 // 4, centro_y + amplitud),
    )
    dibujo_marca.line(
        puntos_marca, fill=tinta_marca, width=medida(3), joint="curve"
    )
    imagen = Image.alpha_composite(imagen, marca)

    ancho_portapapeles = min(medida(150), ancho_alto - medida(20))
    alto_portapapeles = min(medida(120), alto_alto - medida(20))
    izquierda = (ancho_alto - ancho_portapapeles) // 2
    arriba = (alto_alto - alto_portapapeles) // 2
    derecha = izquierda + ancho_portapapeles
    abajo = arriba + alto_portapapeles
    dibujo = ImageDraw.Draw(imagen)

    ancho_pestana = ancho_portapapeles // 3
    dibujo.rounded_rectangle(
        (centro_x - ancho_pestana // 2, arriba - medida(6),
         centro_x + ancho_pestana // 2, arriba + medida(18)),
        radius=medida(5), fill="#E0ECFF", outline="#0B5FD8", width=medida(2),
    )
    dibujo.rounded_rectangle(
        (izquierda, arriba, derecha, abajo),
        radius=medida(10), fill="#E0ECFF", outline="#0B5FD8", width=medida(2),
    )

    linea_y = arriba + alto_portapapeles * 3 // 5
    amplitud_pulso = alto_portapapeles // 5
    forma_portapapeles = (
        (izquierda + ancho_portapapeles // 8, linea_y),
        (izquierda + ancho_portapapeles // 3, linea_y),
        (izquierda + ancho_portapapeles * 2 // 5, linea_y - amplitud_pulso // 2),
        (izquierda + ancho_portapapeles * 9 // 20, linea_y + amplitud_pulso // 2),
        (izquierda + ancho_portapapeles // 2, linea_y - amplitud_pulso),
        (izquierda + ancho_portapapeles * 11 // 20, linea_y + amplitud_pulso),
        (izquierda + ancho_portapapeles * 3 // 5, linea_y),
        (derecha - ancho_portapapeles // 8, linea_y),
    )
    dibujo.line(
        forma_portapapeles, fill="#0B5FD8", width=medida(3), joint="curve"
    )

    foto = _photo_image(imagen.convert("RGB"), (ancho, alto))
    _CACHE_ESTADO_VACIO[clave] = foto
    return foto
