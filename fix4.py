import os
import re

def fix_utils():
    path = 'app/utils.py'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix dict -> dict[str, Any] where missed
    content = content.replace('-> dict:', '-> dict[str, Any]:')
    content = content.replace('list[dict]', 'list[dict[str, Any]]')
    
    if 'from typing import Any' not in content:
        content = 'from typing import Any\n' + content
        
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

def fix_client():
    path = 'app/client.py'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Fix self._api_key types
    content = content.replace('self._api_key = api_key or os.getenv("BINANCE_API_KEY", "")', 'self._api_key: str = api_key or os.getenv("BINANCE_API_KEY", "")')
    content = content.replace('self._api_secret = api_secret or os.getenv("BINANCE_API_SECRET", "")', 'self._api_secret: str = api_secret or os.getenv("BINANCE_API_SECRET", "")')
    
    # Fix dict params
    content = content.replace('def _sign(self, params: dict) -> dict[str, Any]:', 'def _sign(self, params: dict[str, Any]) -> dict[str, Any]:')
    content = content.replace('params: dict = {}', 'params: dict[str, Any] = {}')
    
    # Fix Any returns by adding casts
    if 'from typing import Any' in content and 'cast' not in content:
        content = content.replace('from typing import Any', 'from typing import Any, cast')
        
    content = content.replace('return self._request("GET", "/fapi/v2/balance")', 'return cast(list[dict[str, Any]], self._request("GET", "/fapi/v2/balance"))')
    content = content.replace('return self._request("POST", "/fapi/v1/order", params=dict(kwargs))', 'return cast(dict[str, Any], self._request("POST", "/fapi/v1/order", params=dict(kwargs)))')
    content = content.replace('return self._request(\\n            "DELETE",\\n            "/fapi/v1/order",\\n            params={"symbol": symbol, "orderId": order_id},\\n        )', 'return cast(dict[str, Any], self._request(\\n            "DELETE",\\n            "/fapi/v1/order",\\n            params={"symbol": symbol, "orderId": order_id},\\n        ))')
    content = content.replace('return self._request("GET", "/fapi/v1/openOrders", params=params)', 'return cast(list[dict[str, Any]], self._request("GET", "/fapi/v1/openOrders", params=params))')

    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

def fix_orders():
    path = 'app/orders.py'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    content = content.replace('payload: dict = {', 'payload: dict[str, Any] = {')
    
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

def fix_cli():
    path = 'app/cli.py'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    content = content.replace('handler = _HANDLERS.get(args.command)', 'cmd_handler = _HANDLERS.get(args.command)')
    content = content.replace('if handler is None:', 'if cmd_handler is None:')
    content = content.replace('return handler(args)', 'return cmd_handler(args)')
    
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

fix_utils()
fix_client()
fix_orders()
fix_cli()
