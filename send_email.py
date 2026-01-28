#!/usr/bin/env python3
"""
Envoie un email avec le rapport de prix hôtels - VUE CALENDRIER
"""

import json
import resend
from datetime import datetime, timedelta

# Configuration Resend
RESEND_API_KEY = "re_BZve29U7_Gz3Uw9Z2ALiBoRTetaBnxzu6"
resend.api_key = RESEND_API_KEY

# Configuration email
FROM_EMAIL = "Comparateur Hôtels <veille@comptoiria.com>"
TO_EMAILS = ["nicoguyon@gmail.com", "dewavrinjb@hotmail.com"]
DASHBOARD_URL = "https://hotel-comparator-velizy.vercel.app"


def load_prices():
    """Charge les prix depuis le fichier JSON."""
    with open("data/prices.json", "r", encoding="utf-8") as f:
        return json.load(f)


def get_position_color(ref_price, other_prices):
    """Détermine la couleur selon la position tarifaire."""
    if not other_prices or ref_price is None:
        return "#F3F4F6"  # Gris neutre

    valid_prices = [p for p in other_prices if p is not None]
    if not valid_prices:
        return "#F3F4F6"

    all_prices = [ref_price] + valid_prices
    min_price = min(all_prices)
    max_price = max(all_prices)

    if ref_price == min_price:
        return "#D1FAE5"  # Vert - moins cher
    elif ref_price == max_price:
        return "#FEE2E2"  # Rouge - plus cher
    else:
        return "#FEF3C7"  # Jaune - milieu


def generate_calendar_email(prices_data):
    """Génère le HTML de l'email avec vue calendrier."""

    hotels = prices_data.get("hotels", {})

    # Identifier l'hôtel de référence et les concurrents
    ref_hotel = None
    competitors = {}

    for hotel_id, hotel_data in hotels.items():
        if hotel_data.get("is_reference"):
            ref_hotel = hotel_data
        else:
            competitors[hotel_id] = hotel_data

    if not ref_hotel:
        return "<p>Erreur: données non disponibles</p>"

    # Récupérer les dates triées
    all_dates = sorted(ref_hotel["prices"].keys())
    if not all_dates:
        return "<p>Aucune donnée</p>"

    # Calculer les stats
    days_cheapest = 0
    days_expensive = 0
    total_ref = 0
    count = 0

    for date in all_dates:
        ref_price = ref_hotel["prices"].get(date)
        if ref_price is None:
            continue

        total_ref += ref_price
        count += 1

        other_prices = [c["prices"].get(date) for c in competitors.values() if c["prices"].get(date)]
        if other_prices:
            all_p = [ref_price] + other_prices
            if ref_price == min(all_p):
                days_cheapest += 1
            elif ref_price == max(all_p):
                days_expensive += 1

    avg_price = total_ref / count if count > 0 else 0

    # Générer la grille calendrier
    first_date = datetime.strptime(all_dates[0], "%Y-%m-%d")
    last_date = datetime.strptime(all_dates[-1], "%Y-%m-%d")

    # Trouver le premier lundi
    weekday = first_date.weekday()

    # Construire les cellules du calendrier
    calendar_rows = ""
    current_date = first_date
    row_cells = ""
    cell_count = 0

    # Ajouter les cellules vides pour aligner
    for _ in range(weekday):
        row_cells += '<td style="width:14.28%;padding:5px;vertical-align:top;background:#F8FAFC;border:1px solid #E5E7EB;"></td>'
        cell_count += 1

    while current_date <= last_date:
        date_str = current_date.strftime("%Y-%m-%d")
        ref_price = ref_hotel["prices"].get(date_str)

        # Collecter les prix concurrents
        other_prices = []
        competitor_info = ""

        for cid, cdata in competitors.items():
            cp = cdata["prices"].get(date_str)
            other_prices.append(cp)

            if cp and ref_price:
                diff = cp - ref_price
                sign = "+" if diff > 0 else ""
                color = "#059669" if diff > 0 else "#DC2626" if diff < 0 else "#6B7280"
                competitor_info += f'<div style="font-size:9px;color:{color};">{cdata["short_name"]}: {sign}{diff:.0f}€</div>'

        # Couleur de fond
        bg_color = get_position_color(ref_price, [p for p in other_prices if p]) if ref_price else "#F8FAFC"

        # Contenu de la cellule
        if ref_price:
            cell_content = f'''
                <div style="font-weight:700;font-size:14px;color:#1F2937;">{current_date.day}</div>
                <div style="font-weight:700;font-size:13px;color:#3B82F6;margin:3px 0;">{ref_price:.0f}€</div>
                {competitor_info}
            '''
        else:
            cell_content = f'''
                <div style="font-weight:700;font-size:14px;color:#9CA3AF;">{current_date.day}</div>
                <div style="font-size:10px;color:#9CA3AF;">N/A</div>
            '''

        row_cells += f'''
            <td style="width:14.28%;padding:6px;vertical-align:top;background:{bg_color};border:1px solid #E5E7EB;min-height:80px;">
                {cell_content}
            </td>
        '''
        cell_count += 1

        # Nouvelle ligne si on est dimanche
        if cell_count == 7:
            calendar_rows += f'<tr>{row_cells}</tr>'
            row_cells = ""
            cell_count = 0

        current_date += timedelta(days=1)

    # Compléter la dernière ligne si nécessaire
    if cell_count > 0:
        while cell_count < 7:
            row_cells += '<td style="width:14.28%;padding:5px;vertical-align:top;background:#F8FAFC;border:1px solid #E5E7EB;"></td>'
            cell_count += 1
        calendar_rows += f'<tr>{row_cells}</tr>'

    # Construire l'email complet
    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin:0;padding:0;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f5f5f5;">
    <div style="max-width:800px;margin:0 auto;padding:20px;">

        <!-- Header -->
        <div style="background:linear-gradient(135deg,#3B82F6 0%,#1D4ED8 100%);color:white;padding:25px;border-radius:16px 16px 0 0;text-align:center;">
            <h1 style="margin:0 0 8px 0;font-size:22px;">📊 Comparateur Prix Hôtels - Vélizy</h1>
            <p style="margin:0;opacity:0.9;font-size:13px;">Ibis Styles Vélizy-Villacoublay vs Concurrents</p>
            <p style="margin:8px 0 0 0;font-size:11px;opacity:0.8;">Petit-déjeuner inclus • Mis à jour le {datetime.now().strftime("%d/%m/%Y à %H:%M")}</p>
        </div>

        <!-- Stats Cards -->
        <div style="background:white;padding:15px;border-bottom:1px solid #E5E7EB;">
            <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                    <td width="33%" style="padding:8px;text-align:center;">
                        <div style="background:#D1FAE5;border-radius:10px;padding:12px;">
                            <div style="font-size:24px;font-weight:700;color:#059669;">{days_cheapest}</div>
                            <div style="font-size:11px;color:#065F46;">jours moins cher</div>
                        </div>
                    </td>
                    <td width="33%" style="padding:8px;text-align:center;">
                        <div style="background:#FEE2E2;border-radius:10px;padding:12px;">
                            <div style="font-size:24px;font-weight:700;color:#DC2626;">{days_expensive}</div>
                            <div style="font-size:11px;color:#991B1B;">jours plus cher</div>
                        </div>
                    </td>
                    <td width="33%" style="padding:8px;text-align:center;">
                        <div style="background:#F3F4F6;border-radius:10px;padding:12px;">
                            <div style="font-size:24px;font-weight:700;color:#1F2937;">{avg_price:.0f}€</div>
                            <div style="font-size:11px;color:#6B7280;">prix moyen</div>
                        </div>
                    </td>
                </tr>
            </table>
        </div>

        <!-- Légende -->
        <div style="background:white;padding:12px 15px;border-bottom:1px solid #E5E7EB;">
            <table cellpadding="0" cellspacing="0" style="font-size:11px;">
                <tr>
                    <td style="padding-right:15px;">
                        <span style="display:inline-block;width:12px;height:12px;background:#D1FAE5;border:1px solid #10B981;border-radius:3px;vertical-align:middle;"></span>
                        <span style="color:#666;vertical-align:middle;margin-left:4px;">Moins cher</span>
                    </td>
                    <td style="padding-right:15px;">
                        <span style="display:inline-block;width:12px;height:12px;background:#FEF3C7;border:1px solid #F59E0B;border-radius:3px;vertical-align:middle;"></span>
                        <span style="color:#666;vertical-align:middle;margin-left:4px;">Intermédiaire</span>
                    </td>
                    <td style="padding-right:15px;">
                        <span style="display:inline-block;width:12px;height:12px;background:#FEE2E2;border:1px solid #EF4444;border-radius:3px;vertical-align:middle;"></span>
                        <span style="color:#666;vertical-align:middle;margin-left:4px;">Plus cher</span>
                    </td>
                    <td>
                        <span style="color:#3B82F6;font-weight:600;">XX€</span>
                        <span style="color:#666;margin-left:4px;">= Votre prix</span>
                    </td>
                </tr>
            </table>
        </div>

        <!-- Calendrier -->
        <div style="background:white;padding:15px;overflow-x:auto;">
            <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;table-layout:fixed;">
                <!-- En-têtes jours -->
                <thead>
                    <tr>
                        <th style="width:14.28%;padding:10px 5px;text-align:center;background:#1F2937;color:white;font-size:11px;font-weight:600;">LUN</th>
                        <th style="width:14.28%;padding:10px 5px;text-align:center;background:#1F2937;color:white;font-size:11px;font-weight:600;">MAR</th>
                        <th style="width:14.28%;padding:10px 5px;text-align:center;background:#1F2937;color:white;font-size:11px;font-weight:600;">MER</th>
                        <th style="width:14.28%;padding:10px 5px;text-align:center;background:#1F2937;color:white;font-size:11px;font-weight:600;">JEU</th>
                        <th style="width:14.28%;padding:10px 5px;text-align:center;background:#1F2937;color:white;font-size:11px;font-weight:600;">VEN</th>
                        <th style="width:14.28%;padding:10px 5px;text-align:center;background:#374151;color:white;font-size:11px;font-weight:600;">SAM</th>
                        <th style="width:14.28%;padding:10px 5px;text-align:center;background:#374151;color:white;font-size:11px;font-weight:600;">DIM</th>
                    </tr>
                </thead>
                <tbody>
                    {calendar_rows}
                </tbody>
            </table>
        </div>

        <!-- Footer avec CTA -->
        <div style="background:#1F2937;padding:20px;border-radius:0 0 16px 16px;text-align:center;">
            <a href="{DASHBOARD_URL}" style="display:inline-block;background:#3B82F6;color:white;padding:12px 25px;border-radius:8px;text-decoration:none;font-weight:600;font-size:13px;">
                Voir le dashboard interactif →
            </a>
            <p style="margin:12px 0 0 0;color:#9CA3AF;font-size:11px;">
                HIE = Holiday Inn Express • Ibis M = Ibis Meudon (+24€ petit-déj)
            </p>
        </div>

        <!-- Footer info -->
        <div style="text-align:center;padding:15px;color:#9CA3AF;font-size:10px;">
            <p style="margin:0;">Rapport automatique • Comparateur Hôtels Vélizy</p>
        </div>

    </div>
</body>
</html>'''

    return html


def send_email():
    """Envoie l'email via Resend."""
    print("📧 Génération de l'email calendrier...")

    # Charger les données
    prices_data = load_prices()

    # Générer le HTML
    html_content = generate_calendar_email(prices_data)

    # Envoyer l'email
    print(f"📤 Envoi à {TO_EMAILS}...")

    try:
        response = resend.Emails.send({
            "from": FROM_EMAIL,
            "to": TO_EMAILS,
            "subject": f"📊 Prix Hôtels Vélizy - Vue Calendrier - {datetime.now().strftime('%d/%m/%Y')}",
            "html": html_content
        })

        print(f"✅ Email envoyé avec succès!")
        print(f"   ID: {response.get('id', 'N/A')}")
        return True

    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False


if __name__ == "__main__":
    send_email()
