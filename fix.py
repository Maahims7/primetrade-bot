import os
import re

def fix_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Fix dict -> dict[str, Any]
    content = content.replace('-> dict:', '-> dict[str, Any]:')
    content = content.replace('-> list[dict]:', '-> list[dict[str, Any]]:')
    
    # Add typing imports if needed
    if 'dict[str, Any]' in content and 'from typing import Any' not in content and 'import typing' not in content:
        content = 'from typing import Any\n' + content

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

for root, _, files in os.walk('app'):
    for file in files:
        if file.endswith('.py'):
            fix_file(os.path.join(root, file))
