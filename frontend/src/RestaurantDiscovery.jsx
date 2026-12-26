
import { useEffect, useState } from 'react'
import { getRestaurants } from './api'
import './RestaurantDiscovery.css'
import './RestaurantDiscoveryExtras.css'

const foodImages = [
  'https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=900&auto=format&fit=crop&q=85',
  'https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=900&auto=format&fit=crop&q=85',
  'https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=900&auto=format&fit=crop&q=85',
  'https://images.unsplash.com/photo-1568901346375-23c9450c58bd?w=900&auto=format&fit=crop&q=85',
  'https://images.unsplash.com/photo-1540189549336-e6e99c3679fe?w=900&auto=format&fit=crop&q=85',
  'https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=900&auto=format&fit=crop&q=85',
]

function getFoodImage(cuisine, index) {
  const value = (cuisine || '').toLowerCase()

  if (
    value.includes('biryani') ||
    value.includes('indian') ||
    value.includes('north') ||
    value.includes('south')
  ) return foodImages[0]

  if (value.includes('pizza') || value.includes('italian')) return foodImages[2]
  if (value.includes('burger') || value.includes('american')) return foodImages[3]
  if (value.includes('salad') || value.includes('healthy')) return foodImages[4]

  if (
    value.includes('chinese') ||
    value.includes('asian') ||
    value.includes('thai') ||
    value.includes('noodle')
  ) return foodImages[5]

  return foodImages[index % foodImages.length]
}

function getCuisineIcon(cuisine) {
  const value = cuisine.toLowerCase()

  if (value.includes('biryani') || value.includes('indian')) return '🍛'
  if (value.includes('pizza') || value.includes('italian')) return '🍕'
  if (value.includes('burger') || value.includes('american')) return '🍔'
  if (value.includes('dosa')) return '🥞'
  if (value.includes('noodle') || value.includes('chinese') || value.includes('asian')) return '🍜'
  if (value.includes('dessert') || value.includes('sweet') || value.includes('bakery')) return '🍰'
  if (value.includes('healthy') || value.includes('salad')) return '🥗'
  if (value.includes('cafe') || value.includes('coffee')) return '☕'

  return '🍽️'
}

function RestaurantDiscovery({ city, onSelectRestaurant }) {
  const [restaurants, setRestaurants] = useState([])
  const [availableCuisines, setAvailableCuisines] = useState([])
  const [search, setSearch] = useState('')
  const [cuisine, setCuisine] = useState('')
  const [vegOnly, setVegOnly] = useState(false)
  const [minRating, setMinRating] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    async function loadRestaurants() {
      setLoading(true)
      setError('')

      try {
        const response = await getRestaurants({
          city,
          veg_only: vegOnly,
          cuisine: cuisine || undefined,
          min_rating: minRating || undefined,
        })

        if (active) {
          setRestaurants(response.restaurants || [])
        }
      } catch (err) {
        if (active) setError(err.message)
      } finally {
        if (active) setLoading(false)
      }
    }

    loadRestaurants()

    return () => {
      active = false
    }
  }, [city, cuisine, vegOnly, minRating])

  // Keep every cuisine category visible, even when one is selected.
  useEffect(() => {
    let active = true

    async function loadAllCuisines() {
      try {
        const response = await getRestaurants({ city })

        if (active) {
          const allCuisines = [
            ...new Set(
              (response.restaurants || [])
                .map((item) => item.cuisine)
                .filter(Boolean)
            ),
          ].sort()

          setAvailableCuisines(allCuisines)
        }
      } catch (err) {
        console.error('Could not load cuisine categories:', err)
      }
    }

    loadAllCuisines()

    return () => {
      active = false
    }
  }, [city])

  const visibleRestaurants = restaurants.filter((restaurant) => {
    const query = search.trim().toLowerCase()
    const name = (restaurant.name || '').toLowerCase()
    const category = (restaurant.cuisine || '').toLowerCase()

    return !query || name.includes(query) || category.includes(query)
  })

  function selectCuisine(item) {
    setCuisine(item)

    document.getElementById('restaurant-results')?.scrollIntoView({
      behavior: 'smooth',
      block: 'start',
    })
  }

  function clearFilters() {
    setSearch('')
    setCuisine('')
    setVegOnly(false)
    setMinRating('')
  }

  return (
    <section className="discovery-section" id="restaurants">

      {/* Promotional banners */}
      <div className="discovery-offers">
        <article className="offer-card offer-orange offer-with-food">
          <span className="offer-eyebrow">A LITTLE SOMETHING FOR YOU</span>
          <h3>Cravings? We've got you.</h3>
          <p>Find your next favourite meal today.</p>

          <img
            className="offer-food-image"
            src="https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=700&auto=format&fit=crop&q=90"
            alt="A delicious Indian food platter"
          />

          <span className="offer-decoration">✦</span>
        </article>

        <article className="offer-card offer-coral">
          <span className="offer-eyebrow">GOOD FOOD, GOOD MOOD</span>
          <h3>Something delicious awaits.</h3>
          <p>Explore dishes made for your mood.</p>
          <span className="offer-decoration">✧</span>
        </article>

        <article className="offer-card offer-espresso">
          <span className="offer-eyebrow">YOUR NEXT FOOD OBSESSION</span>
          <h3>Make today extra tasty.</h3>
          <p>Discover restaurants around you.</p>
          <span className="offer-decoration">✷</span>
        </article>
      </div>

      {/* Cuisine categories */}
      <div className="discovery-categories">
        <div className="section-heading">
          <div>
            <span className="section-eyebrow">A WORLD OF FLAVOURS</span>
            <h2>What's on your mind?</h2>
          </div>
          <span className="section-side-note">Pick your craving</span>
        </div>

        <div className="category-list">
          <button
            type="button"
            className={`category-item ${cuisine === '' ? 'category-active' : ''}`}
            onClick={() => selectCuisine('')}
          >
            <span className="category-circle">✨</span>
            <span>Everything</span>
          </button>

          {availableCuisines.map((item) => (
            <button
              type="button"
              key={item}
              className={`category-item ${cuisine === item ? 'category-active' : ''}`}
              onClick={() => selectCuisine(item)}
            >
              <span className="category-circle">
                {getCuisineIcon(item)}
              </span>
              <span>{item}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Restaurant heading */}
      <div className="restaurant-results-heading" id="restaurant-results">
        <div>
          <span className="section-eyebrow">FRESH FINDS, JUST FOR YOU</span>
          <h2>Restaurants near you</h2>
          <p>Discover delicious places in {city || 'your city'}.</p>
        </div>

        <div className="restaurant-count">
          <span className="count-dot" />
          {loading ? 'Finding places...' : `${visibleRestaurants.length} restaurants`}
        </div>
      </div>

      {/* Search and filters */}
      <div className="discovery-toolbar">
        <label className="restaurant-search">
          <span className="search-icon" aria-hidden="true">⌕</span>

          <input
            id="restaurant-search-input"
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search restaurants or cuisines..."
            aria-label="Search restaurants or cuisines"
          />

          {search && (
            <button
              type="button"
              className="clear-search"
              onClick={() => setSearch('')}
              aria-label="Clear search"
            >
              ×
            </button>
          )}
        </label>

        <label className="rating-filter">
          <span>★</span>
          <select
            value={minRating}
            onChange={(event) => setMinRating(event.target.value)}
            aria-label="Filter by minimum rating"
          >
            <option value="">Any rating</option>
            <option value="3">3+ stars</option>
            <option value="4">4+ stars</option>
          </select>
        </label>

        <label className={`veg-filter ${vegOnly ? 'selected' : ''}`}>
          <input
            type="checkbox"
            checked={vegOnly}
            onChange={(event) => setVegOnly(event.target.checked)}
          />
          <span className="veg-indicator" />
          Pure veg
        </label>

        {(cuisine || vegOnly || minRating || search) && (
          <button
            type="button"
            className="clear-filters"
            onClick={clearFilters}
          >
            Clear filters ×
          </button>
        )}
      </div>

      {/* Error state */}
      {error && (
        <div className="discovery-message discovery-error">
          <h3>We couldn't load restaurants</h3>
          <p>{error}</p>
          <button
            type="button"
            onClick={() => window.location.reload()}
          >
            Try again
          </button>
        </div>
      )}

      {/* Loading state */}
      {loading && (
        <div className="discovery-loading">
          <div className="discovery-spinner" />
          <p>Finding delicious places for you...</p>
        </div>
      )}

      {/* Empty state */}
      {!loading && !error && visibleRestaurants.length === 0 && (
        <div className="discovery-message">
          <span className="empty-food-icon">🍽️</span>
          <h3>No matching restaurants</h3>
          <p>Try another search or change your filters.</p>

          <button
            type="button"
            className="reset-filters"
            onClick={clearFilters}
          >
            Clear all filters
          </button>
        </div>
      )}

      {/* Restaurant cards */}
      {!loading && !error && visibleRestaurants.length > 0 && (
        <div className="restaurant-grid">
          {visibleRestaurants.map((restaurant, index) => (
            <article className="restaurant-card" key={restaurant.id}>
              <button
                type="button"
                className="restaurant-card-image"
                onClick={() => restaurant.is_open && onSelectRestaurant(restaurant)}
                disabled={!restaurant.is_open}
                aria-label={`View menu at ${restaurant.name}`}
              >
                <img
                  src={getFoodImage(restaurant.cuisine, index)}
                  alt={`${restaurant.cuisine || 'Delicious'} food`}
                  loading={index < 6 ? 'eager' : 'lazy'}
                  onError={(event) => {
                    event.currentTarget.style.display = 'none'
                  }}
                />

                <span className={`restaurant-status ${restaurant.is_open ? 'status-open' : 'status-closed'}`}>
                  <span />
                  {restaurant.is_open ? 'OPEN NOW' : 'CLOSED'}
                </span>

                <span className="image-cuisine">
                  {restaurant.cuisine || 'Restaurant'}
                </span>

                <span className="image-explore">
                  View menu →
                </span>
              </button>

              <div className="restaurant-card-content">
                <div className="restaurant-title-row">
                  <div>
                    <span className="restaurant-cuisine">
                      {restaurant.cuisine || 'Food & dining'}
                    </span>
                    <h3>{restaurant.name}</h3>
                  </div>

                  <span className="restaurant-rating">
                    ★ {restaurant.rating ?? 'N/A'}
                  </span>
                </div>

                <div className="restaurant-meta">
                  <span>{restaurant.city || city}</span>
                  <span className="meta-separator">·</span>
                  <span>{restaurant.compatible_dish_count ?? 0} matching dishes</span>
                </div>

                <div className="restaurant-card-bottom">
                  {restaurant.minimum_eligible_dish_price != null ? (
                    <span className="restaurant-price">
                      From <strong>₹{restaurant.minimum_eligible_dish_price}</strong>
                    </span>
                  ) : (
                    <span className="restaurant-price">
                      Explore the menu
                    </span>
                  )}

                  <button
                    type="button"
                    className="view-menu-button"
                    disabled={!restaurant.is_open}
                    onClick={() => onSelectRestaurant(restaurant)}
                  >
                    {restaurant.is_open ? 'Order now' : 'Closed'}
                    <span>→</span>
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}

export default RestaurantDiscovery
