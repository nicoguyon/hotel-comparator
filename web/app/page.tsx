'use client'

import { useState, useCallback } from 'react'

// Import all data files
import pricesVelizy from './data/prices-velizy.json'
import occupancyVelizy from './data/occupancy-velizy.json'
import analysisVelizy from './data/analysis-velizy.json'
import pricesBussy from './data/prices-bussy.json'
import occupancyBussy from './data/occupancy-bussy.json'
import analysisBussy from './data/analysis-bussy.json'

type HotelData = {
  name: string
  short_name: string
  url_slug: string
  is_reference: boolean
  color: string
  breakfast_included: boolean
  breakfast_supplement: number
  prices: { [date: string]: number }
}

type PriceData = {
  last_update: string
  is_test_data: boolean
  hotels: { [key: string]: HotelData }
}

type OccupancyData = {
  hotel_name?: string
  capacity: number
  occupancy: { [date: string]: number }
}

type AnalysisData = {
  alerts: {
    date: string
    date_formatted: string
    rooms: number
    occupancy: number
    price: number
    position: string
    alert: string
    level: number
  }[]
}

type HotelGroup = {
  id: string
  name: string
  label: string
  prices: PriceData
  occupancy: OccupancyData
  analysis: AnalysisData
}

const HOTEL_GROUPS: Record<string, HotelGroup> = {
  velizy: {
    id: 'velizy',
    name: 'Ibis Styles Vélizy-Villacoublay',
    label: 'Vélizy-Villacoublay',
    prices: pricesVelizy as PriceData,
    occupancy: occupancyVelizy as OccupancyData,
    analysis: analysisVelizy as AnalysisData,
  },
  bussy: {
    id: 'bussy',
    name: 'Mercure Bussy Saint-Georges',
    label: 'Bussy Saint-Georges',
    prices: pricesBussy as PriceData,
    occupancy: occupancyBussy as OccupancyData,
    analysis: analysisBussy as AnalysisData,
  },
}

function getPositionColor(refPrice: number | null, otherPrices: (number | null)[]): string {
  if (!refPrice) return 'bg-gray-100'
  const validPrices = otherPrices.filter((p): p is number => p !== null)
  if (validPrices.length === 0) return 'bg-gray-100'
  const allPrices = [refPrice, ...validPrices]
  const minPrice = Math.min(...allPrices)
  const maxPrice = Math.max(...allPrices)
  if (refPrice === minPrice) return 'bg-green-100'
  if (refPrice === maxPrice) return 'bg-red-100'
  return 'bg-yellow-100'
}

function getOccupancyColor(rate: number): string {
  if (rate >= 80) return 'text-green-600'
  if (rate >= 50) return 'text-yellow-600'
  if (rate >= 30) return 'text-orange-500'
  return 'text-red-600'
}

function formatDate(isoDate: string): string {
  const date = new Date(isoDate)
  return date.toLocaleDateString('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function getBookingUrl(slug: string, checkin: string, checkout: string): string {
  return `https://www.booking.com/hotel/fr/${slug}.fr.html?checkin=${checkin}&checkout=${checkout}&group_adults=2&no_rooms=1&selected_currency=EUR`
}

export default function Dashboard() {
  const [selectedGroupId, setSelectedGroupId] = useState<string>('velizy')
  const [uploadStatus, setUploadStatus] = useState<string | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [isDragging, setIsDragging] = useState(false)

  const group = HOTEL_GROUPS[selectedGroupId]
  const data = group.prices
  const occupancy = group.occupancy
  const analysis = group.analysis

  const CAPACITY = occupancy.capacity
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
      const allPrices = [refPrice, ...otherPrices]
      if (refPrice === Math.min(...allPrices)) daysCheapest++
      else if (refPrice === Math.max(...allPrices)) daysExpensive++
    }
  }

  const avgPrice = count > 0 ? totalRef / count : 0

  // Generate calendar grid
  let calendarDays: (string | null)[] = []
  if (allDates.length > 0) {
    const firstDate = new Date(allDates[0])
    const lastDate = new Date(allDates[allDates.length - 1])
    const weekday = firstDate.getDay() === 0 ? 6 : firstDate.getDay() - 1

    for (let i = 0; i < weekday; i++) {
      calendarDays.push(null)
    }

    const currentDate = new Date(firstDate)
    while (currentDate <= lastDate) {
      calendarDays.push(currentDate.toISOString().split('T')[0])
      currentDate.setDate(currentDate.getDate() + 1)
    }

    while (calendarDays.length % 7 !== 0) {
      calendarDays.push(null)
    }
  }

  const criticalAlerts = analysis.alerts.filter((a) => a.level >= 2)

  // Upload handler
  const handleUpload = useCallback(
    async (file: File) => {
      if (!file.name.endsWith('.pdf')) {
        setUploadStatus('Erreur: Le fichier doit etre un PDF')
        return
      }

      setIsUploading(true)
      setUploadStatus('Upload en cours...')

      const formData = new FormData()
      formData.append('file', file)
      formData.append('groupId', selectedGroupId)

      try {
        const response = await fetch('/api/upload', {
          method: 'POST',
          body: formData,
        })

        const result = await response.json()

        if (response.ok) {
          setUploadStatus(`Succes! ${result.message}. Rechargez la page pour voir les nouvelles donnees.`)
        } else {
          setUploadStatus(`Erreur: ${result.error}`)
        }
      } catch (error) {
        setUploadStatus(`Erreur: ${String(error)}`)
      } finally {
        setIsUploading(false)
      }
    },
    [selectedGroupId]
  )

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault()
      setIsDragging(false)
      const file = e.dataTransfer.files[0]
      if (file) handleUpload(file)
    },
    [handleUpload]
  )

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0]
      if (file) handleUpload(file)
    },
    [handleUpload]
  )

  return (
    <div className="min-h-screen bg-gray-100 p-4 md:p-8">
      <div className="max-w-7xl mx-auto">
        {/* Hotel Selector */}
        <div className="mb-4 flex items-center gap-4">
          <label className="font-semibold text-gray-700">Etablissement :</label>
          <select
            value={selectedGroupId}
            onChange={(e) => setSelectedGroupId(e.target.value)}
            className="px-4 py-2 rounded-lg border border-gray-300 bg-white shadow-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-lg"
          >
            {Object.values(HOTEL_GROUPS).map((g) => (
              <option key={g.id} value={g.id}>
                {g.label}
              </option>
            ))}
          </select>
        </div>

        {/* Header */}
        <header className="bg-gradient-to-r from-blue-500 to-blue-700 text-white p-6 rounded-t-2xl">
          <h1 className="text-2xl md:text-3xl font-bold mb-2">Comparateur Prix & Occupation - {group.label}</h1>
          <p className="opacity-90">
            <strong>{group.name}</strong> • {CAPACITY} chambres
          </p>
          <p className="text-sm opacity-80 mt-1">Mis a jour le {formatDate(data.last_update)}</p>
        </header>

        {/* Alerts Banner */}
        {criticalAlerts.length > 0 && (
          <div className="bg-red-50 border-l-4 border-red-500 p-4">
            <div className="flex items-start">
              <span className="text-2xl mr-3">⚠️</span>
              <div>
                <p className="font-bold text-red-800">{criticalAlerts.length} ALERTE(S) CRITIQUE(S)</p>
                <ul className="mt-2 space-y-1 text-sm text-red-700">
                  {criticalAlerts.slice(0, 3).map((alert) => (
                    <li key={alert.date}>
                      <strong>{alert.date_formatted}</strong>: {alert.rooms}/{CAPACITY} chambres ({alert.occupancy.toFixed(0)}%) a {alert.price}€ - {alert.position}
                    </li>
                  ))}
                </ul>
                <p className="mt-2 text-xs text-red-600">→ Recommandation : Ajuster les prix pour stimuler les reservations</p>
              </div>
            </div>
          </div>
        )}

        {criticalAlerts.length === 0 && (
          <div className="bg-green-50 border-l-4 border-green-500 p-4">
            <div className="flex items-center">
              <span className="text-2xl mr-3">✅</span>
              <p className="font-bold text-green-800">Aucune alerte critique - Bon positionnement tarifaire !</p>
            </div>
          </div>
        )}

        {/* Stats */}
        <div className="bg-white p-4 grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-green-100 rounded-xl p-4 text-center">
            <div className="text-3xl font-bold text-green-600">{daysCheapest}</div>
            <div className="text-sm text-green-800">jours moins cher</div>
          </div>
          <div className="bg-red-100 rounded-xl p-4 text-center">
            <div className="text-3xl font-bold text-red-600">{daysExpensive}</div>
            <div className="text-sm text-red-800">jours plus cher</div>
          </div>
          <div className="bg-blue-100 rounded-xl p-4 text-center">
            <div className="text-3xl font-bold text-blue-600">{Math.round(avgPrice)}€</div>
            <div className="text-sm text-blue-800">prix moyen</div>
          </div>
          <div className="bg-purple-100 rounded-xl p-4 text-center">
            <div className="text-3xl font-bold text-purple-600">{criticalAlerts.length}</div>
            <div className="text-sm text-purple-800">alertes</div>
          </div>
        </div>

        {/* Legend */}
        <div className="bg-white p-4 border-b flex flex-wrap gap-4 text-sm">
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 bg-green-100 border border-green-500 rounded"></div>
            <span>Moins cher</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 bg-yellow-100 border border-yellow-500 rounded"></div>
            <span>Intermediaire</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 bg-red-100 border border-red-500 rounded"></div>
            <span>Plus cher</span>
          </div>
          <div className="border-l pl-4 flex items-center gap-2">
            <span className="font-semibold">Occupation:</span>
            <span className="text-green-600">🟢 &gt;80%</span>
            <span className="text-yellow-600">🟡 50-80%</span>
            <span className="text-orange-500">🟠 30-50%</span>
            <span className="text-red-600">🔴 &lt;30%</span>
          </div>
        </div>

        {/* Calendar */}
        <div className="bg-white rounded-b-2xl overflow-hidden shadow-lg">
          <div className="grid grid-cols-7 bg-gray-800 text-white text-center text-sm font-semibold">
            {['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'].map((day) => (
              <div key={day} className="p-3">
                {day}
              </div>
            ))}
          </div>

          <div className="grid grid-cols-7">
            {calendarDays.map((dateStr, index) => {
              if (!dateStr) {
                return <div key={index} className="min-h-[140px] bg-gray-50 border border-gray-200"></div>
              }

              const date = new Date(dateStr)
              const refPrice = refHotel.prices[dateStr]
              const otherPrices = competitors.map((c) => c.prices[dateStr])
              const colorClass = getPositionColor(refPrice, otherPrices)
              const nextDay = new Date(date)
              nextDay.setDate(nextDay.getDate() + 1)
              const checkoutStr = nextDay.toISOString().split('T')[0]

              const roomsBooked = occupancy.occupancy[dateStr] || 0
              const occupancyRate = (roomsBooked / CAPACITY) * 100
              const occupancyColorClass = getOccupancyColor(occupancyRate)
              const hasAlert = criticalAlerts.some((a) => a.date === dateStr)

              return (
                <div
                  key={dateStr}
                  className={`min-h-[140px] p-2 border border-gray-200 ${colorClass} hover:ring-2 hover:ring-blue-500 transition-all group relative ${hasAlert ? 'ring-2 ring-red-500' : ''}`}
                >
                  <div className="flex justify-between items-start">
                    <div className="font-bold text-lg">{date.getDate()}</div>
                    {hasAlert && <span className="text-red-500 text-lg">⚠️</span>}
                  </div>
                  <div className="text-xs text-gray-500 mb-1">{date.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit' })}</div>

                  {refPrice ? (
                    <>
                      <div className={`text-xs font-bold ${occupancyColorClass} mb-1`}>
                        {roomsBooked}/{CAPACITY} ch ({occupancyRate.toFixed(0)}%)
                      </div>
                      <div className="font-bold text-blue-600 text-sm">{refPrice}€</div>

                      {competitors.map((comp) => {
                        const compPrice = comp.prices[dateStr]
                        if (!compPrice) return null
                        const diff = compPrice - refPrice
                        const sign = diff > 0 ? '+' : ''
                        const diffColor = diff > 0 ? 'text-green-600' : diff < 0 ? 'text-red-600' : 'text-gray-600'
                        return (
                          <div key={comp.short_name} className="text-xs flex justify-between">
                            <span>{comp.short_name}:</span>
                            <span className={`font-semibold ${diffColor}`}>
                              {sign}
                              {diff}€
                            </span>
                          </div>
                        )
                      })}

                      <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 hidden group-hover:block bg-gray-900 text-white p-3 rounded-lg text-xs z-50 min-w-[220px] shadow-xl">
                        <div className="font-bold mb-2">{date.toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })}</div>

                        <div className={`mb-2 p-2 rounded ${occupancyRate < 30 ? 'bg-red-800' : occupancyRate < 50 ? 'bg-orange-800' : 'bg-green-800'}`}>
                          <div className="font-bold">
                            Occupation: {roomsBooked}/{CAPACITY}
                          </div>
                          <div className="text-lg font-bold">{occupancyRate.toFixed(0)}%</div>
                        </div>

                        <div className="space-y-1 mb-3">
                          <div className="flex justify-between">
                            <span>VOUS</span>
                            <strong>{refPrice}€</strong>
                          </div>
                          {competitors.map((comp) => (
                            <div key={comp.short_name} className="flex justify-between">
                              <span>{comp.short_name}</span>
                              <span>{comp.prices[dateStr] || 'N/A'}€</span>
                            </div>
                          ))}
                        </div>
                        <div className="border-t border-gray-700 pt-2 space-y-1">
                          <div className="font-semibold">Verifier sur Booking:</div>
                          <a href={getBookingUrl(refHotel.url_slug, dateStr, checkoutStr)} target="_blank" rel="noopener noreferrer" className="block text-blue-400 hover:underline">
                            {refHotel.short_name}
                          </a>
                          {competitors.map((comp) => (
                            <a key={comp.short_name} href={getBookingUrl(comp.url_slug, dateStr, checkoutStr)} target="_blank" rel="noopener noreferrer" className="block text-blue-400 hover:underline">
                              {comp.short_name}
                            </a>
                          ))}
                        </div>
                      </div>
                    </>
                  ) : (
                    <div className="text-gray-400">N/A</div>
                  )}
                </div>
              )
            })}
          </div>
        </div>

        {/* Upload Section */}
        <div className="mt-8 bg-white rounded-2xl p-6 shadow-lg">
          <h2 className="text-xl font-bold mb-4">📤 Importer le previsionnel d&apos;occupation</h2>
          <div
            onDragOver={(e) => {
              e.preventDefault()
              setIsDragging(true)
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            onClick={() => document.getElementById('file-input')?.click()}
            className={`border-2 border-dashed rounded-xl p-8 text-center transition-colors cursor-pointer ${
              isDragging ? 'border-blue-500 bg-blue-50' : 'border-gray-300 hover:border-blue-500'
            } ${isUploading ? 'opacity-50 pointer-events-none' : ''}`}
          >
            <input id="file-input" type="file" accept=".pdf" onChange={handleFileSelect} className="hidden" />
            <div className="text-4xl mb-3">{isUploading ? '⏳' : '📁'}</div>
            <p className="text-gray-600 mb-2">{isUploading ? 'Analyse en cours...' : 'Glissez-deposez votre fichier PDF ici'}</p>
            <p className="text-sm text-gray-400">ou cliquez pour selectionner</p>
            <p className="text-xs text-gray-400 mt-2">Format attendu: *_AnnualAvailability_*.pdf</p>
          </div>

          {uploadStatus && (
            <div className={`mt-4 p-3 rounded-lg ${uploadStatus.includes('Succes') ? 'bg-green-100 text-green-800' : uploadStatus.includes('Erreur') ? 'bg-red-100 text-red-800' : 'bg-blue-100 text-blue-800'}`}>
              {uploadStatus}
            </div>
          )}

          <p className="text-xs text-gray-500 mt-4">Le fichier sera analyse automatiquement pour mettre a jour les donnees d&apos;occupation.</p>
        </div>

        {/* Footer */}
        <div className="text-center text-gray-500 text-sm mt-6">
          {selectedGroupId === 'velizy' && <p>HIE = Holiday Inn Express • Ibis M = Ibis Meudon (+24€ petit-dej)</p>}
          {selectedGroupId === 'bussy' && <p>Paxton = Paxton Paris MLV • Novotel = Novotel Collegien</p>}
          <p className="mt-1">
            Comparateur Hotels {group.label} • Capacite: {CAPACITY} chambres
          </p>
        </div>
      </div>
    </div>
  )
}
