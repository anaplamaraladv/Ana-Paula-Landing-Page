"""Publica apenas a edição vencida, sem antecipar textos da fila."""
import base64, json, os, re, zlib
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from xml.etree import ElementTree

BASE = 'https://www.anapaulaamaral.adv.br/'
ZONE = ZoneInfo('America/Sao_Paulo')
START = datetime(2026, 12, 21, 9, tzinfo=ZONE)

def publish(root, now, queue):
    if len(queue) != 7:
        raise ValueError('Fila incompleta')
    home = root / 'blog.html'
    index = home.read_text('utf8')
    sitemap = root / 'sitemap.xml'
    xml = sitemap.read_text('utf8')
    template = (root / 'blog/inss-spprev.html').read_text('utf8')
    for n, (slug, title, desc, body) in enumerate(queue):
        if now < START + timedelta(weeks=n):
            return
        if not re.fullmatch('[a-z0-9-]+', slug):
            raise ValueError('Endereço inválido')
        url = 'blog/' + slug + '.html'
        article = root / url
        if article.exists():
            if url not in index or BASE + url not in xml:
                raise ValueError('Publicação incompleta')
            continue
        if url in index or BASE + url in xml:
            raise ValueError('Link duplicado')
        day = now.date().isoformat()
        page = template.split('<h1>')[0].replace('blog/inss-spprev.html', url)
        page = re.sub('<title>.*?</title>', '<title>' + title + ' | Ana Paula Amaral Advocacia</title>', page)
        page = re.sub('<meta name="description".*?>', '<meta name="description" content="' + desc + '">', page)
        page += body.replace('16/12/2026', now.strftime('%d/%m/%Y')) + '\n\n    ' + template[template.index('<p><a class="botao"'):]
        key = '<div class="card pre-reveal">'
        card = f'{key}\n        <h3>{title}</h3>\n        <p>{desc}</p>\n        <a class="leia" href="{url}">Ler artigo</a>\n      </div>\n      '
        index = index.replace(key, card + key, 1)
        xml = re.sub(r'(blog.html</loc>\s*<lastmod>)[^<]+', lambda m:m[1]+day, xml)
        pos = xml.index('  <url>', xml.index('blog.html'))
        xml = xml[:pos] + f'  <url>\n    <loc>{BASE}{url}</loc>\n    <lastmod>{day}</lastmod>\n  </url>\n' + xml[pos:]
        ElementTree.fromstring(xml)
        if index.count(url)!=1 or xml.count(url)!=1 or page.count(BASE+url)!=1 or page.count('<h1>')!=1 or 'Fontes oficiais' not in page:
            raise ValueError('Falha de validação')
        article.write_text(page, encoding='utf8')
        home.write_text(index, encoding='utf8')
        sitemap.write_text(xml, encoding='utf8')
        return url

if __name__ == '__main__':
    queue = json.loads(zlib.decompress(base64.b64decode(os.environ['QUEUE'])))
    print(publish(Path('.'), datetime.now(ZONE), queue) or '')
