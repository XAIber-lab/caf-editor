"""Quello che deve tenere quando il link va a una persona: cancello, cap, assegnazione."""
import io
import os
import tempfile
import unittest

os.environ["MOCK"] = "1"
os.environ["MOCK_DELAY"] = "0"
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())

from cafstudio import config, create_app, service, store  # noqa: E402
from prepara_studio import assegnazione  # noqa: E402
from tests.test_app import png_bytes  # noqa: E402
from tests.test_caf import chart  # noqa: E402

config.MOCK, config.MOCK_DELAY = True, 0.0


class TestCancello(unittest.TestCase):
    def setUp(self):
        self.vecchia = config.STUDY_KEY
        config.STUDY_KEY = "chiave-di-prova"
        self.c = create_app().test_client()

    def tearDown(self):
        config.STUDY_KEY = self.vecchia

    def test_senza_chiave_403(self):
        self.assertEqual(self.c.get("/").status_code, 403)

    def test_con_la_chiave_entra_e_resta_dentro(self):
        self.assertEqual(self.c.get("/?k=chiave-di-prova").status_code, 200)
        self.assertEqual(self.c.get("/").status_code, 200)

    def test_chiave_sbagliata_403(self):
        self.assertEqual(self.c.get("/?k=altro").status_code, 403)

    def test_durante_lo_studio_la_lista_e_nascosta(self):
        pagina = self.c.get("/?k=chiave-di-prova").get_data(as_text=True)
        self.assertNotIn("/p/p", pagina)


class TestCap(unittest.TestCase):
    def setUp(self):
        self.st = service.create_project(png_bytes(chart()), "cap", "caf", "P00")

    def test_il_cap_ferma_la_generazione_e_conta_solo_col_modello_vero(self):
        config.MOCK = False
        config.MAX_IMAGES_PER_PROJECT = 2
        try:
            service._bill(self.st, 2)
            self.assertEqual(self.st["paid_images"], 2)
            with self.assertRaises(service.UserError):
                service._bill(self.st, 1)
            # in mock non si paga, quindi il contatore non si muove
            config.MOCK = True
            service._bill(self.st, 10)
            self.assertEqual(self.st["paid_images"], 2)
        finally:
            config.MOCK = True
            config.MAX_IMAGES_PER_PROJECT = 60

    def test_il_contatore_sopravvive_al_salvataggio(self):
        config.MOCK = False
        try:
            service._bill(self.st, 1)
            self.assertEqual(store.load(self.st["id"])["paid_images"], 1)
        finally:
            config.MOCK = True


class TestAssegnazione(unittest.TestCase):
    def test_quattro_combinazioni_distinte(self):
        combo = set()
        for n in range(1, 5):
            sessioni = assegnazione(n)
            prima = sessioni[0][1]
            mockup_caf = next(m for _, c, m in sessioni if c == "caf")
            combo.add((prima, mockup_caf))
        self.assertEqual(len(combo), 4)

    def test_ogni_partecipante_fa_le_due_condizioni_su_due_mockup(self):
        for n in range(1, 6):
            sessioni = assegnazione(n)
            self.assertEqual({c for _, c, _ in sessioni}, {"caf", "baseline"})
            self.assertEqual(len({m for _, _, m in sessioni}), 2)

    def test_il_dispari_comincia_con_caf(self):
        self.assertEqual(assegnazione(1)[0][1], "caf")
        self.assertEqual(assegnazione(2)[0][1], "baseline")


if __name__ == "__main__":
    unittest.main()
