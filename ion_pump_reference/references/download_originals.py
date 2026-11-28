"""Download original Agilent PDFs for local reference. Python 3, standard library only."""
from pathlib import Path
from urllib.request import Request, urlopen
from hashlib import sha256
import sys

FILES = {
    "VacIon_Plus_40_55_75_G_2016.pdf": "https://www.agilent.com/cs/library/usermanuals/public/VacIon_Pumps_40_55_75_Manual.pdf",
    "VacIon_Plus_20_J_2025.pdf": "https://www.agilent.com/cs/library/usermanuals/public/VacIon%20Plus%2020%20pump.pdf",
    "4UHV_Ion_Pump_Controller_H_2026.pdf": "https://www.agilent.com/cs/library/usermanuals/public/4UHV%20Ion%20Pump%20Controller.pdf",
    "4UHV_Technical_Overview_5991-8141EN.pdf": "https://www.agilent.com/cs/library/technicaloverviews/public/5991-8141EN.pdf",
}

def main():
    destination = Path(__file__).resolve().parent / "originals"
    destination.mkdir(parents=True, exist_ok=True)
    failed = False
    for name, url in FILES.items():
        try:
            request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(request, timeout=90) as response:
                data = response.read()
            if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-4096:]:
                raise ValueError("Response is not a complete-looking PDF")
            path = destination / name
            temp = path.with_suffix(".pdf.part")
            temp.write_bytes(data)
            temp.replace(path)
            print(f"OK {name} | {len(data)} bytes | SHA256 {sha256(data).hexdigest()}")
        except Exception as exc:
            failed = True
            print(f"FAILED {name}: {exc}", file=sys.stderr)
    return int(failed)

if __name__ == "__main__":
    sys.exit(main())
