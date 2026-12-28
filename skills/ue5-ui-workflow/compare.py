"""Measure screenshot drift. Only reads PNGs, never updates the baseline."""
from pathlib import Path
import argparse
import json


def measure(reference, candidate, tolerance=12):
    from PIL import Image, ImageChops, ImageStat
    if not 0 <= tolerance < 255:
        raise ValueError('Tolerance must be between 0 and 254')
    with Image.open(reference) as left, Image.open(candidate) as right:
        if left.size != right.size:
            raise ValueError(f'Extent changed from {left.size} to {right.size}')
        diff = ImageChops.difference(left.convert('RGB'), right.convert('RGB'))
        red, green, blue = diff.split()
        mask = ImageChops.lighter(red, ImageChops.lighter(green, blue))
        hist = mask.histogram()
        return dict(size=left.size, changed=sum(hist[tolerance+1:])/sum(hist),
                    mean_absolute_error=round(sum(ImageStat.Stat(diff).mean)/3, 3))


def compare(base, candidate, tolerance=12):
    files = sorted(Path(base).glob('*.png'))
    if not files:
        raise ValueError('No baseline frames')
    return {f.name: measure(f, Path(candidate)/f.name, tolerance) for f in files}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('baseline', type=Path)
    p.add_argument('candidate', type=Path)
    p.add_argument('--threshold', type=float, default=.02)
    p.add_argument('--tolerance', type=int, default=12)
    a = p.parse_args()
    result = compare(a.baseline, a.candidate, a.tolerance)
    print(json.dumps(result, indent=2))
    if any(v['changed'] > a.threshold for v in result.values()):
        raise SystemExit('Visual review required')
