
import { useEffect, useState } from 'react'
import Onboarding from './Onboarding'
import RestaurantDiscovery from './RestaurantDiscovery'
import RestaurantMenu from './RestaurantMenu'
import CartPanel from './CartPanel'
import GenieChat from './GenieChat'
import Orders from './Orders'
import LocationPicker from './LocationPicker'
import './App.css'
import './WelcomeHero.css'
import {
  clearToken,
  createProfile,
  getProfile,
  getCart,
  updateDeliveryLocation,
} from './api'

function SparkleIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 2.5L14.2 9.8L21.5 12L14.2 14.2L12 21.5L9.8 14.2L2.5 12L9.8 9.8L12 2.5Z"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinejoin="round"
      />
      <path
        d="M19 2L19.8 4.2L22 5L19.8 5.8L19 8L18.2 5.8L16 5L18.2 4.2L19 2Z"
        fill="currentColor"
      />
    </svg>
  )
}

function CartIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M3 4H5L7.2 14.2C7.4 15.7 8.2 15.7 9.1 15.7H17.4C18.3 15.7 19.1 15.1 19.3 14.2L21 8H6"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="9.5" cy="19.5" r="1.4" fill="currentColor" />
      <circle cx="17" cy="19.5" r="1.4" fill="currentColor" />
    </svg>
  )
}

function HomeIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M3.5 10.5L12 3.5L20.5 10.5V20H14.5V14H9.5V20H3.5V10.5Z"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function ExploreIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle
        cx="10.8"
        cy="10.8"
        r="7.2"
        stroke="currentColor"
        strokeWidth="1.8"
      />
      <path
        d="M16.2 16.2L21 21"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  )
}

function App() {
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [selectedRestaurant, setSelectedRestaurant] = useState(null)
  const [activeView, setActiveView] = useState('home')
  const [previousBrowseView, setPreviousBrowseView] = useState('home')
  const [cartRefresh, setCartRefresh] = useState(0)
  const [cartCount, setCartCount] = useState(0)
  const [exploreRequest, setExploreRequest] = useState(0)

  const [showAddressEditor, setShowAddressEditor] = useState(false)
  const [deliveryCity, setDeliveryCity] = useState('')
  const [deliveryAddress, setDeliveryAddress] = useState('')
  const [deliveryCoordinates, setDeliveryCoordinates] = useState(null)
  const [savingAddress, setSavingAddress] = useState(false)
  const [addressError, setAddressError] = useState('')

  useEffect(() => {
    let active = true

    async function restoreSession() {
      try {
        const response = await getProfile()

        if (active) {
          setProfile(response.profile)
        }
      } catch {
        clearToken()
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    if (sessionStorage.getItem('twiggy_access_token')) {
      restoreSession()
    } else {
      setLoading(false)
    }

    return () => {
      active = false
    }
  }, [])

  async function handleOnboarding(profileData) {
    try {
      await createProfile({
        diet: profileData.diet,
        allergens: profileData.allergens,
        city: profileData.city,
        budget: profileData.budget,
        delivery_address: profileData.delivery_address,
      })

      await updateDeliveryLocation(profileData.delivery_location)

      const response = await getProfile()
      setProfile(response.profile)
    } catch (err) {
      clearToken()
      throw err
    }
  }

  function openAddressEditor() {
    if (showAddressEditor) {
      setShowAddressEditor(false)
      setDeliveryCoordinates(null)
      setAddressError('')
      return
    }

    setDeliveryCity(profile.city || '')
    setDeliveryAddress(profile.delivery_address || '')
    setDeliveryCoordinates(null)
    setAddressError('')
    setShowAddressEditor(true)
  }

  async function handleSaveAddress(event) {
    event.preventDefault()
    setAddressError('')

    const trimmedCity = deliveryCity.trim()
    const trimmedAddress = deliveryAddress.trim()

    if (trimmedCity.length < 2) {
      setAddressError('Please enter a valid city name.')
      return
    }

    if (trimmedAddress.length < 5) {
      setAddressError('Please enter an address with at least 5 characters.')
      return
    }

    if (!deliveryCoordinates) {
      setAddressError(
        'Please select your delivery location using live location or the map.',
      )
      return
    }

    setSavingAddress(true)

    try {
      await updateDeliveryLocation({
        city: trimmedCity,
        address: trimmedAddress,
        latitude: deliveryCoordinates.latitude,
        longitude: deliveryCoordinates.longitude,
      })

      const response = await getProfile()
      setProfile(response.profile)
      setShowAddressEditor(false)
      setDeliveryCoordinates(null)
    } catch (error) {
      setAddressError(
        error.message || 'Could not save your delivery location.',
      )
    } finally {
      setSavingAddress(false)
    }
  }

  function handleLogout() {
    clearToken()
    setProfile(null)
    setSelectedRestaurant(null)
    setActiveView('home')
    setShowAddressEditor(false)
    setDeliveryCoordinates(null)
  }

  async function refreshCartCount() {
    try {
      const response = await getCart()
      const items = response.cart?.items || []

      const totalQuantity = items.reduce(
        (total, item) => total + Number(item.quantity || 0),
        0,
      )

      setCartCount(totalQuantity)
    } catch {
      // Keep the current badge count if refresh fails.
    }
  }

  function handleCartUpdated() {
    setCartRefresh((current) => current + 1)
    refreshCartCount()
  }

  useEffect(() => {
    if (profile) {
      refreshCartCount()
    } else {
      setCartCount(0)
    }
  }, [profile])

  useEffect(() => {
    if (activeView !== 'explore') return

    const timer = window.setTimeout(() => {
      const searchInput = document.getElementById(
        'restaurant-search-input',
      )

      if (searchInput) {
        searchInput.scrollIntoView({
          behavior: 'smooth',
          block: 'center',
        })

        searchInput.focus({ preventScroll: true })
      }
    }, 180)

    return () => window.clearTimeout(timer)
  }, [activeView, exploreRequest])

  function openRestaurant(restaurant) {
    setPreviousBrowseView(activeView === 'explore' ? 'explore' : 'home')
    setSelectedRestaurant(restaurant)
    setActiveView('menu')
  }

  function closeRestaurant() {
    setSelectedRestaurant(null)
    setActiveView(previousBrowseView)
  }

  function navigate(view) {
    if (view !== 'menu') {
      setSelectedRestaurant(null)
    }

    setActiveView(view)

    if (view === 'explore') {
      setExploreRequest((current) => current + 1)
    }
  }

  if (loading) {
    return (
      <div className="app-loading">
        <span className="brand-mark">âœ³</span>
        <p>Getting the good stuff ready...</p>
      </div>
    )
  }

  if (!profile) {
    return <Onboarding onComplete={handleOnboarding} />
  }

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <button
          type="button"
          className="onboarding-brand"
          onClick={() => navigate('home')}
          aria-label="Twiggy home"
        >
          <span className="brand-mark">âœ³</span>
          <span>
            twiggy<span className="brand-period">.</span>
          </span>
        </button>

        <div className="profile-summary">
          <button
            type="button"
            className="profile-location profile-location-button"
            onClick={openAddressEditor}
            aria-expanded={showAddressEditor}
            aria-label="Change delivery city and address"
          >
            <span aria-hidden="true">&#x1F4CD;</span>
            {profile.city}
            <span className="location-edit-indicator" aria-hidden="true">
              &#x270E;
            </span>
          </button>

          <span className="profile-diet">{profile.diet}</span>

          <button
            type="button"
            className="orders-header-button"
            onClick={() => navigate('orders')}
          >
            My Orders
          </button>

          <button
            type="button"
            className="orders-header-button"
            onClick={openAddressEditor}
          >
            {showAddressEditor ? 'Close address' : 'Delivery address'}
          </button>

          <button
            type="button"
            onClick={handleLogout}
            className="logout-button"
          >
            Sign out
          </button>
        </div>
      </header>

      {showAddressEditor && (
        <section className="delivery-address-editor">
          <h2>Where should we deliver?</h2>

          <p>
            Update your delivery city and address. Enter the address
            manually, then select the actual delivery point using GPS
            or by placing the pin on the map.
          </p>

          <form onSubmit={handleSaveAddress}>
            <label className="delivery-city-label" htmlFor="delivery-city">
              Delivery city
            </label>

            <input
              id="delivery-city"
              type="text"
              value={deliveryCity}
              onChange={(event) => {
                setDeliveryCity(event.target.value)
                setDeliveryCoordinates(null)
              }}
              placeholder="Enter your city"
              required
              minLength={2}
              maxLength={100}
            />

            <label
              className="delivery-city-label"
              htmlFor="delivery-address"
            >
              Full delivery address
            </label>

            <textarea
              id="delivery-address"
              value={deliveryAddress}
              onChange={(event) => setDeliveryAddress(event.target.value)}
              placeholder="House / flat number, street, locality, landmark and PIN code"
              rows={3}
              required
              minLength={5}
              maxLength={300}
            />

            <LocationPicker
              city={deliveryCity || profile.city}
              address={deliveryAddress}
              onAddressChange={setDeliveryAddress}
              onLocationChange={setDeliveryCoordinates}
            />

            {addressError && (
              <p className="delivery-address-error" role="alert">
                {addressError}
              </p>
            )}

            <div className="delivery-address-actions">
              <button
                type="submit"
                className="welcome-cta"
                disabled={savingAddress}
              >
                {savingAddress ? 'Saving location...' : 'Save delivery location'}
              </button>

              <button
                type="button"
                className="logout-button"
                onClick={() => {
                  setShowAddressEditor(false)
                  setDeliveryCoordinates(null)
                  setAddressError('')
                }}
                disabled={savingAddress}
              >
                Cancel
              </button>
            </div>
          </form>
        </section>
      )}

      <div className="app-content">
        {activeView === 'home' && (
          <>
            <section className="dashboard-welcome">
              <div className="welcome-copy">
                <span className="welcome-kicker">
                  GOOD FOOD. GOOD MOOD.
                </span>

                <h1>
                  What's your
                  <br />
                  <span>craving today?</span>
                </h1>

                <p>
                  Discover something delicious, or let Genie find
                  your next favourite meal.
                </p>

                <button
                  type="button"
                  className="welcome-cta"
                  onClick={() => navigate('explore')}
                >
                  Explore restaurants <span>â†’</span>
                </button>
              </div>

              <div className="welcome-visual">
                <div className="welcome-visual-glow" />

                <img
                  className="welcome-food-image"
                  src="https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=1100&auto=format&fit=crop&q=90"
                  alt="A delicious Indian food spread"
                />

                <div className="welcome-food-label">
                  <span className="welcome-label-icon">âœ¦</span>
                  <span>
                    <strong>Made for your cravings</strong>
                    <small>Something delicious is waiting</small>
                  </span>
                </div>

                <span className="welcome-floating-spark spark-one">
                  âœ³
                </span>

                <span className="welcome-floating-spark spark-two">
                  âœ¦
                </span>
              </div>
            </section>

            <RestaurantDiscovery
              city={profile.city}
              onSelectRestaurant={openRestaurant}
            />
          </>
        )}

        {activeView === 'explore' && (
          <RestaurantDiscovery
            city={profile.city}
            onSelectRestaurant={openRestaurant}
          />
        )}

        {activeView === 'menu' && selectedRestaurant && (
          <div className="full-page-section menu-page">
            <RestaurantMenu
              restaurant={selectedRestaurant}
              onClose={closeRestaurant}
              onCartUpdated={handleCartUpdated}
            />
          </div>
        )}

        {activeView === 'cart' && (
          <div className="full-page-section cart-page">
            <CartPanel
              key={cartRefresh}
              onClose={() => navigate('home')}
              onCartUpdated={handleCartUpdated}
            />
          </div>
        )}

        {activeView === 'orders' && (
          <Orders onClose={() => navigate('home')} />
        )}

        <div
          className={`full-page-section genie-page ${
            activeView === 'genie' ? 'is-visible' : 'is-hidden'
          }`}
          aria-hidden={activeView !== 'genie'}
        >
          <div className="genie-intro">
            <span className="genie-intro-kicker">
              YOUR PERSONAL FOOD SIDEKICK
            </span>

            <h1>
              Meet <span>Genie.</span>
            </h1>

            <p>
              Tell Genie what you're in the mood for. It can help
              discover restaurants, find dishes and guide your order.
            </p>
          </div>

          <GenieChat onCartUpdated={handleCartUpdated} />
        </div>
      </div>

      <nav className="bottom-navigation" aria-label="Main navigation">
        <button
          type="button"
          className={activeView === 'home' ? 'active' : ''}
          onClick={() => navigate('home')}
          aria-current={activeView === 'home' ? 'page' : undefined}
        >
          <span className="nav-icon">
            <HomeIcon />
          </span>
          <span>Home</span>
        </button>

        <button
          type="button"
          className={
            activeView === 'explore' || activeView === 'menu'
              ? 'active'
              : ''
          }
          onClick={() => navigate('explore')}
          aria-current={activeView === 'explore' ? 'page' : undefined}
        >
          <span className="nav-icon">
            <ExploreIcon />
          </span>
          <span>Explore</span>
        </button>

        <button
          type="button"
          className={`genie-nav-button ${
            activeView === 'genie' ? 'active' : ''
          }`}
          onClick={() => navigate('genie')}
          aria-current={activeView === 'genie' ? 'page' : undefined}
        >
          <span className="nav-icon">
            <SparkleIcon />
          </span>
          <span>Genie</span>
          <span className="genie-nav-tag">AI ASSISTANT</span>
        </button>

        <button
          type="button"
          className={`cart-nav-button ${
            activeView === 'cart' ? 'active' : ''
          }`}
          onClick={() => navigate('cart')}
          aria-current={activeView === 'cart' ? 'page' : undefined}
        >
          <span className="nav-icon">
            <CartIcon />
          </span>

          <span>Cart</span>

          {cartCount > 0 && (
            <span
              className="cart-count-badge"
              aria-label={`${cartCount} items in cart`}
            >
              {cartCount > 99 ? '99+' : cartCount}
            </span>
          )}
        </button>
      </nav>
    </main>
  )
}

export default App
