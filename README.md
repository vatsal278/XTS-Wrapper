# XTS Trading API Wrapper

A clean, production-ready Python API wrapper for XTS trading platform with advanced features like OCO (One-Cancels-Other) order management, rate limiting, and real-time WebSocket updates.

## Features

- **Clean REST API**: Simple, intuitive endpoints for all trading operations
- **OCO Support**: Attach Stop Loss and Take Profit orders that automatically cancel each other
- **Rate Limited**: Built-in protection against API rate limits
- **Real-time Updates**: WebSocket streaming for order/trade/position updates  
- **Idempotency**: Duplicate order protection using client order IDs
- **Session Management**: Automatic XTS token refresh and validation
- **Admin Controls**: Pause/resume trading, position flattening
- **Comprehensive Error Handling**: Structured error responses with retry logic

## Quick Start

1. **Install Dependencies**
```bash
pip install -r requirements.txt
```

2. **Configure Environment**
```bash
cp .env.example .env
# Edit .env with your XTS credentials
```

3. **Run the Server**
```bash
python main.py
```

The API will be available at `http://localhost:8000`

## API Documentation

### Authentication
All endpoints require `Authorization: Bearer <internal-jwt>` header.

### Core Endpoints

#### Session Management
- `POST /xts/session/login` - Create/refresh XTS session
- `GET /xts/session/status` - Check session status

#### Instruments
- `POST /xts/instruments/resolve` - Resolve symbol to instrument ID
- `GET /xts/instruments/expiries?symbol=NIFTY` - Get expiry dates

#### Orders
- `POST /xts/orders` - Place order with optional SL/TP
- `POST /xts/orders/straddle` - Place straddle (CE + PE)
- `GET /xts/orders/{orderId}` - Get order details
- `GET /xts/orders` - Get all orders
- `POST /xts/orders/{orderId}/modify` - Modify order
- `POST /xts/orders/{orderId}/cancel` - Cancel order
- `POST /xts/orders/{orderId}/cancel-oco` - Cancel OCO children

#### Positions & Margins
- `GET /xts/positions` - Get current positions
- `GET /xts/positions/margins` - Get margin info

#### Real-time Updates
- `WebSocket /xts/ws/orders` - Live order/trade/position updates

#### Admin & Health
- `POST /xts/admin/pause` / `/resume` - Control trading
- `GET /xts/health` - Health check
- `GET /xts/ready` - Readiness check

## Example Usage

### Place Options Order with SL/TP
```python
import httpx

order_data = {
    "clientOrderId": "unique-id-123",
    "exchangeSegment": "NSEFO",
    "exchangeInstrumentID": 12345678,
    "side": "SELL",
    "quantity": 75,
    "orderType": "LIMIT",
    "limitPrice": 45.80,
    "timeInForce": "DAY",
    "productType": "NRML",
    
    # Attach SL & TP with OCO
    "attachSL": True,
    "slOrderType": "STOP",
    "slTriggerPrice": 55.00,
    
    "attachTP": True,
    "tpOrderType": "LIMIT", 
    "tpPrice": 30.00,
    
    "oco": True
}

response = httpx.post(
    "http://localhost:8000/xts/orders",
    json=order_data,
    headers={"Authorization": "Bearer your-jwt"}
)
```

### WebSocket Updates
```javascript
const ws = new WebSocket('ws://localhost:8000/xts/ws/orders');

ws.onmessage = (event) => {
    const update = JSON.parse(event.data);
    
    if (update.type === 'ORDER') {
        console.log('Order update:', update);
    } else if (update.type === 'TRADE') {
        console.log('Trade executed:', update);
    }
};
```

## Architecture

- **FastAPI**: Modern, fast web framework with automatic API documentation
- **Async/Await**: Non-blocking I/O for high performance
- **Pydantic**: Type-safe request/response models
- **Structured Logging**: Comprehensive logging for debugging and monitoring
- **Rate Limiting**: Token bucket algorithm to prevent API abuse
- **Error Handling**: Standardized error responses with proper HTTP status codes

## Development

The codebase is organized as:

```
app/
├── api/routes/          # API route handlers
├── core/               # Configuration, auth, settings
├── models/             # Pydantic models for request/response
├── services/           # Business logic (XTS client, order manager, etc.)
└── utils/              # Utilities (rate limiter, helpers)
```

## Production Deployment

1. Set up environment variables
2. Configure reverse proxy (nginx)
3. Use process manager (systemd/supervisor)
4. Set up monitoring and logging
5. Configure Redis for caching (optional)

## License

MIT License