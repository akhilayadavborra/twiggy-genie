
import { useState } from 'react'
import LocationPicker from './LocationPicker'
import './Onboarding.css'

const DIETS = [
  { value: 'veg', label: 'Vegetarian', icon: '🥬' },
  { value: 'jain', label: 'Jain', icon: '🌱' },
  { value: 'eggetarian', label: 'Eggetarian', icon: '🥚' },
  { value: 'nonveg', label: 'Non-vegetarian', icon: '🍗' },
]

const ALLERGENS = [
  'Milk',
  'Peanuts',
  'Tree nuts',
  'Soy',
  'Wheat',
  'Gluten',
  'Eggs',
  'Fish',
  'Shellfish',
  'Sesame',
]

export default function Onboarding({ onComplete }) {
  const [diet, setDiet] = useState('veg')
  const [allergens, setAllergens] = useState([])
  const [city, setCity] = useState('Bengaluru')
  const [budget, setBudget] = useState('500')
  const [address, setAddress] = useState('')
  const [deliveryCoordinates, setDeliveryCoordinates] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  function toggleAllergen(allergen) {
    setAllergens((current) =>
      current.includes(allergen)
        ? current.filter((item) => item !== allergen)
        : [...current, allergen],
    )
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    if (!city.trim()) {
      setError('Please enter your city.')
      return
    }

    if (address.trim().length < 5) {
      setError('Please enter your delivery address.')
      return
    }

    if (!deliveryCoordinates) {
      setError(
        'Please select your delivery location using live location or the map.',
      )
      return
    }

    setLoading(true)

    try {
      await onComplete({
        diet,
        allergens,
        city: city.trim(),
        budget: budget ? Number(budget) : null,
        delivery_address: address.trim(),
        delivery_location: {
          address: address.trim(),
          latitude: deliveryCoordinates.latitude,
          longitude: deliveryCoordinates.longitude,
        },
      })
    } catch (err) {
      setError(err.message || 'Unable to create your profile.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="onboarding-page">
      <section className="onboarding-visual">
        <div className="onboarding-brand">
          <span className="brand-mark">✳</span>
          <span>Twiggy Genie</span>
        </div>

        <div className="onboarding-hero">
          <span className="hero-eyebrow">YOUR PERSONAL FOOD ASSISTANT</span>
          <h1>
            Good food.<br />
            Good choices.<br />
            <span>Made for you.</span>
          </h1>
          <p>
            Tell Genie what you love, what you avoid, and where you are.
            We'll help you discover food that fits.
          </p>
          <div className="food-decoration">
            <span>🥗</span>
            <span>🍜</span>
            <span>🥑</span>
            <span>🍱</span>
          </div>
        </div>

        <div className="onboarding-footer">
          Thoughtful food discovery, powered by AI.
        </div>
      </section>

      <section className="onboarding-form-panel">
        <form className="onboarding-form" onSubmit={handleSubmit}>
          <div className="form-heading">
            <span className="step-label">LET'S GET STARTED</span>
            <h2>Make it yours.</h2>
            <p>A few details help Genie find the right food for you.</p>
          </div>

          <div className="form-group">
            <label>What's your food preference?</label>
            <div className="diet-grid">
              {DIETS.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  className={`diet-option ${diet === item.value ? 'selected' : ''}`}
                  onClick={() => setDiet(item.value)}
                  aria-pressed={diet === item.value}
                >
                  <span>{item.icon}</span>
                  <span>{item.label}</span>
                  {diet === item.value && (
                    <span className="diet-check">✓</span>
                  )}
                </button>
              ))}
            </div>
          </div>

          <div className="form-group">
            <label>Any allergies we should know about?</label>
            <p className="field-hint">
              Select all that apply. You can leave this blank.
            </p>
            <div className="allergen-list">
              {ALLERGENS.map((item) => (
                <button
                  key={item}
                  type="button"
                  className={`allergen-chip ${allergens.includes(item) ? 'selected' : ''}`}
                  onClick={() => toggleAllergen(item)}
                  aria-pressed={allergens.includes(item)}
                >
                  {allergens.includes(item) ? '✓ ' : '+ '}
                  {item}
                </button>
              ))}
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="city">Your city</label>
              <input
                id="city"
                value={city}
                onChange={(event) => {
                  setCity(event.target.value)
                  setDeliveryCoordinates(null)
                }}
                placeholder="e.g. Bengaluru"
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="budget">Dish budget (₹)</label>
              <input
                id="budget"
                type="number"
                min="1"
                value={budget}
                onChange={(event) => setBudget(event.target.value)}
                placeholder="500"
              />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="delivery-address">Delivery address</label>
            <textarea
              id="delivery-address"
              value={address}
              onChange={(event) => setAddress(event.target.value)}
              placeholder="Flat / house number, street, locality, landmark and PIN code"
              rows={3}
              required
              minLength={5}
              maxLength={300}
            />
            <p className="field-hint">
              You can enter your address manually, even if it doesn't appear
              in map search.
            </p>
          </div>

          <div className="form-group">
            <label>Select your delivery location</label>
            <p className="field-hint">
              Use live location or tap and drag the pin to your exact delivery
              point.
            </p>

            <LocationPicker
              city={city}
              address={address}
              onAddressChange={setAddress}
              onLocationChange={setDeliveryCoordinates}
            />
          </div>

          {error && (
            <div className="form-error" role="alert">
              {error}
            </div>
          )}

          <button
            className="onboarding-submit"
            type="submit"
            disabled={loading}
          >
            {loading ? 'Creating your profile...' : 'Meet your Genie'}
            {!loading && <span>→</span>}
          </button>

          <p className="form-note">
            Your preferences help filter food options. Always review dish
            ingredients and allergy information before ordering.
          </p>
        </form>
      </section>
    </main>
  )
}
