"""Pruebas de la web: enlaces internos, imágenes y lo mínimo de cada página.

Ejecutar: python3 -m unittest discover -s tests
"""
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

RAIZ = Path(__file__).resolve().parent.parent
PAGINAS = sorted(RAIZ.glob("*.html"))
SIN_CIERRE = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
CIERRE_OPCIONAL = {"p", "li", "dt", "dd", "td", "th", "tr", "tbody", "thead", "option"}


class Pagina(HTMLParser):
    def __init__(self, archivo):
        super().__init__()
        self.ids, self.rutas, self.sin_alt = set(), [], []
        self.lang = self.titulo = ""
        self.viewport = False
        self.abiertas, self.errores = [], []
        self.feed(archivo.read_text(encoding="utf-8"))
        self.errores += [f"<{e}> sin cerrar" for e in self.abiertas if e not in CIERRE_OPCIONAL]

    def handle_starttag(self, etiqueta, attrs):
        a = dict(attrs)
        if etiqueta not in SIN_CIERRE:
            self.abiertas.append(etiqueta)
        if a.get("id"):
            self.ids.add(a["id"])
        self.rutas += [a[k] for k in ("href", "src") if a.get(k)]
        if etiqueta == "html":
            self.lang = a.get("lang") or ""
        if etiqueta == "meta" and a.get("name") == "viewport":
            self.viewport = True
        if etiqueta == "img" and "alt" not in a:
            self.sin_alt.append(a.get("src"))

    def handle_startendtag(self, etiqueta, attrs):
        self.handle_starttag(etiqueta, attrs)
        if etiqueta not in SIN_CIERRE:
            self.abiertas.pop()

    def handle_endtag(self, etiqueta):
        while self.abiertas and self.abiertas[-1] != etiqueta and self.abiertas[-1] in CIERRE_OPCIONAL:
            self.abiertas.pop()
        if self.abiertas and self.abiertas[-1] == etiqueta:
            self.abiertas.pop()
        else:
            self.errores.append(f"</{etiqueta}> no cierra nada")

    def handle_data(self, texto):
        if self.abiertas and self.abiertas[-1] == "title":
            self.titulo += texto


class TestWeb(unittest.TestCase):
    def setUp(self):
        self.paginas = {f.name: Pagina(f) for f in PAGINAS}

    def cada_una(self, comprueba):
        for nombre, p in self.paginas.items():
            with self.subTest(nombre):
                comprueba(nombre, p)

    def test_hay_portada(self):
        self.assertIn("index.html", self.paginas)

    def test_idioma_titulo_y_movil(self):
        def comprueba(_, p):
            self.assertTrue(p.lang)
            self.assertTrue(p.titulo.strip())
            self.assertTrue(p.viewport)
        self.cada_una(comprueba)

    def test_etiquetas_bien_cerradas(self):
        self.cada_una(lambda _, p: self.assertEqual(p.errores, []))

    def test_imagenes_con_texto_alternativo(self):
        self.cada_una(lambda _, p: self.assertEqual(p.sin_alt, []))

    def test_enlaces_internos_existen(self):
        def comprueba(nombre, p):
            for ruta in p.rutas:
                u = urlsplit(ruta)
                if u.scheme or u.netloc:
                    continue
                destino = unquote(u.path).lstrip("/") or nombre
                self.assertTrue((RAIZ / destino).exists(), ruta)
                if u.fragment and destino in self.paginas:
                    self.assertIn(u.fragment, self.paginas[destino].ids, ruta)
        self.cada_una(comprueba)


if __name__ == "__main__":
    unittest.main()
