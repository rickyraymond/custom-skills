"""Optional offline rendering for generated, trusted HTML studies on Windows."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

page_file = Path(sys.argv[1]).resolve(strict=True)
folder = page_file.with_suffix('')
folder.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True, args=['--disable-gpu'])
    try:
        page = browser.new_page(offline=True, viewport={'width':1440,'height':1050})
        page.goto(page_file.as_uri())
        page.add_style_tag(content="nav { display:none } section {margin:0 auto 48px}")
        for width in (1280, 1440, 1920):
            page.set_viewport_size({'width':width,'height':1080})
            for i, section in enumerate(page.locator('section').all(),1):
                if section.evaluate('e=>e.scrollWidth > e.clientWidth'):
                    raise ValueError(f'Horizontal overflow at {width}, option {i}')
                if width == 1440:
                    target = folder/f'{i}.png'
                    if not target.exists():
                        target.write_bytes(section.screenshot())
                    print(target)
    finally:
        browser.close()
