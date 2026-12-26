
import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import './LocationPicker.css'

const CITY_CENTERS = {
  Bengaluru: [12.9716, 77.5946],
  Bangalore: [12.9716, 77.5946],
  Hyderabad: [17.385, 78.4867],
  Chennai: [13.0827, 80.2707],
  Mumbai: [19.076, 72.8777],
  Delhi: [28.6139, 77.209],
  Kolkata: [22.5726, 88.3639],
  Pune: [18.5204, 73.8567],
  Srivilliputhur: [9.512, 77.633],
}

export default function LocationPicker({
  city = 'Bengaluru',
  address,
  onAddressChange,
  onLocationChange,
}) {
  const mapElement = useRef(null)
  const mapRef = useRef(null)
  const markerRef = useRef(null)
  const onLocationChangeRef = useRef(onLocationChange)

  const [latitude, setLatitude] = useState(null)
  const [longitude, setLongitude] = useState(null)
  const [search, setSearch] = useState('')
  const [results, setResults] = useState([])
  const [searching, setSearching] = useState(false)
  const [locating, setLocating] = useState(false)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState(false)

  useEffect(() => {
    onLocationChangeRef.current = onLocationChange
  }, [onLocationChange])

  function selectCoordinates(lat, lng, label = '') {
    const nextLat = Number(lat)
    const nextLng = Number(lng)

    if (
      !Number.isFinite(nextLat) ||
      !Number.isFinite(nextLng) ||
      nextLat < -90 ||
      nextLat > 90 ||
      nextLng < -180 ||
      nextLng > 180
    ) {
      setError('Please select a valid location on the map.')
      return
    }

    setLatitude(nextLat)
    setLongitude(nextLng)
    setSelected(true)
    setError('')

    if (markerRef.current && mapRef.current) {
      markerRef.current.setLatLng([nextLat, nextLng])
      mapRef.current.flyTo([nextLat, nextLng], 16)
    }

    onLocationChangeRef.current?.({
      latitude: nextLat,
      longitude: nextLng,
    })

    if (label && !address) {
      onAddressChange?.(label)
    }
  }

  useEffect(() => {
    if (!mapElement.current || mapRef.current) return

    const center = CITY_CENTERS[city] || [20.5937, 78.9629]

    const map = L.map(mapElement.current, {
      center,
      zoom: 12,
      scrollWheelZoom: true,
    })

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map)

    const marker = L.marker(center, {
      draggable: true,
    })
    marker.addTo(map)

    marker.on('dragend', () => {
      const position = marker.getLatLng()
      selectCoordinates(position.lat, position.lng)
    })

    map.on('click', (event) => {
      selectCoordinates(event.latlng.lat, event.latlng.lng)
    })

    mapRef.current = map
    markerRef.current = marker

    window.setTimeout(() => map.invalidateSize(), 150)

    return () => {
      map.remove()
      mapRef.current = null
      markerRef.current = null
    }
  }, [city])

  async function useMyLocation() {
    setError('')

    if (!navigator.geolocation) {
      setError('Your browser does not support location access.')
      return
    }

    setLocating(true)

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const lat = position.coords.latitude
        const lng = position.coords.longitude

        selectCoordinates(lat, lng)

        try {
          const params = new URLSearchParams({
            format: 'jsonv2',
            lat: String(lat),
            lon: String(lng),
          })

          const response = await fetch(
            `https://nominatim.openstreetmap.org/reverse?${params}`,
          )

          if (response.ok) {
            const data = await response.json()

            if (data.display_name) {
              onAddressChange?.(data.display_name)
            }
          }
        } catch {
          // Coordinates are still valid if reverse lookup fails.
        } finally {
          setLocating(false)
        }
      },
      (locationError) => {
        const messages = {
          1: 'Location permission was denied. Allow location access in your browser.',
          2: 'Your current location could not be determined. Try moving the map pin.',
          3: 'Location request timed out. Please try again.',
        }

        setError(
          messages[locationError.code] ||
            'Unable to access your current location.',
        )
        setLocating(false)
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 30000,
      },
    )
  }

  async function searchPlaces(event) {
    event.preventDefault()

    if (search.trim().length < 3) {
      setError('Enter at least three characters to search.')
      return
    }

    setSearching(true)
    setError('')
    setResults([])

    try {
      const params = new URLSearchParams({
        format: 'jsonv2',
        limit: '5',
        q: `${search.trim()}, ${city}, India`,
      })

      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?${params}`,
      )

      if (!response.ok) {
        throw new Error('Location search is temporarily unavailable.')
      }

      const data = await response.json()

      if (!data.length) {
        throw new Error(
          'No matching places found. You can still select your location directly on the map.',
        )
      }

      setResults(data)
    } catch (err) {
      setError(err.message || 'Unable to search for this location.')
    } finally {
      setSearching(false)
    }
  }

  function chooseResult(result) {
    const lat = Number(result.lat)
    const lng = Number(result.lon)

    selectCoordinates(lat, lng, result.display_name)
    setResults([])
    setSearch(result.display_name)
  }

  return (
    <section className="location-picker">
      <div className="location-picker-heading">
        <h3>Choose your delivery location</h3>
        <p>
          Use GPS, search for a place, or tap and drag the pin to
          your exact delivery point.
        </p>
      </div>

      <button
        type="button"
        className="location-current-button"
        onClick={useMyLocation}
        disabled={locating}
      >
        {locating ? 'Finding your location...' : '◎ Use my live location'}
      </button>

      <form className="location-search" onSubmit={searchPlaces}>
        <input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder={`Search a place in ${city}`}
          aria-label="Search for a place"
        />

        <button type="submit" disabled={searching}>
          {searching ? 'Searching...' : 'Search'}
        </button>
      </form>

      {results.length > 0 && (
        <div className="location-search-results">
          {results.map((result) => (
            <button
              type="button"
              key={result.place_id}
              onClick={() => chooseResult(result)}
            >
              <span>⌖</span>
              {result.display_name}
            </button>
          ))}
        </div>
      )}

      <div
        ref={mapElement}
        className="location-map"
        aria-label="Interactive delivery location map"
      />

      <p className="location-map-hint">
        Tap anywhere on the map or drag the marker to adjust your
        delivery point.
      </p>

      {selected && (
        <div className="location-coordinates">
          <span>✓ Location selected</span>
          <small>
            {latitude.toFixed(6)}, {longitude.toFixed(6)}
          </small>
        </div>
      )}

      {!selected && (
        <p className="location-selection-hint">
          Select a location before saving your address.
        </p>
      )}

      {error && (
        <p className="location-picker-error" role="alert">
          {error}
        </p>
      )}
    </section>
  )
}
