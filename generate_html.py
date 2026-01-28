#!/usr/bin/env python3
"""
Génère le dashboard HTML avec vue calendrier des prix
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from calendar import monthrange

from config import HOTELS, PRICES_FILE, DASHBOARD_FILE, get_booking_url


def load_prices(filename: str) -> dict:
    """Charge les prix depuis le fichier JSON."""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Erreur: Fichier {filename} non trouvé. Lancez d'abord scrape.py")
        return None


def get_position_color(ref_price: float, other_prices: list[float]) -> str:
    """
    Détermine la couleur selon le positionnement de votre prix.

    Args:
        ref_price: Votre prix (référence)
        other_prices: Prix des concurrents

    Returns:
        Classe CSS pour la couleur
    """
    if not other_prices or ref_price is None:
        return "neutral"

    valid_prices = [p for p in other_prices if p is not None]
    if not valid_prices:
        return "neutral"

    all_prices = [ref_price] + valid_prices
    min_price = min(all_prices)
    max_price = max(all_prices)

    if ref_price == min_price:
        return "good"  # Vert - vous êtes le moins cher
    elif ref_price == max_price:
        return "bad"  # Rouge - vous êtes le plus cher
    else:
        return "medium"  # Jaune - vous êtes au milieu


def generate_data_warning(prices_data: dict) -> str:
    """Génère un bandeau d'avertissement selon le type de données."""
    is_test = prices_data.get('is_test_data', False)

    if is_test:
        return '''<div class="data-warning">
            <span style="font-size:20px">⚠️</span>
            <span><strong>DONNÉES DE TEST</strong> - Ces prix sont fictifs. Lancez <code>./run.sh</code> pour récupérer les vrais prix.</span>
        </div>'''
    else:
        return '''<div class="data-warning real">
            <span style="font-size:20px">✓</span>
            <span><strong>DONNÉES RÉELLES</strong> - Cliquez sur "Vérifier" dans chaque case pour ouvrir Booking.com</span>
        </div>'''


def generate_calendar_html(prices_data: dict) -> str:
    """Génère le HTML du calendrier."""

    if not prices_data:
        return "<p>Aucune donnée disponible</p>"

    last_update = prices_data.get('last_update', 'Inconnue')
    hotels = prices_data.get('hotels', {})

    # Identifier l'hôtel de référence et les concurrents
    ref_hotel_id = None
    ref_hotel = None
    competitors = {}

    for hotel_id, hotel_data in hotels.items():
        if hotel_data.get('is_reference'):
            ref_hotel_id = hotel_id
            ref_hotel = hotel_data
        else:
            competitors[hotel_id] = hotel_data

    if not ref_hotel:
        return "<p>Erreur: Hôtel de référence non trouvé</p>"

    # Récupérer toutes les dates
    all_dates = sorted(ref_hotel['prices'].keys())
    if not all_dates:
        return "<p>Aucune date disponible</p>"

    # Calculer les statistiques
    stats = calculate_stats(ref_hotel, competitors, all_dates)

    # Générer le HTML
    html = f'''<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Comparateur Prix Hôtels - Vélizy</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f5f5;
            color: #333;
            padding: 20px;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}

        header {{
            background: linear-gradient(135deg, #3B82F6 0%, #1D4ED8 100%);
            color: white;
            padding: 30px;
            border-radius: 16px;
            margin-bottom: 30px;
            box-shadow: 0 4px 20px rgba(59, 130, 246, 0.3);
        }}

        header h1 {{
            font-size: 28px;
            margin-bottom: 10px;
        }}

        header p {{
            opacity: 0.9;
            font-size: 14px;
        }}

        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}

        .stat-card {{
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }}

        .stat-card.good {{ border-left: 4px solid #10B981; }}
        .stat-card.bad {{ border-left: 4px solid #EF4444; }}
        .stat-card.neutral {{ border-left: 4px solid #6B7280; }}

        .stat-card h3 {{
            font-size: 32px;
            margin-bottom: 5px;
        }}

        .stat-card p {{
            color: #666;
            font-size: 14px;
        }}

        .legend {{
            display: flex;
            gap: 20px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }}

        .legend-item {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 14px;
        }}

        .legend-color {{
            width: 20px;
            height: 20px;
            border-radius: 4px;
        }}

        .legend-color.good {{ background: #D1FAE5; border: 2px solid #10B981; }}
        .legend-color.medium {{ background: #FEF3C7; border: 2px solid #F59E0B; }}
        .legend-color.bad {{ background: #FEE2E2; border: 2px solid #EF4444; }}

        .calendar {{
            background: white;
            border-radius: 16px;
            overflow: hidden;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        }}

        .calendar-header {{
            display: grid;
            grid-template-columns: repeat(7, 1fr);
            background: #F8FAFC;
            border-bottom: 1px solid #E5E7EB;
        }}

        .calendar-header div {{
            padding: 15px;
            text-align: center;
            font-weight: 600;
            color: #64748B;
            font-size: 14px;
        }}

        .calendar-body {{
            display: grid;
            grid-template-columns: repeat(7, 1fr);
        }}

        .day {{
            min-height: 140px;
            padding: 10px;
            border-right: 1px solid #E5E7EB;
            border-bottom: 1px solid #E5E7EB;
            position: relative;
            transition: all 0.2s;
        }}

        .day:hover {{
            box-shadow: inset 0 0 0 2px #3B82F6;
            z-index: 10;
        }}

        .day.empty {{
            background: #F8FAFC;
        }}

        .day.good {{
            background: linear-gradient(135deg, #D1FAE5 0%, #A7F3D0 100%);
        }}

        .day.medium {{
            background: linear-gradient(135deg, #FEF3C7 0%, #FDE68A 100%);
        }}

        .day.bad {{
            background: linear-gradient(135deg, #FEE2E2 0%, #FECACA 100%);
        }}

        .day.neutral {{
            background: #F8FAFC;
        }}

        .day-number {{
            font-weight: 700;
            font-size: 18px;
            color: #1F2937;
            margin-bottom: 8px;
        }}

        .day-date {{
            font-size: 11px;
            color: #6B7280;
            margin-bottom: 10px;
        }}

        .price-ref {{
            font-weight: 700;
            font-size: 16px;
            color: #1F2937;
            margin-bottom: 6px;
        }}

        .price-competitor {{
            font-size: 12px;
            margin-bottom: 3px;
            display: flex;
            justify-content: space-between;
        }}

        .price-diff.positive {{
            color: #10B981;
            font-weight: 600;
        }}

        .price-diff.negative {{
            color: #EF4444;
            font-weight: 600;
        }}

        .tooltip {{
            display: none;
            position: absolute;
            bottom: 100%;
            left: 50%;
            transform: translateX(-50%);
            background: #1F2937;
            color: white;
            padding: 12px 16px;
            border-radius: 8px;
            font-size: 13px;
            z-index: 100;
            min-width: 200px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }}

        .day:hover .tooltip {{
            display: block;
        }}

        .tooltip::after {{
            content: '';
            position: absolute;
            top: 100%;
            left: 50%;
            transform: translateX(-50%);
            border: 8px solid transparent;
            border-top-color: #1F2937;
        }}

        .tooltip h4 {{
            margin-bottom: 8px;
            font-size: 14px;
        }}

        .tooltip-row {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 4px;
        }}

        .tooltip-links {{
            margin-top: 10px;
            padding-top: 10px;
            border-top: 1px solid #4B5563;
        }}

        .tooltip-links a {{
            display: block;
            color: #60A5FA;
            text-decoration: none;
            font-size: 11px;
            margin-bottom: 4px;
        }}

        .tooltip-links a:hover {{
            text-decoration: underline;
        }}

        .verify-link {{
            display: inline-block;
            font-size: 10px;
            color: #3B82F6;
            text-decoration: none;
            margin-top: 5px;
        }}

        .verify-link:hover {{
            text-decoration: underline;
        }}

        .data-warning {{
            background: #FEF3C7;
            border: 1px solid #F59E0B;
            border-radius: 8px;
            padding: 15px 20px;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }}

        .data-warning.real {{
            background: #D1FAE5;
            border-color: #10B981;
        }}

        .data-warning span {{
            font-size: 14px;
        }}

        @media print {{
            body {{
                padding: 0;
                background: white;
            }}

            .day {{
                min-height: 100px;
            }}

            header {{
                background: #3B82F6 !important;
                -webkit-print-color-adjust: exact;
                print-color-adjust: exact;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Comparateur Prix Hôtels - Vélizy</h1>
            <p>Référence : <strong>{ref_hotel['name']}</strong></p>
            <p>Dernière mise à jour : {format_date(last_update)}</p>
            <p style="margin-top:5px; font-size:12px; opacity:0.8;">Critères : Chambre standard, 2 adultes, 1 nuit, <strong>PETIT-DÉJEUNER INCLUS</strong></p>
        </header>

        {generate_data_warning(prices_data)}

        <div class="stats-grid">
            <div class="stat-card good">
                <h3>{stats['days_cheapest']}</h3>
                <p>Jours où vous êtes le moins cher</p>
            </div>
            <div class="stat-card bad">
                <h3>{stats['days_expensive']}</h3>
                <p>Jours où vous êtes le plus cher</p>
            </div>
            <div class="stat-card neutral">
                <h3>{stats['avg_price']:.0f}€</h3>
                <p>Prix moyen (votre hôtel)</p>
            </div>
            {generate_competitor_stats(competitors, stats)}
        </div>

        <div class="legend">
            <div class="legend-item">
                <div class="legend-color good"></div>
                <span>Vous êtes le moins cher</span>
            </div>
            <div class="legend-item">
                <div class="legend-color medium"></div>
                <span>Position intermédiaire</span>
            </div>
            <div class="legend-item">
                <div class="legend-color bad"></div>
                <span>Vous êtes le plus cher</span>
            </div>
        </div>

        {generate_calendar_grid(ref_hotel, competitors, all_dates, hotels)}
    </div>
</body>
</html>'''

    return html


def calculate_stats(ref_hotel: dict, competitors: dict, dates: list) -> dict:
    """Calcule les statistiques globales."""
    stats = {
        'days_cheapest': 0,
        'days_expensive': 0,
        'avg_price': 0,
        'competitor_diffs': {}
    }

    ref_prices = []
    competitor_sums = {cid: [] for cid in competitors.keys()}

    for date in dates:
        ref_price = ref_hotel['prices'].get(date)
        if ref_price is None:
            continue

        ref_prices.append(ref_price)

        other_prices = []
        for cid, cdata in competitors.items():
            cp = cdata['prices'].get(date)
            if cp:
                other_prices.append(cp)
                competitor_sums[cid].append(cp - ref_price)

        if other_prices:
            all_prices = [ref_price] + other_prices
            if ref_price == min(all_prices):
                stats['days_cheapest'] += 1
            elif ref_price == max(all_prices):
                stats['days_expensive'] += 1

    if ref_prices:
        stats['avg_price'] = sum(ref_prices) / len(ref_prices)

    for cid, diffs in competitor_sums.items():
        if diffs:
            stats['competitor_diffs'][cid] = sum(diffs) / len(diffs)

    return stats


def generate_competitor_stats(competitors: dict, stats: dict) -> str:
    """Génère les cartes de stats pour chaque concurrent."""
    html = ""
    for cid, cdata in competitors.items():
        diff = stats['competitor_diffs'].get(cid, 0)
        sign = "+" if diff > 0 else ""
        css_class = "good" if diff > 0 else "bad" if diff < 0 else "neutral"
        html += f'''
            <div class="stat-card {css_class}">
                <h3>{sign}{diff:.0f}€</h3>
                <p>Écart moyen vs {cdata['short_name']}</p>
            </div>'''
    return html


def generate_calendar_grid(ref_hotel: dict, competitors: dict, dates: list, all_hotels: dict = None) -> str:
    """Génère la grille calendrier."""
    if not dates:
        return ""

    # Parser la première et dernière date
    first_date = datetime.strptime(dates[0], "%Y-%m-%d")
    last_date = datetime.strptime(dates[-1], "%Y-%m-%d")

    # Récupérer les slugs pour les liens
    hotel_slugs = {}
    if all_hotels:
        for hid, hdata in all_hotels.items():
            hotel_slugs[hdata.get('short_name', hid)] = hdata.get('url_slug', '')

    html = '''<div class="calendar">
        <div class="calendar-header">
            <div>Lun</div>
            <div>Mar</div>
            <div>Mer</div>
            <div>Jeu</div>
            <div>Ven</div>
            <div>Sam</div>
            <div>Dim</div>
        </div>
        <div class="calendar-body">'''

    # Ajouter des cellules vides pour aligner sur le bon jour
    weekday = first_date.weekday()  # 0 = Lundi
    for _ in range(weekday):
        html += '<div class="day empty"></div>'

    # Générer chaque jour
    current_date = first_date
    while current_date <= last_date:
        date_str = current_date.strftime("%Y-%m-%d")
        ref_price = ref_hotel['prices'].get(date_str)

        # Collecter les prix concurrents
        other_prices = []
        competitor_data = []
        for cid, cdata in competitors.items():
            cp = cdata['prices'].get(date_str)
            if cp:
                other_prices.append(cp)
            competitor_data.append({
                'name': cdata['short_name'],
                'price': cp,
                'diff': (cp - ref_price) if (cp and ref_price) else None
            })

        # Déterminer la couleur
        if ref_price:
            color_class = get_position_color(ref_price, other_prices)
        else:
            color_class = "neutral"

        # Générer le HTML du jour
        html += f'''
            <div class="day {color_class}">
                <div class="day-number">{current_date.day}</div>
                <div class="day-date">{current_date.strftime("%d/%m")}</div>'''

        if ref_price:
            html += f'<div class="price-ref">VOUS: {ref_price:.0f}€</div>'

            for cd in competitor_data:
                if cd['diff'] is not None:
                    sign = "+" if cd['diff'] > 0 else ""
                    diff_class = "positive" if cd['diff'] > 0 else "negative"
                    html += f'''<div class="price-competitor">
                        <span>{cd['name']}:</span>
                        <span class="price-diff {diff_class}">{sign}{cd['diff']:.0f}€</span>
                    </div>'''
                else:
                    html += f'''<div class="price-competitor">
                        <span>{cd['name']}:</span>
                        <span>N/A</span>
                    </div>'''

            # Tooltip avec détails
            html += f'''
                <div class="tooltip">
                    <h4>{current_date.strftime("%A %d %B")}</h4>
                    <div class="tooltip-row">
                        <span>{ref_hotel['short_name']} (vous)</span>
                        <strong>{ref_price:.0f}€</strong>
                    </div>'''

            for cd in competitor_data:
                price_txt = f"{cd['price']:.0f}€" if cd['price'] else "N/A"
                html += f'''
                    <div class="tooltip-row">
                        <span>{cd['name']}</span>
                        <span>{price_txt}</span>
                    </div>'''

            # Ajouter les liens de vérification
            checkout_str = (current_date + timedelta(days=1)).strftime("%Y-%m-%d")
            html += '<div class="tooltip-links"><strong>Vérifier sur Booking :</strong>'

            # Lien pour l'hôtel de référence
            ref_slug = hotel_slugs.get(ref_hotel['short_name'], 'vol-de-nuit')
            ref_url = get_booking_url(ref_slug, date_str, checkout_str)
            html += f'<a href="{ref_url}" target="_blank">{ref_hotel["short_name"]}</a>'

            # Liens pour les concurrents
            for cd in competitor_data:
                comp_slug = hotel_slugs.get(cd['name'], '')
                if comp_slug:
                    comp_url = get_booking_url(comp_slug, date_str, checkout_str)
                    html += f'<a href="{comp_url}" target="_blank">{cd["name"]}</a>'

            html += '</div>'
            html += '</div>'
        else:
            html += '<div class="price-ref" style="color:#999">Pas de prix</div>'

        html += '</div>'

        current_date += timedelta(days=1)

    html += '''
        </div>
    </div>'''

    return html


def format_date(iso_date: str) -> str:
    """Formate une date ISO en français."""
    try:
        dt = datetime.fromisoformat(iso_date)
        return dt.strftime("%d/%m/%Y à %H:%M")
    except Exception:
        return iso_date


def main():
    """Point d'entrée principal."""
    print("\n" + "="*60)
    print("  GÉNÉRATION DU DASHBOARD")
    print("="*60)

    # Charger les données
    prices_data = load_prices(PRICES_FILE)
    if not prices_data:
        return

    # Générer le HTML
    html = generate_calendar_html(prices_data)

    # Sauvegarder
    with open(DASHBOARD_FILE, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"\n✓ Dashboard généré: {DASHBOARD_FILE}")
    print(f"  Ouvrez ce fichier dans votre navigateur pour voir les résultats.")


if __name__ == "__main__":
    main()
