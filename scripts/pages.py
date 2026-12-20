"""Generate the public, server-free Pages entry point from the offline build."""
from pathlib import Path
from shutil import copyfile
from sys import argv
from urllib.parse import quote

def build(dest):
    root = Path(__file__).resolve().parents[1]
    page = (root/'PALIMPSEST.html').read_text('utf-8')
    icon = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#13223a"/><path d="M9 39l23 12 23-12" fill="none" stroke="#b0caff" stroke-width="5"/><path d="M9 29l23 12 23-12" fill="none" stroke="white" stroke-width="5"/><path d="M9 20L32 9l23 11-23 12Z" fill="#86a7ff"/></svg>'
    tags = (
        '<meta name="description" content="Compare financial disclosures side by side. See how a new baseline can change the growth rate, then trace both figures back to the original filings.">'
        '<meta name="author" content="Yessimkhan Seidikarim">'
        '<meta name="theme-color" content="#13223a">'
        '<meta name="referrer" content="no-referrer">'
        '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,' + quote(icon, safe='') + '">'
    )
    if page.count('</title><style>') != 1:
        raise ValueError('Unexpected offline page header')
    html = page.replace('</title><style>', '</title>'+tags+'<style>', 1)
    assert page == html.replace(tags, '', 1)
    dest.mkdir(parents=True, exist_ok=False)
    (dest/'index.html').write_text(html + '\n', encoding='utf-8')
    for name in ('Kaspi-Research-Note.pdf', 'Palimpsest-Demo.mp4'):
        copyfile(root/'docs'/name, dest/name)
    for name in ('README.md', 'source.html'):
        copyfile(root/'scripts'/'pages'/name, dest/name)
    (dest/'.nojekyll').touch()
    print('Wrote the public desk to', dest)

if __name__ == '__main__':
    if len(argv) != 2:
        raise SystemExit('Usage: python scripts/pages.py path-for-new-folder')
    build(Path(argv[1]))
