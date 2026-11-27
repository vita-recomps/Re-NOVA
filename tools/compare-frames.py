"""Measure registered regions in two Re:NOVA or reference captures.

Use frames with the same camera and field state. The measurements describe
the supplied regions. The caller decides which differences are expected.
"""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat


VITA_SIZE = (960, 544)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('current', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('--region', nargs=5, metavar=('NAME', 'LEFT', 'TOP', 'RIGHT', 'BOTTOM'),
                        action='append', required=True, help='Bounds in 960×544 Vita coordinates. Repeat for each region.')
    parser.add_argument('--sheet', type=Path, help='Write a labelled side-by-side image.')
    args = parser.parse_args()

    frames = []
    inputs = {}
    for label, path in [('current', args.current), ('reference', args.reference)]:
        with Image.open(path) as image:
            aspect = image.width / image.height
            if abs(aspect / (VITA_SIZE[0] / VITA_SIZE[1]) - 1) > 0.02:
                parser.error(f'{path}: crop the capture to the full gameplay viewport first')
            inputs[label] = {'path': str(path), 'size': image.size}
            frames.append(image.convert('RGB').resize(VITA_SIZE, Image.Resampling.LANCZOS))

    regions = {}
    for name, *coords in args.region:
        try:
            left, top, right, bottom = box = tuple(map(int, coords))
        except ValueError:
            parser.error(f'{name}: region bounds must be integers')
        if name in regions or not (0 <= left < right <= VITA_SIZE[0] and 0 <= top < bottom <= VITA_SIZE[1]):
            parser.error(f'{name}: duplicate region name or bounds outside the gameplay viewport')
        current, reference = (image.crop(box) for image in frames)
        delta = ImageChops.difference(current, reference)
        regions[name] = {
            'bounds': box,
            'current_mean_rgb': round(sum(ImageStat.Stat(current).mean) / 3, 4),
            'reference_mean_rgb': round(sum(ImageStat.Stat(reference).mean) / 3, 4),
            'mean_absolute_rgb_difference': round(sum(ImageStat.Stat(delta).mean) / 3, 4),
        }

    if args.sheet:
        width, height = VITA_SIZE
        sheet = Image.new('RGB', (width * 2, height + 22), '#1b1d20')
        draw = ImageDraw.Draw(sheet)
        for index, (label, image) in enumerate(zip(inputs, frames)):
            offset = index * width
            sheet.paste(image, (offset, 22))
            draw.text((offset + 5, 5), f"{label.title()} · {Path(inputs[label]['path']).name}", fill='white')
            for name, region in regions.items():
                left, top, right, bottom = region['bounds']
                draw.rectangle((offset + left, 22 + top, offset + right - 1, 21 + bottom), outline='#ffe680')
                draw.text((offset + left + 3, 24 + top), name, fill='#ffe680', stroke_width=1, stroke_fill='black')
        sheet.save(args.sheet)

    print(json.dumps({'captures': inputs, 'regions': regions}, indent=2))


if __name__ == '__main__':
    main()
