"""Downloads planet longitudes for the test dates from NASA JPL Horizons (sends dates only)."""
import json, pathlib, urllib.parse, urllib.request
import swisseph as swe

HERE = pathlib.Path(__file__).parent
BODIES = {"Sun": "10", "Moon": "301", "Mercury": "199", "Venus": "299", "Mars": "499", "Jupiter": "599",
          "Saturn": "699", "Uranus": "799", "Neptune": "899", "Pluto": "999"}

cases = json.loads((HERE / "test_data.json").read_text())["sky_cases"]
jds = [swe.julday(y, m, d, h + mi / 60) for y, m, d, h, mi in (c["date"] for c in cases)]
out = {}
for name, code in BODIES.items():
    query = {"format": "text", "COMMAND": f"'{code}'", "OBJ_DATA": "NO", "MAKE_EPHEM": "YES",
             "EPHEM_TYPE": "OBSERVER", "CENTER": "'500@399'", "QUANTITIES": "'31'", "CSV_FORMAT": "YES",
             "TLIST": " ".join(f"'{j}'" for j in jds)}
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(query)
    text = urllib.request.urlopen(url, timeout=60).read().decode()
    rows = text.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()
    out[name] = [float(r.split(",")[3]) for r in rows]
    assert len(out[name]) == len(cases), name
(HERE / "nasa_reference.json").write_text(json.dumps(out, indent=1))
print("saved", len(out), "bodies x", len(cases), "dates")
