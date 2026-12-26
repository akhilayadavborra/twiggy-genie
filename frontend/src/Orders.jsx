
import { useEffect, useRef, useState } from 'react'
import { getOrders, getOrder, cancelOrder } from './api'
import './Orders.css'

const STEPS = [
  'PLACED',
  'ACCEPTED',
  'PREPARING',
  'OUT_FOR_DELIVERY',
  'DELIVERED',
]

function formatPrice(value) {
  return `\u20B9${Number(value || 0).toFixed(2)}`
}

function formatDate(value) {
  if (!value) return 'Date unavailable'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Date unavailable'

  return date.toLocaleString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

function readableStatus(status) {
  return (status || 'UNKNOWN')
    .replaceAll('_', ' ')
    .toLowerCase()
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function OrderTimeline({ status }) {
  const currentIndex = STEPS.indexOf(status)

  if (status === 'CANCELLED') {
    return (
      <div className="order-cancelled-notice">
        <span aria-hidden="true">✕</span>
        This order was cancelled.
      </div>
    )
  }

  return (
    <div className="order-timeline">
      {STEPS.map((step, index) => (
        <div
          className={`order-timeline-step ${
            index <= currentIndex ? 'completed' : ''
          } ${index === currentIndex ? 'current' : ''}`}
          key={step}
        >
          <span className="timeline-dot">
            {index < currentIndex ? '✓' : index + 1}
          </span>
          <span>{readableStatus(step)}</span>
        </div>
      ))}
    </div>
  )
}

function Orders({ onClose }) {
  const [orders, setOrders] = useState([])
  const [selectedOrder, setSelectedOrder] = useState(null)
  const [loading, setLoading] = useState(true)
  const [detailLoading, setDetailLoading] = useState(false)
  const [cancelling, setCancelling] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const detailRequestId = useRef(0)

  async function loadOrders() {
    setLoading(true)
    setError('')

    try {
      const response = await getOrders()
      setOrders(response.orders || [])
    } catch (err) {
      setError(err.message || 'Unable to load your orders.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadOrders()
  }, [])

  async function openOrder(orderId) {
    const requestId = ++detailRequestId.current

    setDetailLoading(true)
    setError('')
    setMessage('')

    try {
      const response = await getOrder(orderId)

      if (requestId === detailRequestId.current) {
        setSelectedOrder(response.order)
      }
    } catch (err) {
      if (requestId === detailRequestId.current) {
        setError(err.message || 'Unable to load order details.')
      }
    } finally {
      if (requestId === detailRequestId.current) {
        setDetailLoading(false)
      }
    }
  }

  async function handleCancel() {
    if (!selectedOrder || cancelling) return

    if (!['PLACED', 'ACCEPTED'].includes(selectedOrder.status)) {
      return
    }

    const confirmed = window.confirm(
      'Are you sure you want to cancel this order?',
    )

    if (!confirmed) return

    setCancelling(true)
    setError('')
    setMessage('')

    try {
      const response = await cancelOrder(selectedOrder.id)

      setSelectedOrder(response.order)
      setMessage(response.message || 'Order cancelled successfully.')

      const refreshed = await getOrders()
      setOrders(refreshed.orders || [])
    } catch (err) {
      setError(err.message || 'Unable to cancel this order.')
    } finally {
      setCancelling(false)
    }
  }

  const canCancel =
    selectedOrder &&
    ['PLACED', 'ACCEPTED'].includes(selectedOrder.status)

  return (
    <section className="orders-section">
      <div className="orders-heading">
        <div>
          <span className="orders-kicker">YOUR TWIGGY JOURNEY</span>
          <h1>
            My <span>Orders.</span>
          </h1>
          <p>All your delicious moments, together in one place.</p>
        </div>

        <div className="orders-heading-actions">
          <button
            type="button"
            className="orders-refresh-button"
            onClick={loadOrders}
            disabled={loading}
          >
            ↻ Refresh
          </button>

          <button
            type="button"
            className="orders-back-button"
            onClick={onClose}
          >
            Back home
          </button>
        </div>
      </div>

      {error && (
        <div className="orders-message orders-error" role="alert">
          {error}
        </div>
      )}

      {message && (
        <div className="orders-message orders-success" role="status">
          {message}
        </div>
      )}

      {loading ? (
        <div className="orders-empty-state">
          <span className="orders-loading-icon">✳</span>
          <h2>Gathering your orders...</h2>
          <p>Just a moment.</p>
        </div>
      ) : orders.length === 0 ? (
        <div className="orders-empty-state">
          <span className="orders-empty-icon">🍽️</span>
          <h2>No orders yet</h2>
          <p>Your next favourite meal is waiting to be discovered.</p>
          <button type="button" onClick={onClose}>
            Explore restaurants →
          </button>
        </div>
      ) : (
        <div className="orders-layout">
          <div className="orders-list">
            <div className="orders-list-heading">
              <h2>Your orders</h2>
              <span>{orders.length} total</span>
            </div>

            {orders.map((order) => (
              <button
                type="button"
                className={`order-card ${
                  selectedOrder?.id === order.id ? 'selected' : ''
                }`}
                key={order.id}
                onClick={() => openOrder(order.id)}
                aria-pressed={selectedOrder?.id === order.id}
              >
                <div className="order-card-top">
                  <span className="order-restaurant-icon">🍴</span>
                  <span
                    className={`order-status status-${order.status?.toLowerCase()}`}
                  >
                    {readableStatus(order.status)}
                  </span>
                </div>

                <h3>{order.restaurant_name}</h3>
                <p>{formatDate(order.created_at)}</p>

                <div className="order-card-bottom">
                  <strong>{formatPrice(order.total)}</strong>
                  <span>View details →</span>
                </div>
              </button>
            ))}
          </div>

          <div className="order-detail-panel">
            {detailLoading ? (
              <div className="orders-detail-placeholder">
                Loading order details...
              </div>
            ) : selectedOrder ? (
              <>
                <div className="order-detail-heading">
                  <div>
                    <span className="orders-kicker">ORDER DETAILS</span>
                    <h2>{selectedOrder.restaurant_name}</h2>
                  </div>

                  <span
                    className={`order-status status-${selectedOrder.status?.toLowerCase()}`}
                  >
                    {readableStatus(selectedOrder.status)}
                  </span>
                </div>

                <p className="order-reference">
                  Order ID: {selectedOrder.id}
                </p>

                <p className="order-date">
                  Placed on {formatDate(selectedOrder.created_at)}
                </p>

                <div className="order-detail-divider" />

                <h3 className="order-section-title">Your items</h3>

                <div className="order-items-list">
                  {(selectedOrder.items || []).map((item, index) => (
                    <div
                      className="order-item-row"
                      key={`${item.dish_id}-${index}`}
                    >
                      <div>
                        <strong>{item.dish_name}</strong>
                        <span>Qty: {item.quantity}</span>
                      </div>
                      <strong>
                        {formatPrice(
                          Number(item.unit_price) * Number(item.quantity),
                        )}
                      </strong>
                    </div>
                  ))}
                </div>

                <div className="order-detail-divider" />

                <h3 className="order-section-title">Payment summary</h3>

                <div className="order-price-row">
                  <span>Subtotal</span>
                  <span>{formatPrice(selectedOrder.subtotal)}</span>
                </div>

                <div className="order-price-row">
                  <span>Delivery fee</span>
                  <span>{formatPrice(selectedOrder.delivery_fee)}</span>
                </div>

                <div className="order-price-row order-total-row">
                  <strong>Total</strong>
                  <strong>{formatPrice(selectedOrder.total)}</strong>
                </div>

                <div className="order-detail-divider" />

                <h3 className="order-section-title">Delivery address</h3>
                <p className="order-address">
                  {selectedOrder.delivery_address || 'Address unavailable'}
                </p>

                <div className="order-detail-divider" />

                <h3 className="order-section-title">Order progress</h3>
                <OrderTimeline status={selectedOrder.status} />

                {canCancel && (
                  <button
                    type="button"
                    className="order-cancel-button"
                    onClick={handleCancel}
                    disabled={cancelling}
                  >
                    {cancelling ? 'Cancelling...' : 'Cancel order'}
                  </button>
                )}
              </>
            ) : (
              <div className="orders-detail-placeholder">
                <span>✦</span>
                <h2>Select an order</h2>
                <p>Choose an order to see its details and progress.</p>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  )
}

export default Orders
