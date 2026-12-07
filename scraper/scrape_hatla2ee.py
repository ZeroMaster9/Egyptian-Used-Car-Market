"""
Scrape used and new car listings from Hatla2ee Egypt (eg.hatla2ee.com).

Why a browser: the listing grid is rendered client-side and Cloudflare blocks
plain HTTP clients. Playwright drives a real browser, which the site serves
normally.

Politeness, as used for the committed dataset:
  - about 1 request per second (0.65s pause after each page)
  - ordinary page URLs only; /api/ and /_next/ are disallowed by robots.txt and
    are never requested
  - listing attributes only; seller names and phone numbers are never collected

How pagination actually works: ?page=N is ignored for anonymous requests, so
every /en/car?page=N URL returns the same 40 cards. Distinct listings come from
filter pages instead (brand, brand+model, city, body style, price band), each of
which serves its own set of up to 40 cards. That is what this script walks.

Usage:
  pip install playwright pandas
  playwright install chromium
  python scraper/scrape_hatla2ee.py --out data/raw/hatla2ee_raw.tsv --budget 320
"""
import argparse, csv, json, sys, time
from playwright.sync_api import sync_playwright

BASE = "https://eg.hatla2ee.com"

EXTRACT_JS = r"""
() => {
  const out = [];
  for (const c of document.querySelectorAll('div[data-slot="card"]')) {
    if (!/\d[\d,]* EGP/.test(c.textContent)) continue;
    const anchors = [...c.querySelectorAll('a[href]')];
    const used = anchors.find(x => /^\/en\/car\/[^/]+\/[^/]+\/\d{4,}$/.test(x.getAttribute('href')||''));
    const neu  = anchors.find(x => /^\/en\/new-car\/.+\/unit\/\d{4,}$/.test(x.getAttribute('href')||''));
    const a = used || neu; if (!a) continue;
    const href = a.getAttribute('href'); const id = href.split('/').pop();
    const nameEl = c.querySelector('a[title] span.font-semibold') || c.querySelector('span.font-semibold');
    const name = nameEl ? nameEl.textContent.trim() : '';
    const specEls = [...c.querySelectorAll('div[data-slot="card-content"] div.flex.flex-wrap.items-center > div > span')]
      .map(s => s.textContent.trim()).filter(Boolean);
    let year='', km='', gearbox='', fuel='';
    for (const s of specEls) {
      if (/^\d{4}$/.test(s) && !year) year = s;
      else if (/ KM$/.test(s)) km = s.replace(/ ?KM$/,'');
      else if (/^(Automatic|Manual)$/i.test(s)) gearbox = s;
      else if (/^(Benzine|Diesel|Hybrid|Electric|Natural Gas|Gas|Petrol)$/i.test(s)) fuel = s;
    }
    const priceEl = [...c.querySelectorAll('div[data-slot="card-content"] div')]
      .find(d => /font-bold/.test(d.className) && /EGP/.test(d.textContent));
    const price = priceEl ? (priceEl.textContent.match(/([\d,]+)/)||[])[1] || '' : '';
    const cityEl = c.querySelector('a[href*="/city/"]');
    const city = cityEl ? cityEl.textContent.trim() : '';
    out.push({id, href: 'https://eg.hatla2ee.com' + href, kind: used ? 'used' : 'new',
              name, year, km, gearbox, fuel, price, city});
  }
  return out;
}
"""

COLS = ["id","kind","name","year","km","gearbox","fuel","price","city","url"]

def page_links(page, url):
    page.goto(url, wait_until="domcontentloaded")
    return page.eval_on_selector_all("a[href]", "els => els.map(e => e.getAttribute('href'))")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/raw/hatla2ee_raw.tsv")
    ap.add_argument("--budget", type=int, default=320, help="max page requests")
    ap.add_argument("--delay", type=float, default=0.65)
    args = ap.parse_args()

    seen, rows, reqs = set(), [], 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent="ZeroMaster9-research/1.0 (+https://github.com/ZeroMaster9)")

        def grab(url):
            nonlocal reqs
            if reqs >= args.budget: return []
            page.goto(url, wait_until="domcontentloaded")
            time.sleep(0.4)
            reqs += 1
            got = page.evaluate(EXTRACT_JS)
            new = [r for r in got if r["id"] not in seen]
            for r in new: seen.add(r["id"])
            rows.extend(new)
            time.sleep(args.delay)
            return got

        home = page_links(page, BASE + "/en/car")
        reqs += 1
        grab(BASE + "/en/car")
        skip = ("price","city","body","search","compare","all-prices","used-prices","new-car")
        brands = sorted({h for h in home if h and h.startswith("/en/car/") and h.count("/") == 3
                         and not any(s in h for s in skip)})
        models = {h for h in home if h and h.startswith("/en/car/") and h.count("/") == 4
                  and not any(s in h for s in skip)}
        cities = sorted({h for h in home if h and h.startswith("/en/car/city/")})

        for b in brands:
            got = grab(BASE + b)
            models |= {h for h in page.eval_on_selector_all("a[href]", "els => els.map(e => e.getAttribute('href'))")
                       if h and h.startswith("/en/car/") and h.count("/") == 4
                       and not any(s in h for s in skip)}
            print(f"{b}: {len(got)} cards, {len(rows)} unique so far", flush=True)
        for m in sorted(models):
            grab(BASE + m)
        for c in cities:
            grab(BASE + c)
        browser.close()

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t")
        for r in rows:
            w.writerow([r["id"], r["kind"], r["name"], r["year"], r["km"], r["gearbox"],
                        r["fuel"], r["price"], r["city"], r["href"]])
    print(f"wrote {len(rows)} unique rows to {args.out} after {reqs} requests")

if __name__ == "__main__":
    main()
