import unittest

import pandas as pd

import config
from src.cleaning import clasificar_carpeta


class ClasificarCarpetaTests(unittest.TestCase):
    def test_elimina_espacios_para_validar_los_catalogos_por_entidad(self):
        folios = pd.Series([
            " CI - ABC - 12345 - 08 - 26 ",
            " NSJP/ABC/CI/AB 12/2024 ",
            "NSJP/ABC/CI/AB / 12/2024",
            "FGEP/CDI/ABC DEF/GHI JKL/123/2024",
            "C.I. FG-ABC/123/2024",
            None,
            " \t ",
        ])
        original = folios.copy()
        entidades = pd.Series([1, 6, 6, 21, 29, 1, 1])
        for modalidad in (3, 4, 5):
            with self.subTest(modalidad=modalidad):
                resultado = clasificar_carpeta(folios, entidades, modalidad=modalidad)
                self.assertEqual(resultado.tolist(), [True] * 5 + [False, False])
        pd.testing.assert_series_equal(folios, original)

    def test_colima_del_catalogo_original_acepta_folio_sin_espacios(self):
        for modalidad in (2, 4, 5):
            with self.subTest(modalidad=modalidad):
                resultado = clasificar_carpeta(
                    pd.Series(["NSJP/ABC/CI/AB 12/2024"]),
                    pd.Series([6]),
                    modalidad=modalidad,
                )
                self.assertTrue(resultado.iloc[0])

    def test_catalogo_2_no_contiene_espacios_en_los_patrones(self):
        for entidad, patron in config.CATALOGO_REGEX_CI_POR_ENTIDAD_2.items():
            with self.subTest(entidad=entidad):
                self.assertFalse(any(c.isspace() for c in patron))
                self.assertNotIn(r"\s", patron)

    def test_modalidad_1_conserva_separacion_de_palabras(self):
        resultado = clasificar_carpeta(
            pd.Series(["EXPEDIENTE CI 123", "EXPEDIENTE SIN CARPETA"]),
            modalidad=1,
        )
        self.assertEqual(resultado.tolist(), [True, False])

    def test_patron_federal_se_aplica_en_todas_las_entidades(self):
        folios = pd.Series([
            " FED/FEMDH/FEIDDF-VER/0000001/2099",
            "FED/FEMDH/FEIDDF-CDMX/0000002/2099",
            "FED/FEMDH/FEIDDF-CHIS/0000003/2099",
            "FED/FEMDH/FEIDDF-GRO/0000004/2099",
            "FED/FEMDH/FEIDDF-SON/0000005/2099",
        ])
        entidades = pd.Series([30, 23, 7, 12, 26])
        for modalidad in (2, 3, 4, 5):
            with self.subTest(modalidad=modalidad):
                resultado = clasificar_carpeta(folios, entidades, modalidad=modalidad)
                self.assertEqual(resultado.tolist(), [True] * 5)

    def test_federal_sin_entidad_y_rechaza_formatos_incompletos(self):
        folios = pd.Series([
            "FED/FEMDH/FEIDDF-VER/0000001/2099",
            "FED/FEMDH/FEIDDF-VER/000001/2099",
            "FED/FEMDH/FEIDDF-VER/0000001",
        ])
        entidades = pd.Series([None, None, None])
        for modalidad in (2, 3, 4, 5):
            with self.subTest(modalidad=modalidad):
                resultado = clasificar_carpeta(folios, entidades, modalidad=modalidad)
                self.assertEqual(resultado.tolist(), [True, False, False])

    def test_colapsa_espacios_repetidos_en_folio_de_ciudad_de_mexico(self):
        folio = "CI-E-FDMDFDBP/C/UI-1  C/D/02238/08-2026"
        resultado = clasificar_carpeta(
            pd.Series([folio]),
            pd.Series([9]),
            modalidad=4,
        )
        self.assertTrue(resultado.iloc[0])

    def test_modalidad_5_acepta_coincidencia_con_entidad_rnpdno(self):
        resultado = clasificar_carpeta(
            pd.Series(["CI-ABC-12345-08-26"]),
            pd.Series([1]),
            modalidad=5,
            cve_entidad_alternativa=pd.Series([9]),
        )
        self.assertTrue(resultado.iloc[0])

    def test_modalidad_5_acepta_coincidencia_con_estado_extraido(self):
        resultado = clasificar_carpeta(
            pd.Series(["CI-ABC-12345-08-26"]),
            pd.Series([9]),
            modalidad=5,
            cve_entidad_alternativa=pd.Series([1]),
        )
        self.assertTrue(resultado.iloc[0])

    def test_modalidad_5_rechaza_si_no_coincide_con_ninguna_entidad(self):
        resultado = clasificar_carpeta(
            pd.Series(["CI-ABC-12345-08-26"]),
            pd.Series([9]),
            modalidad=5,
            cve_entidad_alternativa=pd.Series([32]),
        )
        self.assertFalse(resultado.iloc[0])


if __name__ == "__main__":
    unittest.main()
