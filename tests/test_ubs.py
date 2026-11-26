import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_handler.handler_ubs import haversine, coordenadas_no_brasil, _converter_coordenada


class UBSLocationTests(unittest.TestCase):
    def test_haversine_known_distance(self):
        distancia = haversine(-23.5505, -46.6333, -22.9068, -43.1729)
        self.assertGreater(distancia, 350)
        self.assertLess(distancia, 370)

    def test_coordinates_accept_comma_decimal(self):
        self.assertAlmostEqual(_converter_coordenada("-43,9914089036"), -43.9914089036)

    def test_reject_coordinates_outside_brazil(self):
        self.assertFalse(coordenadas_no_brasil(40.7128, -74.0060))


if __name__ == "__main__":
    unittest.main()
