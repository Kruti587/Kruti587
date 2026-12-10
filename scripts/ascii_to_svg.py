import html


def generate_svg(input_file, output_file):
    with open(input_file, "r", encoding="utf-8") as f:
        lines = [line.rstrip("\n") for line in f.readlines()]

    font_size = 11
    line_height = 15
    width = 900
    height = line_height * len(lines) + 10

    defs_elements = []
    text_elements = []

    for i, line in enumerate(lines):
        escaped = html.escape(line)
        y = (i + 1) * line_height

        duration = 0.28
        delay = i * 0.04

        defs_elements.append(
            f'  <clipPath id="clip{i}">\n'
            f'    <rect x="0" y="{y - line_height + 3}" width="0" height="{line_height}">\n'
            f'      <animate attributeName="width" from="0" to="{width}" dur="{duration}s" begin="{delay:.2f}s" fill="freeze" />\n'
            f'    </rect>\n'
            f'  </clipPath>\n'
        )

        text_elements.append(
            f'  <text x="10" y="{y}" fill="#A78BFA" font-family="Courier New, monospace" '
            f'font-size="{font_size}" letter-spacing="1" xml:space="preserve" '
            f'opacity="0" clip-path="url(#clip{i})">'
            f'<animate attributeName="opacity" from="0" to="1" dur="0.01s" begin="{delay:.2f}s" fill="freeze" />'
            f'{escaped}</text>\n'
        )

    svg_content = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" style="background:#0D1117">\n'
        f'<defs>\n{"".join(defs_elements)}</defs>\n'
        f'{"".join(text_elements)}'
        f'</svg>\n'
    )

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(svg_content)

    print(f"SVG saved to {output_file}")


if __name__ == "__main__":
    generate_svg("assets/ascii.txt", "assets/portrait.svg")
