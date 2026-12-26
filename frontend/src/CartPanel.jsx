
import { useEffect, useState } from 'react'
import {
  clearCart,
  getCart,
  removeCartItem,
  updateCartItem,
} from './api'
import './CartPanel.css'

function CartPanel({ onClose, onCartUpdated }) {
  const [cart, setCart] = useState(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function loadCart() {
    setLoading(true)
    setError('')

    try {
      const response = await getCart()
      setCart(response.cart || null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadCart()
  }, [])

  async function refreshAfterChange() {
    await loadCart()
    onCartUpdated?.()
  }

  async function changeQuantity(item, quantity) {
    setBusy(true)
    setError('')
    setMessage('')

    try {
      if (quantity <= 0) {
        await removeCartItem(item.dish_id)
      } else {
        await updateCartItem(item.dish_id, quantity)
      }

      await refreshAfterChange()
      setMessage('Cart updated.')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function handleClearCart() {
    if (!window.confirm('Remove all items from your cart?')) {
      return
    }

    setBusy(true)
    setError('')
    setMessage('')

    try {
      await clearCart()
      await refreshAfterChange()
      setMessage('Your cart is now empty.')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="cart-panel">
      <div className="cart-header">
        <div>
          <span className="step-label">YOUR SELECTION</span>
          <h2>Your cart</h2>
        </div>

        <button
          className="cart-close-button"
          onClick={onClose}
          aria-label="Close cart"
        >
          ✕ Close
        </button>
      </div>

      {loading && <p className="cart-state">Loading your cart...</p>}

      {error && (
        <p className="cart-error" role="alert">
          {error}
        </p>
      )}

      {message && (
        <p className="cart-message" role="status">
          {message}
        </p>
      )}

      {!loading && !error && !cart && (
        <div className="cart-empty">
          <h3>Your cart is empty</h3>
          <p>Explore a restaurant and add dishes to get started.</p>
        </div>
      )}

      {!loading && cart && (
        <>
          <div className="cart-restaurant">
            <span>ORDERING FROM</span>
            <strong>{cart.restaurant_name}</strong>
          </div>

          <div className="cart-items">
            {cart.items.map((item) => (
              <article className="cart-item" key={item.dish_id}>
                <div className="cart-item-info">
                  <h3>{item.dish_name}</h3>
                  <p>₹{item.unit_price} each</p>
                  <strong>₹{item.line_total}</strong>
                </div>

                <div className="cart-item-actions">
                  <div className="quantity-control">
                    <button
                      disabled={busy}
                      onClick={() =>
                        changeQuantity(item, item.quantity - 1)
                      }
                      aria-label={`Decrease ${item.dish_name} quantity`}
                    >
                      −
                    </button>

                    <span>{item.quantity}</span>

                    <button
                      disabled={busy}
                      onClick={() =>
                        changeQuantity(item, item.quantity + 1)
                      }
                      aria-label={`Increase ${item.dish_name} quantity`}
                    >
                      +
                    </button>
                  </div>

                  <button
                    className="cart-remove-button"
                    disabled={busy}
                    onClick={() => changeQuantity(item, 0)}
                  >
                    Remove
                  </button>
                </div>
              </article>
            ))}
          </div>

          <div className="cart-total">
            <span>Subtotal</span>
            <strong>₹{cart.subtotal}</strong>
          </div>

          <button
            className="cart-clear-button"
            disabled={busy}
            onClick={handleClearCart}
          >
            {busy ? 'Updating...' : 'Clear entire cart'}
          </button>

          <p className="cart-note">
            Delivery charges and final total will be calculated when you
            preview your order.
          </p>
        </>
      )}
    </section>
  )
}

export default CartPanel
