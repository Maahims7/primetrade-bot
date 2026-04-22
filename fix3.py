with open('app/client.py', 'r', encoding='utf-8') as f:
    content = f.read()
content = content.replace('except (ValueError, KeyError):\\n            raise BinanceAPIError(', 'except (ValueError, KeyError) as err:\\n            raise BinanceAPIError(').replace('status_code=response.status_code,\\n            )', 'status_code=response.status_code,\\n            ) from err')
with open('app/client.py', 'w', encoding='utf-8') as f:
    f.write(content)

with open('app/validators.py', 'r', encoding='utf-8') as f:
    content = f.read()
content = content.replace('except InvalidOperation:\\n        raise ValueError(', 'except InvalidOperation as err:\\n        raise ValueError(').replace('Quantity \'{quantity}\' is not a valid number.")', 'Quantity \'{quantity}\' is not a valid number.") from err').replace('Price \'{price}\' is not a valid number.")', 'Price \'{price}\' is not a valid number.") from err')
content = content.replace('except (TypeError, ValueError):\\n        raise ValueError(', 'except (TypeError, ValueError) as err:\\n        raise ValueError(').replace('Order ID \'{order_id}\' is not a valid integer."\\n        )', 'Order ID \'{order_id}\' is not a valid integer."\\n        ) from err')
with open('app/validators.py', 'w', encoding='utf-8') as f:
    f.write(content)

with open('app/cli.py', 'r', encoding='utf-8') as f:
    content = f.read()
content = content.replace('_HANDLERS = {', 'from typing import Callable\\n\\n_HANDLERS: dict[str, Callable[[argparse.Namespace], int]] = {')
with open('app/cli.py', 'w', encoding='utf-8') as f:
    f.write(content)
