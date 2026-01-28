import { NextResponse } from 'next/server'
import { Resend } from 'resend'
import pricesData from '../../data/prices-velizy.json'

// Lazy initialization to avoid build-time errors
let resend: Resend | null = null
function getResend() {
  if (!resend) {
    resend = new Resend(process.env.RESEND_API_KEY)
  }
  return resend
}

const DASHBOARD_URL = process.env.VERCEL_URL
  ? `https://${process.env.VERCEL_URL}`
  : 'https://hotel-comparator-velizy.vercel.app'

type PriceData = {
  last_update: string
  is_test_data: boolean
  hotels: {
    [key: string]: {
      name: string
      short_name: string
      url_slug: string
      is_reference: boolean
      color: string
      breakfast_included: boolean
      breakfast_supplement: number
      prices: { [date: string]: number }
    }
  }
}

function getPositionColor(refPrice: number | null, otherPrices: (number | null)[]): string {
  if (!refPrice) return '#F3F4F6'

  const validPrices = otherPrices.filter((p): p is number => p !== null)
  if (validPrices.length === 0) return '#F3F4F6'

  const allPrices = [refPrice, ...validPrices]
  const minPrice = Math.min(...allPrices)
  const maxPrice = Math.max(...allPrices)

  if (refPrice === minPrice) return '#D1FAE5'
  if (refPrice === maxPrice) return '#FEE2E2'
  return '#FEF3C7'
}

function generateCalendarEmail(data: PriceData): string {
  const refHotel = Object.values(data.hotels).find((h) => h.is_reference)!
  const competitors = Object.values(data.hotels).filter((h) => !h.is_reference)

  const allDates = Object.keys(refHotel.prices).sort()

  // Calculate stats
  let daysCheapest = 0
  let daysExpensive = 0
  let totalRef = 0
  let count = 0

  for (const date of allDates) {
    const refPrice = refHotel.prices[date]
    if (!refPrice) continue

    totalRef += refPrice
    count++

    const otherPrices = competitors.map((c) => c.prices[date]).filter((p) => p)
    if (otherPrices.length > 0) {
      const allP = [refPrice, ...otherPrices]
      if (refPrice === Math.min(...allP)) daysCheapest++
      else if (refPrice === Math.max(...allP)) daysExpensive++
    }
  }

  const avgPrice = count > 0 ? totalRef / count : 0

  // Generate calendar
  const firstDate = new Date(allDates[0])
  const lastDate = new Date(allDates[allDates.length - 1])
  const weekday = firstDate.getDay() === 0 ? 6 : firstDate.getDay() - 1

  let calendarRows = ''
  let rowCells = ''
  let cellCount = 0

  // Empty cells
  for (let i = 0; i < weekday; i++) {
    rowCells +=
      '<td style="width:14.28%;padding:5px;vertical-align:top;background:#F8FAFC;border:1px solid #E5E7EB;"></td>'
    cellCount++
  }

  const currentDate = new Date(firstDate)
  while (currentDate <= lastDate) {
    const dateStr = currentDate.toISOString().split('T')[0]
    const refPrice = refHotel.prices[dateStr]

    const otherPrices: (number | null)[] = []
    let competitorInfo = ''

    for (const comp of competitors) {
      const cp = comp.prices[dateStr]
      otherPrices.push(cp)

      if (cp && refPrice) {
        const diff = cp - refPrice
        const sign = diff > 0 ? '+' : ''
        const color = diff > 0 ? '#059669' : diff < 0 ? '#DC2626' : '#6B7280'
        competitorInfo += `<div style="font-size:9px;color:${color};">${comp.short_name}: ${sign}${diff}€</div>`
      }
    }

    const bgColor = refPrice ? getPositionColor(refPrice, otherPrices) : '#F8FAFC'

    const cellContent = refPrice
      ? `
        <div style="font-weight:700;font-size:14px;color:#1F2937;">${currentDate.getDate()}</div>
        <div style="font-weight:700;font-size:13px;color:#3B82F6;margin:3px 0;">${refPrice}€</div>
        ${competitorInfo}
      `
      : `
        <div style="font-weight:700;font-size:14px;color:#9CA3AF;">${currentDate.getDate()}</div>
        <div style="font-size:10px;color:#9CA3AF;">N/A</div>
      `

    rowCells += `
      <td style="width:14.28%;padding:6px;vertical-align:top;background:${bgColor};border:1px solid #E5E7EB;min-height:80px;">
        ${cellContent}
      </td>
    `
    cellCount++

    if (cellCount === 7) {
      calendarRows += `<tr>${rowCells}</tr>`
      rowCells = ''
      cellCount = 0
    }

    currentDate.setDate(currentDate.getDate() + 1)
  }

  // Fill remaining
  if (cellCount > 0) {
    while (cellCount < 7) {
      rowCells +=
        '<td style="width:14.28%;padding:5px;vertical-align:top;background:#F8FAFC;border:1px solid #E5E7EB;"></td>'
      cellCount++
    }
    calendarRows += `<tr>${rowCells}</tr>`
  }

  const now = new Date()
  const dateStr = now.toLocaleDateString('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })

  return `<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin:0;padding:0;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f5f5f5;">
    <div style="max-width:800px;margin:0 auto;padding:20px;">
        <div style="background:linear-gradient(135deg,#3B82F6 0%,#1D4ED8 100%);color:white;padding:25px;border-radius:16px 16px 0 0;text-align:center;">
            <h1 style="margin:0 0 8px 0;font-size:22px;">📊 Comparateur Prix Hôtels - Vélizy</h1>
            <p style="margin:0;opacity:0.9;font-size:13px;">Ibis Styles Vélizy-Villacoublay vs Concurrents</p>
            <p style="margin:8px 0 0 0;font-size:11px;opacity:0.8;">Petit-déjeuner inclus • ${dateStr}</p>
        </div>

        <div style="background:white;padding:15px;border-bottom:1px solid #E5E7EB;">
            <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                    <td width="33%" style="padding:8px;text-align:center;">
                        <div style="background:#D1FAE5;border-radius:10px;padding:12px;">
                            <div style="font-size:24px;font-weight:700;color:#059669;">${daysCheapest}</div>
                            <div style="font-size:11px;color:#065F46;">jours moins cher</div>
                        </div>
                    </td>
                    <td width="33%" style="padding:8px;text-align:center;">
                        <div style="background:#FEE2E2;border-radius:10px;padding:12px;">
                            <div style="font-size:24px;font-weight:700;color:#DC2626;">${daysExpensive}</div>
                            <div style="font-size:11px;color:#991B1B;">jours plus cher</div>
                        </div>
                    </td>
                    <td width="33%" style="padding:8px;text-align:center;">
                        <div style="background:#F3F4F6;border-radius:10px;padding:12px;">
                            <div style="font-size:24px;font-weight:700;color:#1F2937;">${Math.round(avgPrice)}€</div>
                            <div style="font-size:11px;color:#6B7280;">prix moyen</div>
                        </div>
                    </td>
                </tr>
            </table>
        </div>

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

        <div style="background:white;padding:15px;overflow-x:auto;">
            <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;table-layout:fixed;">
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
                    ${calendarRows}
                </tbody>
            </table>
        </div>

        <div style="background:#1F2937;padding:20px;border-radius:0 0 16px 16px;text-align:center;">
            <a href="${DASHBOARD_URL}" style="display:inline-block;background:#3B82F6;color:white;padding:12px 25px;border-radius:8px;text-decoration:none;font-weight:600;font-size:13px;">
                Voir le dashboard interactif →
            </a>
            <p style="margin:12px 0 0 0;color:#9CA3AF;font-size:11px;">
                HIE = Holiday Inn Express • Ibis M = Ibis Meudon (+24€ petit-déj)
            </p>
        </div>

        <div style="text-align:center;padding:15px;color:#9CA3AF;font-size:10px;">
            <p style="margin:0;">Rapport automatique quotidien à 9h • Comparateur Hôtels Vélizy</p>
        </div>
    </div>
</body>
</html>`
}

export async function GET(request: Request) {
  // Verify cron secret for security
  const authHeader = request.headers.get('authorization')
  if (authHeader !== `Bearer ${process.env.CRON_SECRET}`) {
    return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
  }

  try {
    const html = generateCalendarEmail(pricesData as PriceData)

    const now = new Date()
    const dateStr = now.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' })

    const { data, error } = await getResend().emails.send({
      from: 'Comparateur Hôtels <veille@comptoiria.com>',
      to: ['nicoguyon@gmail.com', 'dewavrinjb@hotmail.com'],
      subject: `📊 Prix Hôtels Vélizy - Calendrier - ${dateStr}`,
      html,
    })

    if (error) {
      return NextResponse.json({ error: error.message }, { status: 500 })
    }

    return NextResponse.json({ success: true, id: data?.id })
  } catch (error) {
    return NextResponse.json({ error: 'Failed to send email' }, { status: 500 })
  }
}

// Also allow POST for manual testing
export async function POST() {
  try {
    const html = generateCalendarEmail(pricesData as PriceData)

    const now = new Date()
    const dateStr = now.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' })

    const { data, error } = await getResend().emails.send({
      from: 'Comparateur Hôtels <veille@comptoiria.com>',
      to: ['nicoguyon@gmail.com', 'dewavrinjb@hotmail.com'],
      subject: `📊 Prix Hôtels Vélizy - Calendrier - ${dateStr}`,
      html,
    })

    if (error) {
      return NextResponse.json({ error: error.message }, { status: 500 })
    }

    return NextResponse.json({ success: true, id: data?.id })
  } catch (error) {
    return NextResponse.json({ error: 'Failed to send email' }, { status: 500 })
  }
}
