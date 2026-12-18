"""
Accuracy tests. Run from the project folder:
    .venv\\Scripts\\python.exe -m unittest discover tests -v
Expected values come from NASA JPL, hand calculations and rules re-written here independently.
"""
import datetime as dt
import json, math, pathlib, random, sys, unittest

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "backend"))

from fastapi.testclient import TestClient
from main import app
from astrology_engine import calculate_natal_chart, julian_day
from numerology_engine import generate_full_numerology_profile as profile

DATA = json.loads((HERE / "test_data.json").read_text())
NASA = json.loads((HERE / "nasa_reference.json").read_text())
client = TestClient(app)


def gap(a, b):
    return abs((a - b + 180) % 360 - 180)


def digits(n):
    return sum(map(int, str(n)))


def reduce(n, masters=True):
    while n > 9 and not (masters and n in (11, 22, 33)):
        n = digits(n)
    return n


def random_birthdays(count=500):
    rng = random.Random(7)
    start = dt.date(1940, 1, 1).toordinal()
    end = dt.date(2025, 12, 31).toordinal()
    return [dt.date.fromordinal(rng.randint(start, end)) for _ in range(count)]


class Sky(unittest.TestCase):
    def test_planets_match_nasa(self):
        for i, case in enumerate(DATA["sky_cases"]):
            chart = calculate_natal_chart(*case["date"], case["lat"], case["lon"])
            for body, values in NASA.items():
                with self.subTest(date=case["date"], body=body):
                    self.assertLess(gap(chart["planets"][body]["longitude"], values[i]), 0.05)

    def test_rising_sign_matches_spherical_formula(self):
        for case in DATA["sky_cases"]:
            y, m, d, h, mi = case["date"]
            jd = julian_day(y, m, d, h + mi / 60)
            t = (jd - 2451545.0) / 36525
            lst = math.radians((280.46061837 + 360.98564736629 * (jd - 2451545.0) + case["lon"]) % 360)
            eps = math.radians(23.4392911 - 0.0130042 * t)
            lat = math.radians(case["lat"])
            asc = math.degrees(math.atan2(math.cos(lst), -(math.sin(lst) * math.cos(eps) + math.tan(lat) * math.sin(eps)))) % 360
            chart = calculate_natal_chart(*case["date"], case["lat"], case["lon"])
            with self.subTest(date=case["date"]):
                self.assertLess(gap(chart["planets"]["Ascendant"]["longitude"], asc), 0.1)


class HandWorkedExamples(unittest.TestCase):
    def test_examples(self):
        for case in DATA["numerology_cases"]:
            y, m, d = case["date"]
            p = profile(case["name"], y, m, d, case["gender"])
            got = {"life_path": p["life_path"]["number"], "driver": p["loshu_grid"]["driver_number"],
                   "conductor": p["loshu_grid"]["conductor_number"], "kua": p["loshu_grid"]["kua_number"],
                   "pythagorean": p["pythagorean"]["expression"]["number"],
                   "chaldean_compound": p["chaldean"]["compound_number"]}
            for key, value in got.items():
                with self.subTest(person=case["name"], number=key):
                    self.assertEqual(value, case[key])


class ManyRandomBirthdays(unittest.TestCase):
    def check(self, got, expected):
        wrong = [(str(day), got(day), expected(day)) for day in random_birthdays() if got(day) != expected(day)]
        self.assertEqual(len(wrong), 0, f"{len(wrong)} of 500 wrong, e.g. (date, app, expected): {wrong[:3]}")

    def p(self, day, gender="male"):
        return profile("Test Person", day.year, day.month, day.day, gender)

    def test_life_path(self):
        self.check(lambda x: self.p(x)["life_path"]["number"],
                   lambda x: reduce(reduce(x.month) + reduce(x.day) + reduce(x.year)))

    def test_driver_and_conductor(self):
        self.check(lambda x: (self.p(x)["loshu_grid"]["driver_number"], self.p(x)["loshu_grid"]["conductor_number"]),
                   lambda x: (reduce(x.day, False), reduce(digits(x.day) + digits(x.month) + digits(x.year), False)))

    def test_kua_male(self):
        # Standard table: 11 minus the reduced sum of all four year digits
        self.check(lambda x: self.p(x)["loshu_grid"]["kua_number"],
                   lambda x: reduce(11 - reduce(digits(x.year), False), False))

    def test_kua_female(self):
        self.check(lambda x: self.p(x, "female")["loshu_grid"]["kua_number"],
                   lambda x: reduce(4 + reduce(digits(x.year), False), False))


class CurrentDate(unittest.TestCase):
    def test_personal_year_uses_this_year(self):
        self.assertEqual(profile("Test Person", 1990, 5, 15)["personal_year"]["target_year"], dt.date.today().year)


class BadInput(unittest.TestCase):
    def test_impossible_dates_are_rejected(self):
        body = {"full_name": "Test", "year": 2001, "month": 2, "day": 30}
        for url in ("/api/astrology/natal-chart", "/api/numerology/calculate", "/api/insights"):
            with self.subTest(url=url):
                self.assertGreaterEqual(client.post(url, json=body).status_code, 400)


class BadCompatibilityInput(unittest.TestCase):
    def test_impossible_partner_date_is_rejected(self):
        body = {"person1_name": "A", "person1_birth": "2001-02-30", "person2_name": "B", "person2_birth": "1990-05-15"}
        self.assertEqual(client.post("/api/compatibility", json=body).status_code, 422)


class PagesAndEndpoints(unittest.TestCase):
    def test_all_respond(self):
        body = {"full_name": "Test Person", "year": 1990, "month": 5, "day": 15}
        self.assertEqual(client.get("/").status_code, 200)
        for url in ("/api/astrology/natal-chart", "/api/numerology/calculate", "/api/career/predictions",
                    "/api/insights", "/api/report/pdf"):
            with self.subTest(url=url):
                self.assertEqual(client.post(url, json=body).status_code, 200)


if __name__ == "__main__":
    unittest.main()
