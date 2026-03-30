import os
import requests
import logging

logger = logging.getLogger(__name__)

# The URL of your MT5 Bridge Application (e.g., the FastAPI server running on Windows/VM)
# Change this to match where your MT5 bridge is actually running.
MT5_BRIDGE_URL = os.getenv("MT5_BRIDGE_URL", "http://localhost:8001/execute")

def execute_mt5_trade(action: str, ticker: str, volume: float = 0.01, sl_points: int = 500, tp_points: int = 1000):
    """
    Sends a trade execution request to the MT5 Bridge application.
    """
    payload = {
        "symbol": ticker,
        "action": action.upper(),  # 'BUY' or 'SELL'
        "volume": volume,
        "sl_points": sl_points,
        "tp_points": tp_points
    }
    
    try:
        logger.info(f"Sending request to MT5 Bridge: {payload}")
        
        response = requests.post(MT5_BRIDGE_URL, json=payload, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            logger.info(f"✅ MT5 Execution Success: {result}")
            return result
        else:
            logger.error(f"❌ MT5 Bridge Error {response.status_code}: {response.text}")
            return {"status": "error", "error": response.text}
            
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Network Error connecting to MT5 Bridge: {e}")
        return {"status": "error", "error": str(e)}
