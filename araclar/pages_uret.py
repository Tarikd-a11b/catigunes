"""CatiGunes sitesinin GitHub Pages surumunu uretir (sunucusuz, sabit dosya).

Kaynak: ekip reposundaki uygulama/web/static/ (ozel repo). Veri: calisan yerel API'den (varsayilan
http://127.0.0.1:8000) JSON olarak dokulur. Asistan sunucu + API anahtari istedigi icin Pages'te kapali.

Kullanim (yerel sunucu acikken):  python araclar/pages_uret.py
"""
import json
import shutil
import sys
import urllib.request
from pathlib import Path

HEDEF = Path(__file__).resolve().parent.parent
KAYNAK = Path(r"C:\Users\dmrta\Desktop\Projeler\CatiGunes_Ortak\uygulama\web\static")
API = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
KORU = {".git", "araclar", "README.md", ".nojekyll"}


def al(yol):
    with urllib.request.urlopen(API + yol, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def yaz(yol, veri):
    p = HEDEF / "veri" / yol
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(veri, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def degistir(p, a, b):
    s = p.read_text(encoding="utf-8")
    assert s.count(a) == 1, (p.name, a[:70], s.count(a))
    p.write_text(s.replace(a, b), encoding="utf-8")


# 1. site dosyalari (eski cikti silinir, araclar/README/.git kalir)
for x in HEDEF.iterdir():
    if x.name not in KORU:
        shutil.rmtree(x) if x.is_dir() else x.unlink()
for x in KAYNAK.iterdir():
    if x.name == "tiles":
        continue
    (shutil.copytree if x.is_dir() else shutil.copy2)(x, HEDEF / x.name)
(HEDEF / ".nojekyll").write_text("", encoding="utf-8")

# 2. veri
for ad in ["bolgeler", "ozet", "analiz", "catilar"]:
    yaz(f"{ad}.json", al(f"/api/{ad}"))
idler = [f["properties"]["cati_id"] for f in al("/api/catilar")["features"]]
for i in idler:
    yaz(f"catilar/{i}.json", al(f"/api/catilar/{i}"))
for olcut in ["npv", "npv_kwp", "uretim"]:
    for grup in ["", "sanayi", "kamu"]:
        yaz(f"siralama_{olcut}_{grup or 'hepsi'}.json", al(f"/api/siralama?olcut={olcut}&limit=200" + (f"&grup={grup}" if grup else "")))
print("veri:", len(idler), "cati")

# 3. sistem/app.js: /api yerine ../veri, asistan kapali
app = HEDEF / "sistem" / "app.js"
degistir(app, 'async function getir(yol) {\n  const r = await fetch(yol);\n  if (!r.ok) throw new Error(yol + " → " + r.status);\n  return r.json();\n}',
         '''// GitHub Pages surumu: sunucu yok, veri ../veri/*.json dosyalarindan (araclar/pages_uret.py)
const STATIK = true;
async function getir(yol) {
  const u = new URL(yol, "http://x");
  const ad = u.pathname.replace(/^\\/api\\//, "");
  const dosya = ad === "siralama"
    ? `siralama_${u.searchParams.get("olcut") || "npv"}_${u.searchParams.get("grup") || "hepsi"}`
    : ad;
  const r = await fetch(`../veri/${dosya}.json`);
  if (!r.ok) throw new Error(yol + " → " + r.status);
  const j = await r.json();
  return ad === "siralama" ? j.slice(0, Number(u.searchParams.get("limit") || 10)) : j;
}''')
degistir(app, "\nkarsilamaEkle();\n", '''
if (STATIK) {
  // asistan sunucu ve API anahtari ister; Pages surumunde kapali
  mesajEkle("asistan", dl(`<p>Asistan bu çevrimiçi sürümde kapalı: soruları cevaplamak için sunucu ve yapay zekâ anahtarı gerekiyor.
    Canlı demoda veritabanına doğal dille soru sorulabiliyor ve cevaptaki çatılar yandaki haritada gösteriliyor.</p>
    <p>Haritayı, öncelik listesini, analiz panosunu ve NPV hesabını bu sayfada kullanabilirsiniz.</p>`,
    `<p>The assistant is off in this online version: answering questions needs a server and an AI key.
    In the live demo you can ask the database questions in plain language and the roofs in the answer appear on the map next to it.</p>
    <p>The map, priority list, analysis board and NPV calculation all work on this page.</p>`));
  ["sohbet-form", "hazir-sorular", "sohbet-temizle"].forEach((id) => { const e = document.getElementById(id); if (e) e.hidden = true; });
  document.querySelector(".sohbet-not")?.setAttribute("hidden", "");
} else karsilamaEkle();
''')
css = HEDEF / "sistem" / "style.css"
css.write_text(css.read_text(encoding="utf-8") + "\n/* Pages surumu: gizlenen asistan parcalari */\n#sohbet-form[hidden], #hazir-sorular[hidden], #sohbet-temizle[hidden], .sohbet-not[hidden] { display: none !important; }\n", encoding="utf-8")
print("tamam:", HEDEF)
