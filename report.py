import os
from datetime import datetime
import pytz
import yfinance as yf


def scarica_serie(simbolo):
    try:
        df = yf.Ticker(simbolo).history(period="3mo")
        if df is None or df.empty or "Close" not in df:
            return None
        serie = df["Close"].dropna()
        return serie if len(serie) >= 2 else None
    except Exception:
        return None


def analizza_asset(simbolo, decimali=2, suffisso="", serie_precaricata=None):
    try:
        serie = serie_precaricata if serie_precaricata is not None else scarica_serie(simbolo)
        if serie is None or len(serie) < 2:
            return {
                "ok": False,
                "serie": None,
                "prezzo": None,
                "var": None,
                "prezzo_str": "N/D",
                "var_str": "N/D",
            }
        attuale = float(serie.iloc[-1])
        ieri = float(serie.iloc[-2])
        var_giorno = ((attuale - ieri) / ieri) * 100 if ieri != 0 else 0.0
        return {
            "ok": True,
            "serie": serie,
            "prezzo": attuale,
            "var": var_giorno,
            "prezzo_str": f"{attuale:,.{decimali}f}{suffisso}",
            "var_str": f"{var_giorno:+.2f}%",
        }
    except Exception:
        return {
            "ok": False,
            "serie": None,
            "prezzo": None,
            "var": None,
            "prezzo_str": "N/D",
            "var_str": "N/D",
        }


def allinea_serie(serie_a, serie_b):
    if serie_a is None or serie_b is None:
        return None
    s_a = serie_a.copy()
    s_b = serie_b.copy()
    if getattr(s_a.index, "tz", None) is not None:
        s_a.index = s_a.index.tz_localize(None)
    if getattr(s_b.index, "tz", None) is not None:
        s_b.index = s_b.index.tz_localize(None)
    s_a.index = s_a.index.normalize()
    s_b.index = s_b.index.normalize()

    df = s_a.to_frame(name="a").join(s_b.to_frame(name="b"), how="inner").dropna()
    df = df[df["b"] != 0]
    return df if len(df) >= 2 else None


def calcola_rapporto_us500(
    formula,
    nome_b,
    spiegazione,
    serie_sp,
    serie_b,
    moltiplicatore=1.0,
    decimali_val=1,
    prefisso_b="$",
    decimali_b=2,
):
    fallback = {
        "formula": formula,
        "valore_str": "N/D",
        "var_str": "N/D",
        "prezzo_b_str": "N/D",
        "forza_label": "N/D",
        "forza_tipo": "neutral",
        "spiegazione": spiegazione,
    }
    try:
        df = allinea_serie(serie_sp, serie_b)
        if df is None:
            return fallback

        rapporto = (df["a"] / df["b"]) * moltiplicatore
        oggi = float(rapporto.iloc[-1])
        ieri = float(rapporto.iloc[-2])
        diff_pt = oggi - ieri
        diff_pct = ((oggi - ieri) / ieri) * 100 if ieri != 0 else 0.0
        prezzo_b = float(df["b"].iloc[-1])

        if abs(diff_pct) < 0.05:
            forza_label = "= Equilibrio"
            forza_tipo = "neutral"
        elif diff_pct > 0:
            forza_label = "▲ Forza US500"
            forza_tipo = "up"
        else:
            forza_label = f"▼ Forza {nome_b}"
            forza_tipo = "down"

        return {
            "formula": formula,
            "valore_str": f"{oggi:.{decimali_val}f}",
            "var_str": f"{diff_pt:+.{decimali_val}f} ({diff_pct:+.2f}%)",
            "prezzo_b_str": f"{prefisso_b}{prezzo_b:,.{decimali_b}f}",
            "forza_label": forza_label,
            "forza_tipo": forza_tipo,
            "spiegazione": spiegazione,
        }
    except Exception:
        return fallback


def calcola_spread_etf(
    coppia,
    nome_a,
    nome_b,
    spiegazione,
    serie_a,
    serie_b,
    decimali_val=2,
):
    fallback = {
        "coppia": coppia,
        "valore_str": "N/D",
        "var_pct_str": "N/D",
        "var_pt_str": "N/D",
        "forza_label": "N/D",
        "forza_tipo": "neutral",
        "spiegazione": spiegazione,
    }
    try:
        df = allinea_serie(serie_a, serie_b)
        if df is None:
            return fallback

        spread = df["a"] / df["b"]
        oggi = float(spread.iloc[-1])
        ieri = float(spread.iloc[-2])
        diff_pt = oggi - ieri
        diff_pct = ((oggi - ieri) / ieri) * 100 if ieri != 0 else 0.0

        if abs(diff_pct) < 0.05:
            forza_label = "= Equilibrio"
            forza_tipo = "neutral"
        elif diff_pct > 0:
            forza_label = f"▲ Forza {nome_a}"
            forza_tipo = "up"
        else:
            forza_label = f"▼ Forza {nome_b}"
            forza_tipo = "down"

        return {
            "coppia": coppia,
            "valore_str": f"{oggi:.{decimali_val}f}".replace(".", ","),
            "var_pct_str": f"{diff_pct:+.2f}%".replace(".", ","),
            "var_pt_str": f"{diff_pt:+.{decimali_val}f}".replace(".", ","),
            "forza_label": forza_label,
            "forza_tipo": forza_tipo,
            "spiegazione": spiegazione,
        }
    except Exception:
        return fallback


def badge_stile(tipo):
    if tipo == "up":
        return ("#e6f4ea", "#137333")
    if tipo == "down":
        return ("#fce8e6", "#c5221f")
    return ("#f1f5f9", "#475569")


# Base S&P 500 e asset principali
sp500 = analizza_asset("^GSPC", 2, " pt")
nasdaq = analizza_asset("^NDX", 1, " pt")
btc = analizza_asset("BTC-USD", 2, " $")
oro = analizza_asset("GC=F", 2, " $")
vix = analizza_asset("^VIX", 2, " pt")

# Titoli singoli per rapporti US500
s_goog = scarica_serie("GOOG")
s_nvda = scarica_serie("NVDA")
s_amzn = scarica_serie("AMZN")
s_msft = scarica_serie("MSFT")

rapporti_us500 = [
    calcola_rapporto_us500(
        "US500/XAUUSD*10", "Oro",
        "Sale = S&P 500 batte l'Oro; scende = forza Oro",
        sp500["serie"], oro["serie"], moltiplicatore=10.0, decimali_val=1, prefisso_b="$", decimali_b=2
    ),
    calcola_rapporto_us500(
        "US500/BTCUSD*100", "BTC",
        "Sale = S&P 500 batte Bitcoin; scende = forza Bitcoin",
        sp500["serie"], btc["serie"], moltiplicatore=100.0, decimali_val=1, prefisso_b="$", decimali_b=2
    ),
    calcola_rapporto_us500(
        "US500/GOOG", "GOOG",
        "Sale = S&P 500 batte Alphabet; scende = forza GOOG",
        sp500["serie"], s_goog, moltiplicatore=1.0, decimali_val=1, prefisso_b="$", decimali_b=2
    ),
    calcola_rapporto_us500(
        "US500/NVDA", "NVDA",
        "Sale = S&P 500 batte Nvidia; scende = forza NVDA",
        sp500["serie"], s_nvda, moltiplicatore=1.0, decimali_val=1, prefisso_b="$", decimali_b=2
    ),
    calcola_rapporto_us500(
        "US500/AMZN", "AMZN",
        "Sale = S&P 500 batte Amazon; scende = forza AMZN",
        sp500["serie"], s_amzn, moltiplicatore=1.0, decimali_val=1, prefisso_b="$", decimali_b=2
    ),
    calcola_rapporto_us500(
        "US500/MSFT", "MSFT",
        "Sale = S&P 500 batte Microsoft; scende = forza MSFT",
        sp500["serie"], s_msft, moltiplicatore=1.0, decimali_val=1, prefisso_b="$", decimali_b=2
    ),
    calcola_rapporto_us500(
        "US500/US100*100", "US100",
        "Sale = S&P 500 batte Nasdaq 100; scende = forza US100",
        sp500["serie"], nasdaq["serie"], moltiplicatore=100.0, decimali_val=1, prefisso_b="", decimali_b=1
    ),
]

# ETF per sezione SPREAD
etf_simboli = ["XLY", "XLP", "SMH", "SOXX", "RSP", "SPY", "XLE", "XLF", "XLU", "XLI", "XLK"]
serie_etf = {sim: scarica_serie(sim) for sim in etf_simboli}

spread_etf = [
    calcola_spread_etf(
        "XLY/XLP", "XLY", "XLP",
        "Consumi discrezionali vs beni base: sale = forza consumi/rischio (XLY)",
        serie_etf["XLY"], serie_etf["XLP"]
    ),
    calcola_spread_etf(
        "SMH/SOXX", "SMH", "SOXX",
        "Semiconduttori VanEck vs iShares: sale = forza SMH",
        serie_etf["SMH"], serie_etf["SOXX"]
    ),
    calcola_spread_etf(
        "RSP/SPY", "RSP", "SPY",
        "S&P 500 Equal Weight vs S&P 500: sale = mercato più ampio (RSP)",
        serie_etf["RSP"], serie_etf["SPY"]
    ),
    calcola_spread_etf(
        "XLE/SPY", "XLE", "SPY",
        "Energia vs S&P 500: sale = forza petrolio/energia (XLE)",
        serie_etf["XLE"], serie_etf["SPY"]
    ),
    calcola_spread_etf(
        "SOXX/SPY", "SOXX", "SPY",
        "Semiconduttori iShares vs S&P 500: sale = forza chip (SOXX)",
        serie_etf["SOXX"], serie_etf["SPY"]
    ),
    calcola_spread_etf(
        "SMH/SPY", "SMH", "SPY",
        "Semiconduttori VanEck vs S&P 500: sale = forza chip (SMH)",
        serie_etf["SMH"], serie_etf["SPY"]
    ),
    calcola_spread_etf(
        "XLF/XLU", "XLF", "XLU",
        "Finanziari vs Utilities: sale = forza banche/ciclo (XLF)",
        serie_etf["XLF"], serie_etf["XLU"]
    ),
    calcola_spread_etf(
        "XLI/XLU", "XLI", "XLU",
        "Industriali vs Utilities: sale = forza industriali (XLI)",
        serie_etf["XLI"], serie_etf["XLU"]
    ),
    calcola_spread_etf(
        "XLK/XLU", "XLK", "XLU",
        "Tecnologia vs Utilities: sale = forza tech (XLK)",
        serie_etf["XLK"], serie_etf["XLU"]
    ),
]

tz_italia = pytz.timezone("Europe/Rome")
ora_attuale = datetime.now(tz_italia).strftime("%d/%m/%Y %H:%M")
base_sp500_str = f"{sp500['prezzo']:,.2f}" if sp500["ok"] else "N/D"
vix_str = f"{vix['prezzo']:.2f} ({vix['var_str']})" if vix["ok"] else "N/D"

righe_us500_html = []
for r in rapporti_us500:
    bg, fg = badge_stile(r["forza_tipo"])
    righe_us500_html.append(f"""
    <tr>
      <td class="col-formula">{r['formula']}</td>
      <td class="num bold">{r['valore_str']}</td>
      <td class="num" style="color:{fg};">{r['var_str']}</td>
      <td class="num">{r['prezzo_b_str']}</td>
      <td class="center"><span class="badge" style="background:{bg};color:{fg};">{r['forza_label']}</span></td>
      <td class="desc">{r['spiegazione']}</td>
    </tr>
    """)

righe_spread_html = []
for s in spread_etf:
    bg, fg = badge_stile(s["forza_tipo"])
    righe_spread_html.append(f"""
    <tr>
      <td class="col-formula">{s['coppia']}</td>
      <td class="num bold">{s['valore_str']}</td>
      <td class="num" style="color:{fg};">{s['var_pct_str']}</td>
      <td class="num" style="color:{fg};">{s['var_pt_str']}</td>
      <td class="center"><span class="badge" style="background:{bg};color:{fg};">{s['forza_label']}</span></td>
      <td class="desc">{s['spiegazione']}</td>
    </tr>
    """)

html_finale = f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Report Tecnico Forza Relativa</title>
  <style>
    body {{
      margin: 0;
      padding: 16px;
      background: #0f172a;
      color: #e2e8f0;
      font-family: Arial, Helvetica, sans-serif;
    }}
    .wrap {{
      max-width: 980px;
      margin: 0 auto;
      background: #111827;
      border: 1px solid #1f2937;
      border-radius: 10px;
      padding: 20px;
    }}
    h1 {{
      margin: 0;
      font-size: 20px;
      color: #f8fafc;
    }}
    .meta {{
      margin-top: 6px;
      font-size: 13px;
      color: #94a3b8;
    }}
    h2 {{
      margin: 24px 0 10px 0;
      font-size: 15px;
      color: #f8fafc;
      border-left: 4px solid #22c55e;
      padding-left: 10px;
    }}
    .table-box {{
      overflow-x: auto;
      border: 1px solid #1f2937;
      border-radius: 8px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      background: #111827;
    }}
    th {{
      background: #1e293b;
      color: #cbd5e1;
      font-size: 11px;
      text-transform: uppercase;
      padding: 10px;
      text-align: left;
      white-space: nowrap;
    }}
    th.num, td.num {{ text-align: right; white-space: nowrap; }}
    th.center, td.center {{ text-align: center; white-space: nowrap; }}
    td {{
      padding: 9px 10px;
      border-bottom: 1px solid #1f2937;
      vertical-align: middle;
    }}
    .col-formula {{
      font-weight: 700;
      color: #f8fafc;
      white-space: nowrap;
    }}
    .bold {{ font-weight: 700; }}
    .desc {{
      color: #cbd5e1;
      font-size: 12px;
      min-width: 220px;
    }}
    .badge {{
      display: inline-block;
      padding: 3px 8px;
      border-radius: 12px;
      font-size: 11px;
      font-weight: 700;
    }}
    .footer {{
      margin-top: 16px;
      font-size: 12px;
      color: #94a3b8;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Report Rapporti US500 &amp; Spread ETF</h1>
    <div class="meta">Aggiornamento: <strong>{ora_attuale}</strong> (ora italiana) &bull; Base S&amp;P 500 (^GSPC): <strong>{base_sp500_str}</strong> &bull; VIX: <strong>{vix_str}</strong></div>

    <h2>Report Rapporti US500 (Forza Relativa)</h2>
    <div class="table-box">
      <table>
        <thead>
          <tr>
            <th>Formula</th>
            <th class="num">Valore</th>
            <th class="num">Var. vs Ieri</th>
            <th class="num">Prezzo Asset</th>
            <th class="center">Forza</th>
            <th>Lettura Rapida</th>
          </tr>
        </thead>
        <tbody>
          {"".join(righe_us500_html)}
        </tbody>
      </table>
    </div>

    <h2>Spread ETF Settoriali &amp; Ampiezza</h2>
    <div class="table-box">
      <table>
        <thead>
          <tr>
            <th>Coppia</th>
            <th class="num">Valore</th>
            <th class="num">Var. %</th>
            <th class="num">Diff.</th>
            <th class="center">Forza</th>
            <th>Cosa Significa &amp; Dove Sta la Forza</th>
          </tr>
        </thead>
        <tbody>
          {"".join(righe_spread_html)}
        </tbody>
      </table>
    </div>

    <div class="footer">
      Regola: rapporto/spread in rialzo (verde) = forza del primo elemento; in calo (rosso) = forza del secondo elemento.
    </div>
  </div>
</body>
</html>
"""

os.makedirs("docs", exist_ok=True)
with open("docs/index.html", "w", encoding="utf-8") as f:
    f.write(html_finale)

print("Pagina docs/index.html generata con successo!")
