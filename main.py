from flask import Flask, abort
import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

app = Flask(__name__)

REGION_LIST = {
    'asia': 'Asia',
    'africa': 'Africa',
    'europe': 'Europe',
    'americas': 'Americas',
    'oceania': 'Oceania',
}

REGION_MAPS = {
    'asia': 'https://upload.wikimedia.org/wikipedia/commons/6/6e/Asia_location_map_vector.svg',
    'africa': 'https://upload.wikimedia.org/wikipedia/commons/8/86/Africa_%28orthographic_projection%29.svg',
    'europe': 'https://upload.wikimedia.org/wikipedia/commons/f/f7/Europe_laea_location_map.svg',
    'americas': 'https://upload.wikimedia.org/wikipedia/commons/d/dd/Americas_location_map_with_borders.svg',
    'oceania': 'https://upload.wikimedia.org/wikipedia/commons/1/12/Oceania_laea_location_map_%28%E2%88%92Hawaii%29.svg',
}

WORLD_MAP_URL = 'https://www.openstreetmap.org/export/embed.html?search=World'


def format_number(value):
    return f"{value:,}"


def build_country_map_url(country_name, zoom=8):
    return f"https://www.openstreetmap.org/export/embed.html?search={quote_plus(country_name)}&zoom={zoom}"


def escape_html(value):
    return str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;')


def fetch_country_data():
    api_url = 'https://restcountries.com/v3.1/all?fields=name,region,population'
    req = Request(api_url, headers={
        'User-Agent': 'Python Flask App',
        'Accept': 'application/json',
    })
    with urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode('utf-8'))


def build_region_links():
    return ''.join(
        f"<a class='nav-link' href='/{key}'>{name}</a>"
        for key, name in REGION_LIST.items()
    )


def render_page(page_title, subtitle, description, total_population, region_cards, map_image, top_rows, error_section):
    nav_links = build_region_links()
    html = f"""
    <!doctype html>
    <html lang="en">
      <head>
        <meta charset="utf-8">
        <title>{page_title}</title>
        <style>
          body {{
            margin: 0;
            font-family: Inter, Arial, sans-serif;
            min-height: 100vh;
            background: radial-gradient(circle at top left, rgba(255, 255, 255, 0.06), transparent 18%),
                        radial-gradient(circle at bottom right, rgba(255, 0, 120, 0.08), transparent 20%),
                        #000000;
            color: #f4f7ff;
            overflow-x: hidden;
            background-attachment: fixed;
          }}
          .page {{
            max-width: 1150px;
            margin: 0 auto;
            padding: 36px;
            position: relative;
            background: rgba(8, 8, 8, 0.95);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 28px;
            box-shadow: 0 50px 140px rgba(0, 0, 0, 0.72);
            overflow: hidden;
          }}
          .page::before {{
            content: '';
            position: absolute;
            inset: 0;
            background: radial-gradient(circle at 10% 15%, rgba(96, 227, 255, 0.18), transparent 20%),
                        radial-gradient(circle at 85% 10%, rgba(255, 0, 176, 0.12), transparent 18%),
                        radial-gradient(circle at 50% 95%, rgba(0, 255, 207, 0.10), transparent 22%);
            filter: blur(22px);
            pointer-events: none;
            animation: drift 24s ease-in-out infinite;
          }}
          .page::after {{
            content: '';
            position: absolute;
            inset: 0;
            background: linear-gradient(135deg, rgba(255,255,255,0.02), transparent 40%);
            pointer-events: none;
          }}
          @keyframes drift {{
            0% {{ transform: translate(0, 0); }}
            50% {{ transform: translate(18px, -12px); }}
            100% {{ transform: translate(0, 0); }}
          }}
          header {{
            text-align: center;
            margin-bottom: 28px;
            position: relative;
            z-index: 1;
          }}
          header h1 {{
            margin: 0;
            font-size: 3.2rem;
            letter-spacing: 1px;
            text-shadow: 0 10px 20px rgba(0, 0, 0, 0.3);
          }}
          header p {{
            font-size: 1.05rem;
            margin-top: 10px;
            color: #00ffff;
          }}
          .nav-bar {{
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 12px;
            margin: 24px 0;
            position: relative;
            z-index: 1;
          }}
          .nav-link {{
            display: inline-block;
            padding: 12px 20px;
            border-radius: 999px;
            border: 1px solid rgba(96, 227, 255, 0.45);
            color: #00ffff;
            text-decoration: none;
            background: rgba(14, 22, 34, 0.92);
            box-shadow: 0 18px 50px rgba(33, 205, 255, 0.18);
            transition: transform 0.25s ease, background 0.25s ease, box-shadow 0.25s ease;
          }}
          .nav-link:hover {{
            background: rgba(20, 34, 54, 0.98);
            transform: translateY(-3px);
            box-shadow: 0 28px 68px rgba(96, 227, 255, 0.24);
          }}
          .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 24px;
            margin-bottom: 30px;
            position: relative;
            z-index: 1;
          }}
          .card, .map-card {{
            background: rgba(12, 17, 28, 0.96);
            border: 1px solid rgba(96, 227, 255, 0.16);
            border-radius: 24px;
            padding: 26px;
            box-shadow: 0 34px 90px rgba(0, 0, 0, 0.30), inset 0 0 0 1px rgba(255, 255, 255, 0.02);
            backdrop-filter: blur(20px);
            transform: translateZ(0);
          }}
          .card h2, .map-card h2 {{
            margin-top: 0;
            color: #7de3ff;
            text-shadow: 0 0 18px rgba(125, 227, 255, 0.35);
          }}
          .stat-card {{
            padding: 18px;
            border-radius: 18px;
            margin-bottom: 14px;
            background: linear-gradient(135deg, rgba(50,180,255,0.12), rgba(14, 22, 34, 0.65));
            border: 1px solid rgba(96, 227, 255, 0.18);
            box-shadow: 0 14px 32px rgba(33, 205, 255, 0.12);
          }}
          .stat-card h3 {{
            margin: 0 0 8px;
            font-size: 1.1rem;
            color: #ff0080;
          }}
          .stat-card p {{
            margin: 0;
            font-size: 1.4rem;
            font-weight: 700;
            color: #e7faff;
          }}
          .map-card img, .map-card iframe {{
            width: 100%;
            height: 420px;
            border-radius: 18px;
            border: 1px solid rgba(125, 227, 255, 0.22);
            box-shadow: 0 26px 62px rgba(18, 104, 161, 0.35);
          }}
          .map-card iframe {{
            display: block;
          }}
          .country-preview {{
            margin-top: 18px;
            border: 1px solid rgba(178, 255, 255, 0.24);
            border-radius: 18px;
            padding: 18px;
            background: rgba(3, 14, 28, 0.92);
            box-shadow: inset 0 0 0 1px rgba(255,255,255,0.03);
            color: #e3f8ff;
          }}
          .country-preview h3 {{
            margin: 0 0 8px;
            font-size: 1.35rem;
            color: #98f2ff;
          }}
          .country-preview p {{
            margin: 0;
            color: #00ffff;
            line-height: 1.5;
          }}
          .country-preview {{
            animation: glowPulse 3.2s ease-in-out infinite;
          }}
          .country-row {{
            transition: background 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
            cursor: pointer;
          }}
          .country-row:hover, .country-row.active {{
            background: rgba(96, 227, 255, 0.14);
            transform: translateX(4px);
            box-shadow: 0 0 0 1px rgba(96, 227, 255, 0.30);
          }}
          @keyframes glowPulse {{
            0%, 100% {{ box-shadow: inset 0 0 0 1px rgba(178, 255, 255, 0.16); }}
            50% {{ box-shadow: inset 0 0 28px rgba(96, 227, 255, 0.20); }}
          }}
          table {{
            width: 100%;
            border-collapse: collapse;
            color: #ffffff;
          }}
          th, td {{
            text-align: left;
            padding: 12px 14px;
          }}
          th {{
            background: rgba(255, 255, 255, 0.08);
          }}
          tr:nth-child(even) {{
            background: rgba(255,255,255,0.05);
          }}
          .summary-number {{
            font-size: 2.6rem;
            margin: 0.5rem 0 0;
          }}
          .description {{
            margin: 10px 0 0;
            color: #00ffff;
            line-height: 1.6;
          }}
          .error {{
            margin-top: 18px;
            color: #ff7b7b;
            font-weight: 600;
          }}
          .legend {{
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
            margin-top: 16px;
          }}
          .legend span {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
          }}
          .legend .dot {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
            display: inline-block;
          }}
          .legend .asia {{ background: #ff8b72; }}
          .legend .africa {{ background: #76d6ff; }}
          .legend .europe {{ background: #c084fc; }}
          .legend .americas {{ background: #7ce3a5; }}
          .legend .oceania {{ background: #ffd56b; }}
          .footer {{
            text-align: center;
            margin-top: 30px;
            color: #b8c4f2;
          }}
        </style>
      </head>
      <body>
        <div class="page">
          <header>
            <h1>{page_title}</h1>
            <p>{subtitle}</p>
          </header>

          <div class="nav-bar">
            <a class='nav-link' href='/world'>World</a>
            {nav_links}
          </div>

          <div class="grid">
            <div class="card">
              <h2>Population summary</h2>
              <p class="summary-number">{format_number(total_population)}</p>
              <p class="description">{description}</p>
              {error_section}
            </div>
            <div class="card">
              <h2>Totals by region</h2>
              {region_cards}
            </div>
          </div>

          <div class="grid">
            <div class="map-card">
              <h2 id="map-title">Region map</h2>
              <iframe id="country-map" src="{map_image}" title="Region map" data-default-src="{map_image}" loading="lazy"></iframe>
              <div class="country-preview" id="country-preview">
                <h3>Hover a top country</h3>
                <p class="preview-meta">Population details appear when you hover over a country row.</p>
              </div>
            </div>
            <div class="card">
              <h2>Top population countries</h2>
              <table>
                <thead>
                  <tr><th>Country</th><th>Region</th><th>Population</th></tr>
                </thead>
                <tbody>
                  {top_rows}
                </tbody>
              </table>
            </div>
          </div>

          <div class="footer">Updated live from Rest Countries API.</div>
        </div>
        <script>
          document.querySelectorAll('.country-row').forEach(function(row) {{
            row.addEventListener('mouseenter', function() {{
              document.querySelectorAll('.country-row.active').forEach(function(activeRow) {{
                activeRow.classList.remove('active');
              }});
              row.classList.add('active');
              var country = row.dataset.country || 'Unknown';
              var region = row.dataset.region || 'Unknown';
              var population = row.dataset.population || '0';
              var mapUrl = row.dataset.map || document.getElementById('country-map').dataset.defaultSrc;
              var mapImage = document.getElementById('country-map');
              mapImage.src = mapUrl;
              document.getElementById('map-title').textContent = country + ' overview';
              document.querySelector('#country-preview h3').textContent = country;
              document.querySelector('.preview-meta').textContent = 'Region: ' + region + ' · Population: ' + population;
            }});
            row.addEventListener('mouseleave', function() {{
              row.classList.remove('active');
              var mapImage = document.getElementById('country-map');
              mapImage.src = mapImage.dataset.defaultSrc;
              document.getElementById('map-title').textContent = 'Region map';
              document.querySelector('#country-preview h3').textContent = 'Hover a top country';
              document.querySelector('.preview-meta').textContent = 'Population details appear when you hover over a country row.';
            }});
          }});
        </script>
      </body>
    </html>
    """
    return html


@app.route('/hello', methods=['GET'])
def hello_redirect():
    return '', 302, {'Location': '/world'}


@app.route('/world', methods=['GET'])
def world_dashboard():
    try:
        data = fetch_country_data()
    except (HTTPError, URLError, ValueError) as err:
        error_message = str(err)
        data = []
    else:
        error_message = None

    total_population = 0
    region_totals = {}
    countries = []

    for item in data:
        population = item.get('population', 0) or 0
        region = item.get('region') or 'Other'
        name = item.get('name', {}).get('common', 'Unknown')
        total_population += population
        region_totals[region] = region_totals.get(region, 0) + population
        countries.append({
            'name': name,
            'population': population,
            'region': region,
            'map_url': build_country_map_url(name),
        })

    region_cards = ''.join(
        f"<div class='stat-card'><h3>{region}</h3><p>{format_number(population)}</p></div>"
        for region, population in sorted(region_totals.items(), key=lambda x: x[1], reverse=True)
    )

    top_rows = ''.join(
        f"<tr class='country-row' data-country='{escape_html(country['name'])}' data-region='{escape_html(country['region'])}' data-population='{escape_html(format_number(country['population']))}' data-map='{escape_html(country['map_url'])}'><td>{escape_html(country['name'])}</td><td>{escape_html(country['region'])}</td><td>{format_number(country['population'])}</td></tr>"
        for country in sorted(countries, key=lambda x: x['population'], reverse=True)[:6]
    )

    description = 'Live summary generated from the Rest Countries API with regional totals, top countries, and an illustrated world map.'
    map_image = WORLD_MAP_URL
    error_section = f"<p class='error'>Unable to load dynamic data: {error_message}</p>" if error_message else ''

    return render_page(
        'World Population Dashboard',
        'Explore global population metrics and click any region to see regional detail.',
        description,
        total_population,
        region_cards,
        map_image,
        top_rows,
        error_section,
    )


@app.route('/<region_name>', methods=['GET'])
def region_dashboard(region_name):
    region_key = region_name.lower()
    if region_key not in REGION_LIST:
        abort(404)

    try:
        data = fetch_country_data()
    except (HTTPError, URLError, ValueError) as err:
        error_message = str(err)
        data = []
    else:
        error_message = None

    target_region = REGION_LIST[region_key]
    region_countries = []
    total_population = 0

    for item in data:
        population = item.get('population', 0) or 0
        region = item.get('region') or 'Other'
        if region != target_region:
            continue
        name = item.get('name', {}).get('common', 'Unknown')
        total_population += population
        region_countries.append({
            'name': name,
            'population': population,
            'region': region,
            'map_url': build_country_map_url(name, zoom=6),
        })

    region_cards = f"<div class='stat-card'><h3>{target_region}</h3><p>{format_number(total_population)}</p></div>"

    top_rows = ''.join(
        f"<tr class='country-row' data-country='{escape_html(country['name'])}' data-region='{escape_html(country['region'])}' data-population='{escape_html(format_number(country['population']))}' data-map='{escape_html(country['map_url'])}'><td>{escape_html(country['name'])}</td><td>{escape_html(country['region'])}</td><td>{format_number(country['population'])}</td></tr>"
        for country in sorted(region_countries, key=lambda x: x['population'], reverse=True)[:8]
    )

    description = f'Population details for {target_region}, including the largest countries by population in this region.'
    map_image = REGION_MAPS.get(region_key, WORLD_MAP_URL)
    error_section = f"<p class='error'>Unable to load dynamic data: {error_message}</p>" if error_message else ''

    return render_page(
        f'{target_region} Population Dashboard',
        f'Population dashboard for the {target_region} region.',
        description,
        total_population,
        region_cards,
        map_image,
        top_rows,
        error_section,
    )


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=9001)
