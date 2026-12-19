import json
import os
import sys
from pathlib import Path

import requests

LAT = float(os.getenv("LAT", "37.7333"))    # Riposto (CT) di default
LON = float(os.getenv("LON", "15.2000"))
CITTA = os.getenv("CITTA", "Riposto")
SOGLIA_PIOGGIA = int(os.getenv("SOGLIA_PIOGGIA", "60"))   # % probabilità
SOGLIA_VENTO = int(os.getenv("SOGLIA_VENTO", "40"))       # km/h raffiche
ORE = int(os.getenv("ORE", "12"))                         # finestra di controllo
NTFY_TOPIC = os.getenv("NTFY_TOPIC")
STATO = Path("stato.json")  # ultima situazione registrata


def leggi_stato():
    try:
        return json.loads(STATO.read_text())
    except (FileNotFoundError, ValueError):
        return {"pioggia": False, "vento": False}


def main():
    if not NTFY_TOPIC:
        sys.exit("Manca la variabile NTFY_TOPIC")

    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": LAT,
            "longitude": LON,
            "hourly": "precipitation_probability,wind_gusts_10m",
            "forecast_hours": ORE,
            "timezone": "auto",
        },
        timeout=30,
    )
    r.raise_for_status()
    hourly = r.json()["hourly"]

    pioggia = max(hourly["precipitation_probability"])
    vento = max(hourly["wind_gusts_10m"])

    ora = {"pioggia": pioggia >= SOGLIA_PIOGGIA, "vento": vento >= SOGLIA_VENTO}
    prima = leggi_stato()

    avvisi = []
    if ora["pioggia"]:
        avvisi.append(f"🌧️ Pioggia: fino al {pioggia:.0f}% di probabilità")
    if ora["vento"]:
        avvisi.append(f"💨 Vento: raffiche fino a {vento:.0f} km/h")

    # Notifica solo se compare un fenomeno che prima non c'era
    nuovo = (ora["pioggia"] and not prima["pioggia"]) or (
        ora["vento"] and not prima["vento"]
    )

    if nuovo:
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data="\n".join(avvisi).encode("utf-8"),
            headers={"Title": f"Meteo {CITTA}: prossime {ORE} ore".encode("utf-8")},
            timeout=30,
        ).raise_for_status()
        print("Notifica inviata")
    else:
        print(f"Nessun cambiamento (pioggia {pioggia}%, raffiche {vento} km/h)")

    STATO.write_text(json.dumps(ora))


if __name__ == "__main__":
    main()
