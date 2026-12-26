
import { useEffect, useState } from 'react'
import { addCartItem, getMenu } from './api'
import './RestaurantMenu.css'

function RestaurantMenu({ restaurant, onClose, onCartUpdated }) {
  const [menu, setMenu] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [addingDish, setAddingDish] = useState(null)
  const [message, setMessage] = useState('')

  useEffect(() => {
    let active = true

    async function loadMenu() {
      setLoading(true)
      setError('')

      try {
        const response = await getMenu(restaurant.id)

        if (active) {
          setMenu(response.menu || [])
        }
      } catch (err) {
        if (active) {
          setError(err.message)
        }
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    loadMenu()

    return () => {
      active = false
    }
  }, [restaurant.id])

  async function handleAdd(dish) {
    setAddingDish(dish.id)
    setMessage('')

    try {
      await addCartItem(dish.id, 1)
      setMessage(`${dish.name} added to your cart.`)
      await onCartUpdated?.()
    } catch (err) {
      setMessage(err.message)
    } finally {
      setAddingDish(null)
    }
  }

  return (
    <section className="menu-section">
      <div className="menu-header">
        <div>
          <span className="step-label">EXPLORE THE MENU</span>
          <h2>{restaurant.name}</h2>
          <p>
            {restaurant.cuisine} · {restaurant.city} · ★ {restaurant.rating}
          </p>
        </div>

        <button className="menu-close-button" onClick={onClose}>
          ✕ Close
        </button>
      </div>

      {message && (
        <div className="menu-feedback" role="status">
          {message}
        </div>
      )}

      {loading && (
        <div className="menu-state">
          <div className="discovery-spinner" />
          <p>Preparing the menu...</p>
        </div>
      )}

      {error && (
        <div className="menu-state menu-error">
          <p>{error}</p>
        </div>
      )}

      {!loading && !error && (
        <>
          <div className="menu-results-heading">
            <h3>What's cooking?</h3>
            <span>{menu.length} dishes</span>
          </div>

          <div className="dish-grid">
            {menu.map((dish) => (
              <article className="dish-card" key={dish.id}>
                <div className="dish-card-top">
                  <span className={`diet-indicator ${dish.veg_type === 'veg' ? 'diet-veg' : dish.veg_type === 'nonveg' ? 'diet-nonveg' : 'diet-other'}`}>
                    {dish.veg_type === 'veg' ? '● Veg' : dish.veg_type === 'nonveg' ? '● Non-veg' : `● ${dish.veg_type}`}
                  </span>

                  {dish.jain_friendly && (
                    <span className="jain-label">Jain friendly</span>
                  )}
                </div>

                <h3>{dish.name}</h3>

                <div className="dish-meta">
                  <span>★ {dish.rating ?? 'N/A'}</span>
                  <span>·</span>
                  <span>🌶️ {dish.spice_level}/5</span>
                  <span>·</span>
                  <span>{dish.prep_minutes} min</span>
                </div>

                <div className="dish-allergens">
                  <span className="dish-detail-label">Allergens:</span>
                  <span>
                    {dish.allergens?.length
                      ? dish.allergens.join(', ')
                      : 'None listed'}
                  </span>
                </div>

                {!dish.compatible && (
                  <div className="dish-restriction">
                    <strong>Not suitable for your profile</strong>
                    {dish.restriction_reasons?.map((reason) => (
                      <p key={reason}>{reason}</p>
                    ))}
                  </div>
                )}

                <div className="dish-card-bottom">
                  <strong className="dish-price">₹{dish.price}</strong>

                  <button
                    className="add-dish-button"
                    disabled={!dish.compatible || addingDish === dish.id}
                    onClick={() => handleAdd(dish)}
                  >
                    {!dish.compatible
                      ? 'Unavailable'
                      : addingDish === dish.id
                        ? 'Adding...'
                        : '+ Add'}
                  </button>
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </section>
  )
}

export default RestaurantMenu
