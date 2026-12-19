import os
import sys
import requests

LAT = float(os.getenv("LAT", "37.7333"))    # Riposto (CT) di default
LON = float(os.getenv("LON", "15.2000"))
CITTA = os.getenv("CITTA", "Riposto")
SOGLIA_PIOGGIA = int(os.getenv("SOGLIA_PIOGGIA", "60"))   # % probabilità
SOGLIA_VENTO = int(os.getenv("SOGLIA_VENTO", "30"))       # km/h raffiche
ORE = int(os.getenv("ORE", "12"))                         # finestra di controllo
NTFY_TOPIC = os.getenv("NTFY_TOPIC")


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

    avvisi = []
    if pioggia >= SOGLIA_PIOGGIA:
        avvisi.append(f"🌧️ Pioggia: fino al {pioggia:.0f}% di probabilità")
    if vento >= SOGLIA_VENTO:
        avvisi.append(f"💨 Vento: raffiche fino a {vento:.0f} km/h")

    if not avvisi:
        print(f"Nessun avviso (pioggia {pioggia}%, raffiche {vento} km/h)")
        return

    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data="\n".join(avvisi).encode("utf-8"),
        headers={"Title": f"Meteo {CITTA}: prossime {ORE} ore".encode("utf-8")},
        timeout=30,
    ).raise_for_status()
    print("Notifica inviata")


if __name__ == "__main__":
    main()
