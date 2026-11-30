"""CatiGunes sitesinin GitHub Pages surumunu uretir (sunucusuz, sabit dosya).

Kaynak: ekip reposundaki uygulama/web/static/ (ozel repo). Veri: calisan yerel API'den (varsayilan
http://127.0.0.1:8000) JSON olarak dokulur. Asistan sorulari Render.daki catigunes-api sunucusuna gider (ASISTAN).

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
ASISTAN = "https://catigunes-api.onrender.com"  # Render adresi (catigunes-api reposu)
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
        shutil.rmtree(x, ignore_errors=True) if x.is_dir() else x.unlink()  # klasor acik kalmissa (Gezgin) ici bosaltilir
for x in KAYNAK.iterdir():
    if x.name == "tiles":
        continue
    shutil.copytree(x, HEDEF / x.name, dirs_exist_ok=True) if x.is_dir() else shutil.copy2(x, HEDEF / x.name)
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

# 3. sistem/app.js: /api yerine ../veri; asistan sorulari Render'daki sunucuya (ASISTAN)
app = HEDEF / "sistem" / "app.js"
degistir(app, 'async function getir(yol) {\n  const r = await fetch(yol);\n  if (!r.ok) throw new Error(yol + " → " + r.status);\n  return r.json();\n}',
         """// GitHub Pages surumu: veri ../veri/*.json dosyalarindan, asistan Render'daki sunucudan (araclar/pages_uret.py)
const STATIK = true;
const ASISTAN = "%s";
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
}""" % ASISTAN)
degistir(app, 'fetch("/api/sohbet", {', 'fetch(ASISTAN + "/api/sohbet", {')
degistir(app, "  sohbetGonder.disabled = true;\n  try {",
         """  sohbetGonder.disabled = true;
  // ucretsiz sunucu uyuyorsa ilk cevap gec gelir; kullanici beklemesi gerektigini bilsin
  const uyaniyor = setTimeout(() => bekleyen.insertAdjacentHTML("beforeend",
    `<small class="uyaniyor">${dl("Sunucu uyanıyor, ilk cevap bir dakika sürebilir…", "The server is waking up; the first answer can take a minute…")}</small>`), 8000);
  try {""")
degistir(app, "  } finally {\n    sohbetGonder.disabled = false;", "  } finally {\n    clearTimeout(uyaniyor);\n    sohbetGonder.disabled = false;")
degistir(app, "\nkarsilamaEkle();\n", """
karsilamaEkle();
// asistan bolumune yaklasilinca uyuyan sunucu onceden uyandirilir
new IntersectionObserver((g, o) => {
  if (g.some((x) => x.isIntersecting)) { o.disconnect(); fetch(ASISTAN + "/api/bolgeler").catch(() => {}); }
}, { rootMargin: "600px 0px" }).observe(document.getElementById("asistan"));
""")
css = HEDEF / "sistem" / "style.css"
css.write_text(css.read_text(encoding="utf-8") + "\n/* Pages surumu: sunucu uyanirken not */\n.uyaniyor { display: block; margin-top: 6px; font-size: 12px; color: #64748b; }\n", encoding="utf-8")
print("tamam:", HEDEF)
