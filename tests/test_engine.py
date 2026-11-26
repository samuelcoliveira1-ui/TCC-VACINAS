import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from core.engine import procura_vacina


class EngineTests(unittest.TestCase):
    def test_busca_vacina_covid(self):
        resultado = procura_vacina("covid")
        self.assertIn("covid-19", resultado.lower())


if __name__ == "__main__":
    unittest.main()
