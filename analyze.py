#!/usr/bin/env python3
"""
Analyse croisée : Prix vs Occupation
Détecte les alertes pour les managers d'hôtels
Supporte plusieurs groupes d'hôtels
"""

import json
import sys
from datetime import datetime
from pathlib import Path

from config import HOTEL_GROUPS, get_prices_file, get_occupancy_file, get_analysis_file


def analyze_group(group_id: str):
    """Analyse un groupe d'hôtels."""
    if group_id not in HOTEL_GROUPS:
        print(f"❌ Groupe inconnu: {group_id}")
        print(f"   Groupes disponibles: {', '.join(HOTEL_GROUPS.keys())}")
        sys.exit(1)

    group = HOTEL_GROUPS[group_id]
    prices_file = get_prices_file(group_id)
    occupancy_file = get_occupancy_file(group_id)
    analysis_file = get_analysis_file(group_id)

    # Vérifier que les fichiers existent
    if not Path(prices_file).exists():
        print(f"❌ Fichier de prix non trouvé: {prices_file}")
        print(f"   Lancez d'abord: python3 scrape.py {group_id}")
        sys.exit(1)

    if not Path(occupancy_file).exists():
        print(f"❌ Fichier d'occupation non trouvé: {occupancy_file}")
        print(f"   Importez d'abord le prévisionnel PDF")
        sys.exit(1)

    # Charger les données
    with open(prices_file, "r") as f:
        prices_data = json.load(f)

    with open(occupancy_file, "r") as f:
        occupancy_data = json.load(f)

    CAPACITY = occupancy_data["capacity"]
    hotel_name = occupancy_data.get("hotel_name", group["name"])

    # Récupérer l'hôtel de référence et les concurrents
    ref_hotel = None
    competitors = []
    for hotel_id, hotel in prices_data["hotels"].items():
        if hotel.get("is_reference"):
            ref_hotel = hotel
        else:
            competitors.append(hotel)

    if not ref_hotel:
        print("❌ Aucun hôtel de référence trouvé dans les données")
        sys.exit(1)

    print("\n" + "="*70)
    print(f"  ANALYSE CROISÉE : PRIX vs OCCUPATION")
    print(f"  {hotel_name}")
    print("="*70)

    print(f"\nCapacité hôtel : {CAPACITY} chambres")
    print(f"\n{'Date':<12} {'Occup.':<10} {'Taux':<8} {'Prix':<8} {'Position':<12} {'ALERTE':<20}")
    print("-"*70)

    alerts = []
    all_analysis = []

    for date_str in sorted(ref_hotel["prices"].keys()):
        # Occupation
        rooms_booked = occupancy_data["occupancy"].get(date_str, 0)
        occupancy_rate = (rooms_booked / CAPACITY) * 100 if CAPACITY > 0 else 0

        # Prix
        ref_price = ref_hotel["prices"].get(date_str)
        if not ref_price:
            continue

        # Position tarifaire
        other_prices = [c["prices"].get(date_str) for c in competitors if c["prices"].get(date_str)]
        all_prices = [ref_price] + other_prices

        if ref_price == min(all_prices):
            position = "MOINS CHER"
            position_icon = "🟢"
        elif ref_price == max(all_prices):
            position = "PLUS CHER"
            position_icon = "🔴"
        else:
            position = "MILIEU"
            position_icon = "🟡"

        # Détection des alertes
        # RÈGLE : Alerte seulement si faible occupation ET on n'est PAS le moins cher
        alert = ""
        alert_level = 0

        if position == "MOINS CHER":
            if occupancy_rate < 15:
                alert = "📉 (moins cher)"
                alert_level = 0
        elif position == "PLUS CHER":
            if occupancy_rate < 30:
                alert = "⚠️ CRITIQUE"
                alert_level = 3
            elif occupancy_rate < 50:
                alert = "⚠️ SURVEILLER"
                alert_level = 2
        else:  # MILIEU
            if occupancy_rate < 20:
                alert = "⚠️ BAISSER PRIX"
                alert_level = 2
            elif occupancy_rate < 30:
                alert = "⚠️ SURVEILLER"
                alert_level = 1

        if occupancy_rate > 90:
            alert = "🔥 COMPLET"
            alert_level = 0

        # Formater la date
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        date_formatted = dt.strftime("%a %d/%m")

        print(f"{date_formatted:<12} {rooms_booked:>3}/{CAPACITY:<5} {occupancy_rate:>5.0f}%   {ref_price:>5.0f}€   {position_icon} {position:<10} {alert}")

        if alert_level >= 2:
            alerts.append({
                "date": date_str,
                "date_formatted": date_formatted,
                "rooms": rooms_booked,
                "occupancy": occupancy_rate,
                "price": ref_price,
                "position": position,
                "alert": alert,
                "level": alert_level
            })

        all_analysis.append({
            "date": date_str,
            "rooms_booked": rooms_booked,
            "occupancy_rate": round(occupancy_rate, 1),
            "price": ref_price,
            "position": position,
            "alert_level": alert_level
        })

    # Résumé des alertes
    print("\n" + "="*70)
    print("  ALERTES PRIORITAIRES")
    print("="*70)

    if alerts:
        for a in sorted(alerts, key=lambda x: -x["level"]):
            print(f"\n⚠️  {a['date_formatted']} : {a['alert']}")
            print(f"   → Occupation: {a['rooms']}/{CAPACITY} ({a['occupancy']:.0f}%)")
            print(f"   → Prix: {a['price']}€ ({a['position']})")
            print(f"   → RECOMMANDATION: Baisser le prix pour stimuler les réservations")
    else:
        print("\n✅ Aucune alerte critique détectée")

    # Sauvegarder l'analyse
    analysis_output = {
        "generated_at": datetime.now().isoformat(),
        "capacity": CAPACITY,
        "alerts": alerts,
        "daily_analysis": all_analysis
    }

    Path(analysis_file).parent.mkdir(parents=True, exist_ok=True)
    with open(analysis_file, "w") as f:
        json.dump(analysis_output, f, indent=2, ensure_ascii=False)

    print(f"\n✓ Analyse sauvegardée dans {analysis_file}")


if __name__ == "__main__":
    group = sys.argv[1] if len(sys.argv) > 1 else "velizy"
    analyze_group(group)
