import json
import os
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

USERNAME = 'matheusfsrco'
ASSETS = Path(__file__).resolve().parent.parent / 'assets'
COLORS = {'C#':'#178600','JavaScript':'#f1e05a','TypeScript':'#3178c6','HTML':'#e34c26','CSS':'#563d7c','Python':'#3572A5','Java':'#b07219','C':'#555555','Shell':'#89e051'}


def request(endpoint, **params):
    url = 'https://api.github.com' + endpoint
    if params:
        url += '?' + urlencode(params)
    req = Request(url, headers={
        'Accept': 'application/vnd.github+json',
        'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'],
        'User-Agent': 'Profile-Analytics',
        'X-GitHub-Api-Version': '2022-11-28',
    })
    with urlopen(req, timeout=30) as response:
        return json.load(response)


def get_repositories():
    repos = []
    page = 1
    while True:
        batch = request(f'/users/{USERNAME}/repos', type='owner', per_page=100, page=page)
        repos.extend(r for r in batch if not r['private'] and not r['fork'])
        if len(batch) < 100:
            return repos
        page += 1


def count(endpoint, query):
    data = request(endpoint, q=query, per_page=1)
    if data.get('incomplete_results'):
        raise RuntimeError('GitHub returned incomplete search results; keeping previous cards.')
    return data['total_count']


def header(title, subtitle):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="440" height="260" viewBox="0 0 440 260" role="img" aria-label="{escape(title)}">
<rect x="0.5" y="0.5" width="439" height="259" rx="12" fill="#0D1117" stroke="#30363D"/>
<g font-family="Segoe UI, Arial, sans-serif">
<text x="24" y="34" font-size="20" font-weight="bold" fill="#58A6FF">{escape(title)}</text>
<text x="24" y="56" font-size="11" fill="#8B949E">{escape(subtitle)}</text>
<path d="M24 69H416" stroke="#30363D"/>
'''


def generate_stats(repos):
    metrics = [
        ('Public commits', count('/search/commits', f'author:{USERNAME} is:public')),
        ('Pull requests', count('/search/issues', f'author:{USERNAME} type:pr is:public')),
        ('Issues created', count('/search/issues', f'author:{USERNAME} type:issue is:public')),
        ('Stars earned', sum(r['stargazers_count'] for r in repos)),
        ('Public repositories', len(repos)),
    ]
    svg = header('GitHub Statistics', 'Public activity · indexed commits')
    for i, (label, value) in enumerate(metrics):
        y = 100 + i * 32
        svg += f'<circle cx="29" cy="{y-4}" r="3" fill="#2DD4BF"/><text x="43" y="{y}" font-size="14" fill="#C9D1D9">{label}</text><text x="414" y="{y}" font-size="16" text-anchor="end" font-weight="bold" fill="#58A6FF">{value:,}</text>\n'
    return svg + '</g></svg>\n'


def generate_languages(repos):
    langs = Counter()
    for repo in repos:
        if repo['name'].lower() != USERNAME.lower():
            langs.update(request(f"/repos/{repo['full_name']}/languages"))
    total = sum(langs.values())
    svg = header('Most Used Languages', 'Public repositories · code distribution')
    if not total:
        svg += '<text x="220" y="140" text-anchor="middle" font-size="14" fill="#8B949E">No language data available yet.</text>'
    else:
        top = langs.most_common(5)
        remaining = total - sum(v for _, v in top)
        if remaining:
            top.append(('Other', remaining))
        x = 24
        for i, (lang, value) in enumerate(top):
            width = value / total * 392
            color = COLORS.get(lang, '#8B949E')
            y = 122 + i * 23
            svg += f'<rect x="{x:.3f}" y="85" width="{width:.3f}" height="10" fill="{color}"/><circle cx="29" cy="{y-4}" r="4" fill="{color}"/><text x="42" y="{y}" font-size="13" fill="#C9D1D9">{escape(lang)}</text><text x="414" y="{y}" font-size="13" text-anchor="end" fill="#C9D1D9">{value/total*100:.1f}%</text>\n'
            x += width
    return svg + '</g></svg>\n'


def main():
    repos = get_repositories()
    # Generate both cards before writing, so API failures preserve old cards.
    stats = generate_stats(repos)
    languages = generate_languages(repos)
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / 'github-stats.svg').write_text(stats, encoding='utf-8')
    (ASSETS / 'top-languages.svg').write_text(languages, encoding='utf-8')
    print('GitHub analytics generated successfully.')


if __name__ == '__main__':
    main()
