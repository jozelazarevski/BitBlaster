import re

filepath = r"C:\Users\joze_\OneDrive\Desktop\Bit Blaster\playing_state.py"

with open(filepath, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Pattern: .render(SOMETHING, COLOR) where there's no "True" as second arg
# We need to add ", True" after the first argument of .render(
#
# The correct line 1872 already has: font.render(text, True, color)
# All others have: something.render(arg, color) and need: something.render(arg, True, color)

count = 0
fixed_lines = []

for i, line in enumerate(lines):
    lineno = i + 1
    # Skip line 1872 (already correct) and the docstring on 1862
    if lineno == 1872 or '.render(' not in line:
        fixed_lines.append(line)
        continue

    # Check if this line already has ", True," in the render call
    if ', True,' in line:
        fixed_lines.append(line)
        continue

    # Match pattern: .render(ARGS) where ARGS doesn't start with True
    # We need to find the .render( and insert True after the first comma
    # Strategy: find ".render(" then find the matching first comma after the first argument

    # Use regex to find .render( and insert True after first arg
    # The first arg can be a string literal, variable, or f-string
    # We want to add "True, " after the first comma following .render(

    # Pattern: .render(first_arg, rest) -> .render(first_arg, True, rest)
    new_line = re.sub(r'(\.render\([^,]+),', r'\1, True,', line, count=1)

    if new_line != line:
        count += 1
    fixed_lines.append(new_line)

with open(filepath, 'w', encoding='utf-8') as f:
    f.writelines(fixed_lines)

print(f"Fixed {count} lines")
