"""
Convert JavaScript evaluation functions from Stockfish Evaluation Guide to Python.
"""

import re
import json

def extract_functions_from_html(html_path):
    """Extract all function definitions from the HTML file."""
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Find all data.push() entries
    pattern = r'data\.push\(({[^}]+?"code":"[^"]*?"[^}]*?})\);'
    matches = re.findall(pattern, content, re.DOTALL)

    functions = []
    for match in matches:
        try:
            # Try to parse as JSON (won't work perfectly due to JS format)
            # Extract name and code manually
            name_match = re.search(r'"name":"([^"]*)"', match)
            code_match = re.search(r'"code":"((?:[^"\\]|\\.)*)"', match, re.DOTALL)

            if name_match and code_match:
                name = name_match.group(1)
                code = code_match.group(1)
                # Unescape the code
                code = code.replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')
                functions.append({'name': name, 'code': code})
        except Exception as e:
            print(f"Error parsing function: {e}")
            continue

    return functions


def convert_js_to_python(js_code, func_name):
    """Convert JavaScript code to Python."""

    # Start with the JS code
    py_code = js_code

    # Replace function signature
    py_code = re.sub(r'function \$\$\(([^)]*)\)', lambda m: f'def {sanitize_name(func_name)}({convert_params(m.group(1))})', py_code)

    # Convert variable declarations
    py_code = re.sub(r'\bvar\s+', '', py_code)

    # Convert null to None
    py_code = py_code.replace('null', 'None')

    # Convert true/false to True/False
    py_code = re.sub(r'\btrue\b', 'True', py_code)
    py_code = re.sub(r'\bfalse\b', 'False', py_code)

    # Convert logical operators
    py_code = re.sub(r'\s+&&\s+', ' and ', py_code)
    py_code = re.sub(r'\s+\|\|\s+', ' or ', py_code)
    py_code = re.sub(r'!([a-zA-Z_])', r'not \1', py_code)

    # Convert Math functions
    py_code = re.sub(r'Math\.max', 'max', py_code)
    py_code = re.sub(r'Math\.min', 'min', py_code)
    py_code = re.sub(r'Math\.abs', 'abs', py_code)
    py_code = re.sub(r'Math\.floor', 'int', py_code)

    # Convert integer operations (<< 0)
    py_code = re.sub(r'\(\(([^)]+)\)\s*<<\s*0\)', r'int(\1)', py_code)

    # Convert array indexing
    py_code = re.sub(r'\.length', '', py_code)

    # Convert function calls with $ prefix
    py_code = re.sub(r'\$([a-zA-Z_][a-zA-Z0-9_]*)', lambda m: sanitize_name(m.group(1)), py_code)

    # Convert board() calls to board_piece()
    py_code = re.sub(r'\bboard\(', 'board_piece(', py_code)

    # Convert sum() calls to sum_squares()
    py_code = re.sub(r'\bsum\(', 'sum_squares(', py_code)

    # Convert square.x and square.y
    py_code = re.sub(r'square\.x', 'chess.square_file(square)', py_code)
    py_code = re.sub(r'square\.y', 'chess.square_rank(square)', py_code)

    # Add proper indentation (basic version)
    lines = py_code.split('\n')
    indented_lines = []
    indent_level = 0

    for line in lines:
        stripped = line.strip()
        if not stripped:
            indented_lines.append('')
            continue

        # Decrease indent for closing braces
        if stripped.startswith('}'):
            indent_level = max(0, indent_level - 1)

        # Add indentation
        indented_lines.append('    ' * indent_level + stripped)

        # Increase indent after opening braces
        if stripped.endswith('{'):
            indent_level += 1

    py_code = '\n'.join(indented_lines)

    # Convert braces to Python syntax
    py_code = py_code.replace('{', ':')
    py_code = py_code.replace('}', '')
    py_code = re.sub(r';\s*$', '', py_code, flags=re.MULTILINE)

    return py_code


def sanitize_name(name):
    """Convert function name to Python-friendly format."""
    # Replace spaces with underscores
    name = name.lower().replace(' ', '_').replace('-', '_')
    # Remove special characters
    name = re.sub(r'[^a-z0-9_]', '', name)
    return name


def convert_params(params_str):
    """Convert JavaScript parameters to Python."""
    if not params_str.strip():
        return 'pos, square=None'

    params = [p.strip() for p in params_str.split(',')]
    py_params = []

    for param in params:
        if param == 'square':
            py_params.append('square=None')
        elif param == 'mg':
            py_params.append('mg=True')
        else:
            py_params.append(param)

    if 'pos' not in py_params:
        py_params.insert(0, 'pos')

    return ', '.join(py_params)


if __name__ == '__main__':
    html_path = 'stockfish_eval_guide.html'
    output_path = 'converted_functions.py'

    print("Extracting functions from HTML...")
    functions = extract_functions_from_html(html_path)
    print(f"Found {len(functions)} functions")

    print("\nConverting to Python...")
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('"""Auto-generated Python functions from Stockfish Evaluation Guide"""\n\n')
        f.write('import chess\n\n')

        for func in functions:
            name = func['name']
            code = func['code']

            print(f"Converting: {name}")

            try:
                py_code = convert_js_to_python(code, name)
                f.write(f'\n# {name}\n')
                f.write(py_code)
                f.write('\n\n')
            except Exception as e:
                print(f"Error converting {name}: {e}")
                f.write(f'\n# {name} - CONVERSION ERROR\n')
                f.write(f'# Original JS:\n# {code}\n\n')

    print(f"\nConversion complete! Output written to {output_path}")
