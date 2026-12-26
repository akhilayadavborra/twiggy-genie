
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

const TOKEN_KEY = 'twiggy_access_token'

export function getToken() {
  return sessionStorage.getItem(TOKEN_KEY)
}

export function saveToken(token) {
  sessionStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  sessionStorage.removeItem(TOKEN_KEY)
}

async function request(path, options = {}) {
  const token = getToken()

  const headers = {
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  }

  let response

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
    })
  } catch {
    throw new Error(
      'Unable to connect to Twiggy Genie. Please check that the backend is running.',
    )
  }

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    const detail = data.detail

    throw new Error(
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((item) => item.msg).join(', ')
          : 'Something went wrong. Please try again.',
    )
  }

  return data
}

export async function createProfile(profile) {
  const data = await request('/api/eval/token', {
    method: 'POST',
    body: JSON.stringify(profile),
  })

  saveToken(data.token)
  return data
}

export function getProfile() {
  return request('/api/me')
}

export function updateDeliveryLocation(location) {
  return request('/api/me/delivery-location', {
    method: 'PUT',
    body: JSON.stringify(location),
  })
}

export function getRestaurants(filters = {}) {
  const params = new URLSearchParams()

  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      params.set(key, String(value))
    }
  })

  const query = params.toString()

  return request(`/api/restaurants${query ? `?${query}` : ''}`)
}

export function getMenu(restaurantId) {
  return request(
    `/api/restaurants/${encodeURIComponent(restaurantId)}/menu`,
  )
}

export function getCart() {
  return request('/api/cart')
}

export function addCartItem(dishId, quantity = 1) {
  return request('/api/cart/items', {
    method: 'POST',
    body: JSON.stringify({
      dish_id: dishId,
      quantity,
    }),
  })
}

export function updateCartItem(dishId, quantity) {
  return request(`/api/cart/items/${encodeURIComponent(dishId)}`, {
    method: 'PATCH',
    body: JSON.stringify({ quantity }),
  })
}

export function removeCartItem(dishId) {
  return request(`/api/cart/items/${encodeURIComponent(dishId)}`, {
    method: 'DELETE',
  })
}

export function clearCart() {
  return request('/api/cart', {
    method: 'DELETE',
  })
}

export function sendChatMessage(message, conversationId = null) {
  return request('/api/chat', {
    method: 'POST',
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
    }),
  })
}

export function getOrders() {
  return request('/api/orders')
}

export function getOrder(orderId) {
  return request(`/api/orders/${encodeURIComponent(orderId)}`)
}

export function cancelOrder(orderId) {
  return request(`/api/orders/${encodeURIComponent(orderId)}/cancel`, {
    method: 'POST',
  })
}
