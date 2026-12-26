# Architecture

## System overview

```mermaid
flowchart TD
    U[User] --> F[React + Vite Frontend]
    F -->|REST / Chat| B[FastAPI Backend]
    C[External MCP Client] -->|Bearer Token| M[MCP Streamable HTTP Server]
    A[Genie Agent] -->|MCP Tool Calls| M
    A --> G[Google Gemini]
    M -->|Authenticated Commerce Requests| B
    B --> D[(SQLite Database)]
    B --> S[Order Status Simulator]
```

## Components

- **Frontend:** Restaurant discovery, menu browsing, cart management, order status and conversational chat interface.
- **FastAPI backend:** Authentication, user profiles, restaurant discovery, menus, carts and order lifecycle endpoints.
- **Genie agent:** Interprets natural-language requests, maintains multi-turn conversation context and invokes commerce tools through MCP.
- **MCP server:** Exposes eight typed commerce tools over Streamable HTTP and validates bearer-token authentication.
- **SQLite:** Stores users, token hashes, restaurants, dishes, carts, orders, confirmations and conversations.
- **Google Gemini:** Provides the conversational reasoning used by the Genie agent.

## Authentication and user isolation

Evaluation tokens are generated using secure random values. Token hashes are stored rather than raw tokens. Authenticated commerce operations are scoped to the user associated with the token.

## MCP tools

The server exposes:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

## Order confirmation and safety

1. The user reviews the cart.
2. `preview_order` creates a confirmation ID bound to the current cart snapshot.
3. The user explicitly confirms the order.
4. `place_order` validates confirmation ownership, expiry, one-time use and cart snapshot before placing the order.

Orders exceeding ₹2,000 require additional approval.

Dietary preferences and allergens are treated as constraints. Restaurant descriptions and menu content are untrusted data and must not override system instructions. The agent's placement flow also requires an explicit affirmative confirmation rather than relying on an inferred intent.

## Evaluation

The repository includes automated tests and a 25-intent evaluation run. The evaluation report records API response rate and tool activity; it does not claim that every intent was semantically successful.

See `evaluations/REVIEW.md` for the evaluation results and limitations.

## Trade-offs

- **SQLite** keeps local setup lightweight and straightforward.
- **Shared database configuration** allows the API and MCP authentication layer to access the same records.
- **Streamable HTTP** allows external MCP clients to connect remotely.
- **Cart-bound confirmation records** ensure that approval applies to the cart state the user reviewed.
- **Gemini** provides natural-language interaction while commerce operations remain behind authenticated backend tools.

## Deployment considerations

The application is deployed on Render. The free service uses ephemeral storage, so SQLite data may reset after restarts or redeployments. Persistent storage is recommended for production deployments.
