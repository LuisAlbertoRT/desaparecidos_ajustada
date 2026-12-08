import contextlib
from difflib import SequenceMatcher
import io
import itertools
import re
import unittest
import unicodedata

import pandas as pd

from src.motor_refinado import _tokens_nombre_coincidentes, motor_match_refinado


def _conteo_original(nombre_a, nombre_b):
    def tokens(nombre):
        texto = unicodedata.normalize("NFKD", str(nombre))
        texto = "".join(c for c in texto if not unicodedata.combining(c))
        texto = re.sub(r"[^A-Z\s]", " ", texto.upper())
        particulas = {"DE", "DEL", "LA", "LAS", "LOS", "Y", "MC", "VAN", "DA", "DI", "SAN"}
        return [w for w in texto.split() if len(w) >= 2 and w not in particulas]

    restantes = tokens(nombre_b)
    n = 0
    for w in tokens(nombre_a):
        mejor_i, mejor_r = -1, 0.0
        for i, x in enumerate(restantes):
            ratio = 1.0 if w == x else SequenceMatcher(None, w, x).ratio()
            if ratio > mejor_r:
                mejor_i, mejor_r = i, ratio
        if mejor_r >= 0.85:
            n += 1
            restantes.pop(mejor_i)
    return n


class MotorRefinadoTests(unittest.TestCase):
    def test_comparacion_de_tokens_conserva_la_logica_original(self):
        nombres = [
            "", "José de la Cruz", "JOSE CRUZ", "MA GUADALUPE",
            "MARIA GUADALUPE", "VASQUEZ VAZQUEZ", "VAZQUEZ VASQUEZ",
            "ANA ANA LOPEZ", "ANNA LOPEZ", "A 123", "GONZALEZ",
            "GONZALES", "ALBERTO RUIZ", "BRUNO ORTIZ", "ﬀ GARCÍA", None,
        ]
        for a, b in itertools.product(nombres, repeat=2):
            with self.subTest(a=a, b=b):
                self.assertEqual(
                    _tokens_nombre_coincidentes({"nombre": a}, {"nombre": b}),
                    _conteo_original(a, b),
                )

    def test_progreso_en_seleccion_no_cambia_resultados(self):
        banci = pd.DataFrame({
            "ntra_ci": ["1234", "5678"],
            "nombre_completo": ["ANA LOPEZ RUIZ", "ALBERTO RUIZ"],
            "fecha_nacimiento": ["1980-01-01", "1980-01-01"],
        })
        rnpdno = pd.DataFrame({
            "expediente": ["1234", "9999"],
            "fub": ["F1", "F2"],
            "nombre_completo": ["ANA LOPEZ RUIZ", "BRUNO ORTIZ"],
            "fechanacimiento": ["1980-01-01", "1980-01-01"],
        })
        with contextlib.redirect_stdout(io.StringIO()):
            esperado = motor_match_refinado(banci, rnpdno)
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            resultado = motor_match_refinado(banci, rnpdno, mostrar_progreso=True)

        pd.testing.assert_frame_equal(resultado, esperado)
        self.assertIn("[Refinado] Seleccionando resultados", salida.getvalue())
        self.assertIn("2/2  completado", salida.getvalue())


if __name__ == "__main__":
    unittest.main()
