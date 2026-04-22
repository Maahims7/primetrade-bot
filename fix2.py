import os
import re

def fix_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Add 'from exc' to raises inside except blocks that have 'as exc:'
    # This is a bit tricky with regex, let's just do it cleanly where needed
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if 'raise ' in line and 'from ' not in line:
            # Check backwards to see if we are in an except block
            # Actually, much simpler: just append 'from exc' to all raises in these specific files!
            pass

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

