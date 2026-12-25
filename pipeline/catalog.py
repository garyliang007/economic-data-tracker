"""Every series the site shows. Add a line here and it appears on the site.

Fields: id, name, region, group, source, code, unit, freq, plus
  calc  how the published numbers become the shown ones:
        None | 'yoy' | 'mom' | 'diff' | a number to multiply by
  dec   decimals shown
  kind  'price' marks market prices, whose moves are shown in percent
"""
S = []


def add(id, name, region, group, source, code, unit, freq, calc=None, dec=1, kind=None, note=""):
    S.append(dict(id=id, name=name, region=region, group=group, source=source, code=code,
                  unit=unit, freq=freq, calc=calc, dec=dec, kind=kind, note=note))


# ---------- Commodities ----------
def daily(id, name, group, code, unit, dec=2, freq="D"):
    add(id, name, "commodities", group, "fred", code, unit, freq, None, dec, "price")


daily("brent", "Brent crude oil", "Energy", "DCOILBRENTEU", "USD/barrel")
daily("wti", "WTI crude oil", "Energy", "DCOILWTICO", "USD/barrel")
daily("natgas-us", "Natural gas, Henry Hub", "Energy", "DHHNGSP", "USD/MMBtu")
daily("gasoline", "Gasoline, US Gulf Coast", "Energy", "DGASUSGULF", "USD/gallon", 3)
daily("heating-oil", "Heating oil, New York", "Energy", "DHOILNYH", "USD/gallon", 3)
daily("propane", "Propane, Mont Belvieu", "Energy", "DPROPANEMBTX", "USD/gallon", 3)

# World Bank Pink Sheet: the code is the start of the column heading.
for id, name, group, code, unit, dec in [
    ("natgas-eu", "Natural gas, Europe", "Energy", "Natural gas, Europe", "USD/MMBtu", 2),
    ("lng-japan", "Liquefied natural gas, Japan", "Energy", "Liquefied natural gas, Japan", "USD/MMBtu", 2),
    ("coal-aus", "Coal, Australian", "Energy", "Coal, Australian", "USD/tonne", 1),
    ("gold", "Gold", "Precious metals", "Gold", "USD/troy oz", 0),
    ("silver", "Silver", "Precious metals", "Silver", "USD/troy oz", 2),
    ("platinum", "Platinum", "Precious metals", "Platinum", "USD/troy oz", 0),
    ("copper", "Copper", "Industrial metals", "Copper", "USD/tonne", 0),
    ("aluminium", "Aluminium", "Industrial metals", "Aluminum", "USD/tonne", 0),
    ("iron-ore", "Iron ore", "Industrial metals", "Iron ore, cfr spot", "USD/tonne", 1),
    ("nickel", "Nickel", "Industrial metals", "Nickel", "USD/tonne", 0),
    ("zinc", "Zinc", "Industrial metals", "Zinc", "USD/tonne", 0),
    ("lead", "Lead", "Industrial metals", "Lead", "USD/tonne", 0),
    ("tin", "Tin", "Industrial metals", "Tin", "USD/tonne", 0),
    ("wheat", "Wheat, US hard red winter", "Grains and oilseeds", "Wheat, US HRW", "USD/tonne", 1),
    ("maize", "Corn", "Grains and oilseeds", "Maize", "USD/tonne", 1),
    ("rice", "Rice, Thai 5%", "Grains and oilseeds", "Rice, Thai 5%", "USD/tonne", 0),
    ("soybeans", "Soybeans", "Grains and oilseeds", "Soybeans", "USD/tonne", 0),
    ("soybean-oil", "Soybean oil", "Grains and oilseeds", "Soybean oil", "USD/tonne", 0),
    ("palm-oil", "Palm oil", "Grains and oilseeds", "Palm oil", "USD/tonne", 0),
    ("coffee", "Coffee, arabica", "Softs and livestock", "Coffee, Arabica", "USD/kg", 2),
    ("coffee-robusta", "Coffee, robusta", "Softs and livestock", "Coffee, Robusta", "USD/kg", 2),
    ("cocoa", "Cocoa", "Softs and livestock", "Cocoa", "USD/kg", 2),
    ("sugar", "Sugar, world", "Softs and livestock", "Sugar, world", "USD/kg", 3),
    ("cotton", "Cotton", "Softs and livestock", "Cotton, A Index", "USD/kg", 2),
    ("rubber", "Rubber, TSR20", "Softs and livestock", "Rubber, TSR20", "USD/kg", 2),
    ("beef", "Beef", "Softs and livestock", "Beef", "USD/kg", 2),
    ("urea", "Urea", "Fertilisers", "Urea", "USD/tonne", 0),
    ("dap", "DAP", "Fertilisers", "DAP", "USD/tonne", 0),
]:
    add(id, name, "commodities", group, "worldbank", code, unit, "M", None, dec, "price",
        "Monthly average price.")


# ---------- United States ----------
def us(id, name, group, code, unit, freq, calc=None, dec=1, kind=None, note=""):
    add("us-" + id, name, "us", group, "fred", code, unit, freq, calc, dec, kind, note)


us("gdp-qoq", "GDP growth, annualised quarterly", "Growth", "A191RL1Q225SBEA", "%", "Q")
us("gdp-yoy", "GDP growth, annual", "Growth", "GDPC1", "%", "Q", "yoy")
us("gdp", "GDP, current prices", "Growth", "GDP", "USD bn", "Q", None, 0)
us("indpro", "Industrial production, annual", "Growth", "INDPRO", "%", "M", "yoy")
us("caputil", "Capacity utilisation", "Growth", "TCU", "%", "M")
us("retail", "Retail sales, monthly", "Growth", "RSAFS", "%", "M", "mom")
us("durables", "Durable goods orders, monthly", "Growth", "DGORDER", "%", "M", "mom")
us("spending", "Personal spending, monthly", "Growth", "PCE", "%", "M", "mom")
us("cpi", "Inflation rate (CPI), annual", "Prices", "CPIAUCNS", "%", "M", "yoy")
us("core-cpi", "Core inflation (CPI), annual", "Prices", "CPILFENS", "%", "M", "yoy", note="Excludes food and energy.")
us("cpi-mom", "Inflation rate (CPI), monthly", "Prices", "CPIAUCSL", "%", "M", "mom")
us("pce", "PCE inflation, annual", "Prices", "PCEPI", "%", "M", "yoy")
us("core-pce", "Core PCE inflation, annual", "Prices", "PCEPILFE", "%", "M", "yoy", note="The Federal Reserve's preferred gauge of underlying inflation.")
us("ppi", "Producer prices, annual", "Prices", "PPIFID", "%", "M", "yoy")
us("breakeven", "10-year breakeven inflation", "Prices", "T10YIE", "%", "D", None, 2)
us("unemp", "Unemployment rate", "Labour", "UNRATE", "%", "M")
us("payrolls", "Non-farm payrolls, monthly change", "Labour", "PAYEMS", "thousand", "M", "diff", 0)
us("wages", "Average hourly earnings, annual", "Labour", "CES0500000003", "%", "M", "yoy")
us("claims", "Initial jobless claims", "Labour", "ICSA", "thousand", "W", 0.001, 0)
us("jolts", "Job openings", "Labour", "JTSJOL", "million", "M", 0.001, 2)
us("participation", "Labour force participation", "Labour", "CIVPART", "%", "M")
us("policy", "Fed funds target, upper bound", "Rates and money", "DFEDTARU", "%", "D", None, 2)
us("sofr", "SOFR overnight rate", "Rates and money", "SOFR", "%", "D", None, 2)
us("2y", "2-year Treasury yield", "Rates and money", "DGS2", "%", "D", None, 2)
us("10y", "10-year Treasury yield", "Rates and money", "DGS10", "%", "D", None, 2)
us("30y", "30-year Treasury yield", "Rates and money", "DGS30", "%", "D", None, 2)
us("curve", "10-year minus 2-year yield", "Rates and money", "T10Y2Y", "% points", "D", None, 2)
us("mortgage", "30-year mortgage rate", "Rates and money", "MORTGAGE30US", "%", "W", None, 2, note="Freddie Mac survey.")
us("m2", "Money supply (M2), annual", "Rates and money", "M2SL", "%", "M", "yoy")
us("fed-assets", "Federal Reserve balance sheet", "Rates and money", "WALCL", "USD bn", "W", 0.001, 0)
us("trade", "Trade balance", "Trade and currency", "BOPGSTB", "USD bn", "M", 0.001)
us("exports", "Exports", "Trade and currency", "BOPTEXP", "USD bn", "M", 0.001)
us("imports", "Imports", "Trade and currency", "BOPTIMP", "USD bn", "M", 0.001)
us("dollar", "Broad dollar index", "Trade and currency", "DTWEXBGS", "index", "D", None, 2, "price")
us("usdjpy", "US dollar in yen", "Trade and currency", "DEXJPUS", "JPY", "D", None, 2, "price")
us("starts", "Housing starts, annual rate", "Housing and consumers", "HOUST", "thousand", "M", None, 0)
us("permits", "Building permits, annual rate", "Housing and consumers", "PERMIT", "thousand", "M", None, 0)
us("newhomes", "New home sales, annual rate", "Housing and consumers", "HSN1F", "thousand", "M", None, 0)
us("hpi", "House prices (FHFA), annual", "Housing and consumers", "HPIPONM226S", "%", "M", "yoy")
us("sentiment", "Consumer sentiment", "Housing and consumers", "UMCSENT", "index", "M", note="University of Michigan. FRED carries it one month late at the source's request.")
us("debt", "Federal debt to GDP", "Government", "GFDEGDQ188S", "% of GDP", "Q")
us("budget", "Federal budget balance", "Government", "MTSDS133FMS", "USD bn", "M", 0.001)


# ---------- European Union, euro area and its largest economies ----------
GEOS = [("ea", "EA", "Euro area"), ("eu27", "EU27_2020", "EU27"), ("de", "DE", "Germany"),
        ("fr", "FR", "France"), ("it", "IT", "Italy"), ("es", "ES", "Spain")]
# "EA" is replaced by the newest euro-area aggregate the dataset holds (EA21, EA20...).
for id, name, group, code, unit, freq, dec, skip in [
    ("gdp-qoq", "GDP growth, quarterly", "Growth", "namq_10_gdp?unit=CLV_PCH_PRE&s_adj=SCA&na_item=B1GQ", "%", "Q", 1, ()),
    ("gdp-yoy", "GDP growth, annual", "Growth", "namq_10_gdp?unit=CLV_PCH_SM&s_adj=SCA&na_item=B1GQ", "%", "Q", 1, ()),
    ("indpro", "Industrial production, annual", "Growth", "sts_inpr_m?indic_bt=PRD&nace_r2=B-D&s_adj=CA&unit=PCH_SM", "%", "M", 1, ()),
    ("retail", "Retail sales volume, monthly", "Growth", "sts_trtu_m?indic_bt=VOL_SLS&nace_r2=G47&s_adj=SCA&unit=PCH_PRE", "%", "M", 1, ()),
    ("cpi", "Inflation rate (HICP), annual", "Prices", "prc_hicp_minr?unit=RCH_A&coicop18=TOTAL", "%", "M", 1, ()),
    ("core-cpi", "Core inflation (HICP), annual", "Prices", "prc_hicp_minr?unit=RCH_A&coicop18=TOT_X_NRG_FOOD", "%", "M", 1, ()),
    ("ppi", "Producer prices, annual", "Prices", "sts_inppd_m?indic_bt=PRC_PRR_DOM&nace_r2=B-E36&s_adj=NSA&unit=PCH_SM", "%", "M", 1, ()),
    ("unemp", "Unemployment rate", "Labour", "une_rt_m?s_adj=SA&age=TOTAL&unit=PC_ACT&sex=T", "%", "M", 1, ()),
    ("youth", "Youth unemployment rate", "Labour", "une_rt_m?s_adj=SA&age=Y_LT25&unit=PC_ACT&sex=T", "%", "M", 1, ()),
    ("10y", "10-year government bond yield", "Rates and money", "irt_lt_mcby_m?int_rt=MCBY", "%", "M", 2, ()),
    ("hpi", "House prices, annual", "Housing and confidence", "prc_hpi_q?purchase=TOTAL&unit=RCH_A", "%", "Q", 1, ()),
    ("esi", "Economic sentiment", "Housing and confidence", "ei_bssi_m_r2?indic=BS-ESI-I&s_adj=SA", "index", "M", 1, ()),
    ("consumer", "Consumer confidence", "Housing and confidence", "ei_bsco_m?indic=BS-CSMCI&s_adj=SA&unit=BAL", "balance", "M", 1, ()),
    ("debt", "Government debt to GDP", "Government", "gov_10q_ggdebt?na_item=GD&sector=S13&unit=PC_GDP", "% of GDP", "Q", 1, ()),
    ("deficit", "Government balance to GDP", "Government", "gov_10q_ggnfa?na_item=B9&sector=S13&unit=PC_GDP&s_adj=SCA", "% of GDP", "Q", 1, ()),
]:
    for g, geo, gname in GEOS:
        if g not in skip:
            add(f"{g}-{id}", name, "eu", group, "eurostat", f"{code}&geo={geo}", unit, freq, None, dec)
            S[-1]["area"] = gname


def ecb(id, name, group, code, unit, freq, dec=2, kind=None):
    add("ea-" + id, name, "eu", group, "ecb", code, unit, freq, None, dec, kind)
    S[-1]["area"] = "Euro area"


ecb("policy", "ECB deposit facility rate", "Rates and money", "FM/D.U2.EUR.4F.KR.DFR.LEV", "%", "D")
ecb("mro", "ECB main refinancing rate", "Rates and money", "FM/D.U2.EUR.4F.KR.MRR_FR.LEV", "%", "D")
ecb("estr", "Euro short-term rate (€STR)", "Rates and money", "EST/B.EU000A2X2A25.WT", "%", "D")
ecb("aaa2y", "2-year AAA euro yield", "Rates and money", "YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_2Y", "%", "D")
ecb("aaa10y", "10-year AAA euro yield", "Rates and money", "YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y", "%", "D")
ecb("m3", "Money supply (M3), annual", "Rates and money", "BSI/M.U2.Y.V.M30.X.I.U2.2300.Z01.A", "%", "M", 1)
for c, n in [("USD", "US dollars"), ("GBP", "pounds"), ("JPY", "yen"), ("CHF", "Swiss francs"), ("CNY", "Chinese yuan")]:
    ecb("eur" + c.lower(), "Euro in " + n, "Currency", f"EXR/D.{c}.EUR.SP00.A", c, "D", 2 if c == "JPY" else 4, "price")


# ---------- United Kingdom ----------
def uk(id, name, group, code, unit, freq, calc=None, dec=1, kind=None, note="", source="ons"):
    add("uk-" + id, name, "uk", group, source, code, unit, freq, calc, dec, kind, note)


G, P, L = "economy/grossdomesticproductgdp", "economy/inflationandpriceindices", "employmentandlabourmarket/peopleinwork"
uk("gdp-qoq", "GDP growth, quarterly", "Growth", f"{G}/timeseries/ihyq/qna|pn2", "%", "Q")
uk("gdp-yoy", "GDP growth, annual", "Growth", f"{G}/timeseries/ihyr/qna|pn2", "%", "Q")
uk("gdp-mom", "GDP growth, monthly", "Growth", f"{G}/timeseries/ecy2/mgdp", "%", "M", "mom")
uk("indpro", "Industrial production, annual", "Growth", "economy/economicoutputandproductivity/output/timeseries/k222/diop", "%", "M", "yoy")
uk("retail", "Retail sales volume, monthly", "Growth", "businessindustryandtrade/retailindustry/timeseries/j5ek/drsi", "%", "M", "mom")
uk("cpi", "Inflation rate (CPI), annual", "Prices", f"{P}/timeseries/d7g7/mm23", "%", "M")
uk("core-cpi", "Core inflation (CPI), annual", "Prices", f"{P}/timeseries/dko8/mm23", "%", "M", note="Excludes energy, food, alcohol and tobacco.")
uk("services-cpi", "Services inflation (CPI), annual", "Prices", f"{P}/timeseries/d7nn/mm23", "%", "M")
uk("cpi-mom", "Inflation rate (CPI), monthly", "Prices", f"{P}/timeseries/d7oe/mm23", "%", "M")
uk("cpih", "CPIH inflation, annual", "Prices", f"{P}/timeseries/l55o/mm23", "%", "M", note="Includes owner occupiers' housing costs.")
uk("rpi", "RPI inflation, annual", "Prices", f"{P}/timeseries/czbh/mm23", "%", "M")
uk("unemp", "Unemployment rate", "Labour", "employmentandlabourmarket/peoplenotinwork/unemployment/timeseries/mgsx/lms", "%", "M", note="Three-month average, dated by its middle month.")
uk("employment", "Employment rate", "Labour", f"{L}/employmentandemployeetypes/timeseries/lf24/lms", "%", "M")
uk("wages", "Regular pay growth, annual", "Labour", f"{L}/earningsandworkinghours/timeseries/kai9/lms", "%", "M", note="Three months to the month shown, excluding bonuses.")
uk("vacancies", "Job vacancies", "Labour", f"{L}/employmentandemployeetypes/timeseries/ap2y/unem", "thousand", "M", None, 0)
uk("policy", "Bank Rate", "Rates and money", "IUDBEDR", "%", "D", None, 2, source="boe")
uk("sonia", "SONIA overnight rate", "Rates and money", "IUDSOIA", "%", "D", None, 2, source="boe")
uk("5y", "5-year gilt yield", "Rates and money", "IUDSNPY", "%", "D", None, 2, source="boe")
uk("10y", "10-year gilt yield", "Rates and money", "IUDMNPY", "%", "D", None, 2, source="boe")
uk("20y", "20-year gilt yield", "Rates and money", "IUDLNPY", "%", "D", None, 2, source="boe")
uk("gbpusd", "Pound in US dollars", "Trade and currency", "XUDLUSS", "USD", "D", None, 4, "price", source="boe")
uk("gbpeur", "Pound in euros", "Trade and currency", "XUDLERS", "EUR", "D", None, 4, "price", source="boe")
uk("trade", "Trade balance", "Trade and currency", "economy/nationalaccounts/balanceofpayments/timeseries/ikbj/mret", "GBP bn", "M", 0.001)
uk("debt", "Public debt to GDP", "Government", "economy/governmentpublicsectorandtaxes/publicsectorfinance/timeseries/hf6x/pusf", "% of GDP", "M")
uk("borrowing", "Public sector balance", "Government", "economy/governmentpublicsectorandtaxes/publicsectorfinance/timeseries/j5ii/pusf", "GBP bn", "M", 0.001, note="Negative figures are net borrowing.")

SERIES = S
