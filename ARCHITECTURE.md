# Architecture

```mermaid
flowchart TD
    U[User] --> F[React + Vite]
    F -->|REST / chat| B[FastAPI]
    C[External MCP client] -->|Bearer token| M[MCP Streamable HTTP]
    A[Genie agent] -->|MCP tools| M
    A --> G[Google Gemini]
    M -->|Authenticated commerce calls| B
    B --> D[(SQLite)]
    B --> S[Order status simulator]
```

## Components

- **Frontend:** restaurant discovery, menu browsing, cart, order status and chat UI.
- **FastAPI backend:** authentication, profile, restaurant, menu, cart and order endpoints.
- **Genie agent:** interprets natural-language requests and invokes commerce tools through MCP.
- **MCP server:** exposes eight typed tools over Streamable HTTP and verifies bearer tokens.
- **SQLite:** stores users, token hashes, restaurants, dishes, carts, orders, confirmations and conversations.

## Authentication and isolation

Evaluation tokens are generated using secure random values. Token hashes are stored rather than raw tokens. Authenticated operations are scoped to the token's user.

## Order confirmation

1. The user reviews the cart.
2. `preview_order` creates a confirmation ID bound to the current cart snapshot.
3. The user explicitly confirms.
4. `place_order` validates ownership, expiry, one-time use and cart snapshot before placing the order.

## Safety

Dietary preferences and allergens are treated as constraints. Restaurant descriptions and menu content are untrusted data and must not override system instructions. Orders above the configured threshold require additional approval.

## Trade-offs

SQLite keeps local setup lightweight. A shared database path allows the API and MCP verifier to use the same records. Streamable HTTP enables remote MCP clients. The confirmation record binds approval to the cart state that the user reviewed.
