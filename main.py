from fastapi import FastAPI, Request, HTTPException, Security, Depends
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel, ConfigDict
from typing import Optional
import uvicorn
import logging
from contextlib import asynccontextmanager
import database
import broker

# Configure basic logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize the database when the app starts
    database.init_db()
    logger.info("Database initialized.")
    yield
    # Cleanup on shutdown

app = FastAPI(title="TradingView Webhook Bot", version="1.0.0", lifespan=lifespan)

# Security: Basic API Key check to prevent random people from sending post requests.
# TradingView allows sending headers inside the webhook configuration or passing a token in the URL.
# We'll expect an 'X-Auth-Token' header for now, you can set this to whatever you want.
API_KEY_NAME = "X-Auth-Token"
EXPECTED_API_KEY = "my_super_secret_token_123"  # Change this in production
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

async def verify_api_key(api_key: str = Depends(api_key_header)):
    if api_key != EXPECTED_API_KEY:
        logger.warning(f"Unauthorized Webhook Attempt with Token: {api_key}")
        raise HTTPException(status_code=403, detail="Could not validate credentials")
    return api_key


class TradingViewAlert(BaseModel):
    """
    Pydantic Model to represent the expected JSON payload from TradingView
    Example JSON:
    {
      "action": "buy",
      "ticker": "BTCUSDT",
      "price": 60000.5,
      "stop_loss": 58000.0,
      "take_profit": 65000.0
    }
    """
    model_config = ConfigDict(extra="allow")

    action: str  # e.g., 'buy', 'sell'
    ticker: str
    price: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None


@app.get("/")
def read_root():
    return {"status": "ok", "message": "Trading Bot Sandbox is online."}


@app.post("/webhook/tradingview")
async def receive_tradingview_alert(
    alert: TradingViewAlert, 
    api_key: str = Depends(verify_api_key)
):
    """
    Endpoint that TradingView alerts will hit.
    """
    action = alert.action.lower()
    ticker = alert.ticker.upper()
    price = alert.price

    logger.info(f"🚨 ALERT RECEIVED - Action: {action.upper()} | Ticker: {ticker} | Price: {price}")
    
    # Optional parameters
    if alert.stop_loss:
        logger.info(f"   => Stop Loss: {alert.stop_loss}")
    if alert.take_profit:
        logger.info(f"   => Take Profit: {alert.take_profit}")

    # Log the alert to the database
    alert_id = database.log_alert(
        action=action,
        ticker=ticker,
        price=price,
        stop_loss=alert.stop_loss,
        take_profit=alert.take_profit
    )
    logger.info(f"   => Logged locally with Alert ID: {alert_id}")

    # Route to Broker
    broker_response = broker.execute_mt5_trade(
        action=action,
        ticker=ticker,
        volume=0.01,  # You can make this dynamic based on risk management logic
        sl_points=500,
        tp_points=1000
    )
    
    # Update status in DB based on broker response
    if broker_response.get("status") == "success":
        database.update_alert_status(alert_id, "executed")
    else:
        database.update_alert_status(alert_id, f"failed: {broker_response.get('error')}")

    return {
        "status": "success", 
        "message": f"Processed {action} for {ticker}",
        "alert_id": alert_id,
        "broker_response": broker_response
    }

if __name__ == "__main__":
    logger.info("Starting up Trading Bot backend on port 80...")
    logger.warning("Note: Running on port 80 requires root/sudo privileges on macOS/Linux.")
    uvicorn.run(app, host="0.0.0.0", port=80)
