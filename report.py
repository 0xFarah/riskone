# Builds report.html from the CSV files in output/ and the risk register.
# Run analyze.py and risk_register.py first.
# Charts are put inside the HTML file so it can be opened or sent on its own.
import base64
import csv
import os
from html import escape

import risk_register

OUT_DIR = "output"
REPORT_FILE = "report.html"
WINDOW = "2010 to 2019"
RECENT = "2025 to 2026"

CSS = """
body { font-family: Segoe UI, Arial, sans-serif; max-width: 960px; margin: 2em auto; padding: 0 1em; color: #222; line-height: 1.5; }
h1 { margin-bottom: 0.2em; }
h2 { margin-top: 2em; border-bottom: 2px solid #2b6a99; padding-bottom: 0.2em; }
table { border-collapse: collapse; width: 100%; margin: 1em 0; font-size: 0.9em; }
th, td { border: 1px solid #ccc; padding: 6px 8px; text-align: left; vertical-align: top; }
th { background: #eef3f7; }
img { max-width: 100%; }
.note { background: #f6f6f6; border-left: 4px solid #999; padding: 0.5em 1em; }
.High { background: #f4b6b0; } .Medium { background: #fbe3a1; } .Low { background: #c9e6c3; }
.heat td { text-align: center; width: 15%; height: 56px; font-weight: bold; }
.heat th { text-align: center; }
.out { background: #e6e6e6; }
.small { font-size: 0.85em; color: #555; }
"""


def read_csv(name):
    path = os.path.join(OUT_DIR, name)
    if not os.path.exists(path):
        raise SystemExit(path + " not found. Run analyze.py first.")
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def image_tag(name, alt):
    with open(os.path.join(OUT_DIR, name), "rb") as f:
        data = base64.b64encode(f.read()).decode("ascii")
    return '<img src="data:image/png;base64,%s" alt="%s">' % (data, escape(alt))


def table(header, rows):
    out = ["<table><tr>" + "".join("<th>%s</th>" % escape(h) for h in header) + "</tr>"]
    for row in rows:
        out.append("<tr>" + "".join(row) + "</tr>")
    out.append("</table>")
    return "\n".join(out)


def td(text, css=""):
    cls = ' class="%s"' % css if css else ""
    return "<td%s>%s</td>" % (cls, escape(str(text)))


def quality_value(rows, item):
    for r in rows:
        if r["item"] == item:
            return int(r["value"])
    raise SystemExit("missing data quality item: " + item)


def pct_of(rows, key, column):
    for r in rows:
        if r["category"] == key:
            return float(r[column])
    raise SystemExit("missing category: " + key)


# ---------- sections ----------

def executive_summary(risks, cats, quality):
    n = quality_value(quality, "healthcare_incidents_main_window")
    high = [r for r in risks if r["rating"] == "High"]
    top3 = risks[:3]
    top3_text = "; ".join("%s (%s)" % (r["name"].lower(), r["id"]) for r in top3)
    physical = pct_of(cats, "Physical", "hc_share_pct")
    error = pct_of(cats, "Error", "hc_share_pct")
    misuse = pct_of(cats, "Misuse", "hc_share_pct")
    hacking_recent = pct_of(cats, "Hacking", "recent_share_pct")
    p = []
    p.append("This report looks at what has really gone wrong in hospitals and other healthcare "
             "organizations, using %d publicly reported incidents from %s. It uses that to build a "
             "list of ten cyber risks for a typical Saudi hospital and to suggest what to do first." % (n, WINDOW))
    p.append("In those years, most incidents were not clever hacking. About %.0f%% involved physical "
             "problems, mostly stolen devices or paper, %.0f%% involved honest mistakes such as lost files or wrong recipients, "
             "and %.0f%% involved staff misusing the access they already had. Patient medical data was "
             "the data most often affected." % (physical, error, misuse))
    p.append("The newest reports point the other way. In %s, about %.0f%% of the (much smaller) sample "
             "involved hacking, and ransomware has grown. So a hospital needs to protect against both the "
             "everyday human problems and the newer attacks." % (RECENT, hacking_recent))
    p.append("Of the ten risks, %d are rated High. The three highest scores are: %s. Each risk has an "
             "owner and a short list of actions, shown in the treatment plan below." % (len(high), top3_text))
    p.append("Please read this as a method, not a prediction. The data only covers incidents that were "
             "reported publicly, mostly in the United States, and the impact scores are my own judgement.")
    return "<h2>Executive summary</h2>" + "".join("<p>%s</p>" % escape(x) for x in p)


def plain_differences(cats):
    # biggest gaps between healthcare and all other industries, in plain words
    rows = [r for r in cats if r["category"] not in ("Unknown", "Environmental")]
    rows.sort(key=lambda r: -abs(float(r["diff_points"])))
    lines = []
    for r in rows[:4]:
        hc, other, diff = float(r["hc_share_pct"]), float(r["other_share_pct"]), float(r["diff_points"])
        word = "more" if diff > 0 else "less"
        lines.append("%s: %.1f%% of healthcare incidents against %.1f%% elsewhere, so healthcare is %s "
                     "exposed to this by %.1f points." % (r["category"], hc, other, word, abs(diff)))
    return lines


def findings_section(cats, varieties, assets, data_types, quality):
    n = quality_value(quality, "healthcare_incidents_main_window")
    out = ["<h2>Key findings from the data</h2>"]
    out.append("<p>%d healthcare incidents (NAICS 621, 622 and 623) from %s. Percentages mean the "
               "<b>share of incidents involving</b> the item. One incident can involve several, so they do "
               "not add up to 100.</p>" % (n, WINDOW))

    out.append("<h3>What kind of action?</h3>")
    out.append(table(["Action category", "Healthcare, count", "Share of incidents involving it",
                      "All other industries", "Difference (points)"],
                     [[td(r["category"]), td(r["hc_count"]), td(r["hc_share_pct"] + "%"),
                       td(r["other_share_pct"] + "%"), td(r["diff_points"])] for r in cats]))
    out.append(image_tag("action_categories.png", "Action categories, healthcare compared with other industries"))
    out.append("<p>Biggest differences from other industries:</p><ul>%s</ul>" %
               "".join("<li>%s</li>" % escape(x) for x in plain_differences(cats)))

    out.append("<h3>Most common specific actions</h3>")
    shown = [r for r in varieties if not r["variety"].endswith(": Unknown")][:10]
    out.append(table(["Action", "Count", "Share of incidents involving it", "Share in " + RECENT],
                     [[td(r["variety"]), td(r["hc_count"]), td(r["hc_share_pct"] + "%"),
                       td(r["recent_share_pct"] + "%")] for r in shown]))
    unknown_hack = [r for r in varieties if r["variety"] == "Hacking: Unknown"]
    if unknown_hack:
        out.append('<p class="small">The "Unknown" rows are kept in the CSV files but not used as risks. '
                   "Hacking: Unknown is %s%% of incidents, so many hacking reports do not say how the attacker "
                   "got in.</p>" % escape(unknown_hack[0]["hc_share_pct"]))
    out.append(image_tag("top_varieties.png", "Top action varieties, 2010 to 2019 and 2025 to 2026"))

    out.append("<h3>What was affected?</h3>")
    out.append(image_tag("assets_and_data.png", "Most affected asset types and data types"))
    top_asset = assets[0]
    top_data = data_types[0]
    out.append("<p>%s was the data type in %s%% of incidents. The asset type listed most was %s "
               "(%s%%). \"Desktop or laptop\", \"Laptop\" and \"Desktop\" are separate labels in the "
               "data, so together user computers are involved in more incidents than any one label shows.</p>"
               % (escape(top_data["data_type"]), escape(top_data["hc_share_pct"]),
                  escape(top_asset["asset"]), escape(top_asset["hc_share_pct"])))
    return "\n".join(out)


def data_quality_section(years, cats, quality, varieties):
    low_years = [r for r in years if 2018 <= int(r["year"]) <= 2024]
    top_low = max(int(r["healthcare_incidents"]) for r in low_years)
    peak = max(int(r["healthcare_incidents"]) for r in years if r["in_main_window"] == "yes")
    n_all = quality_value(quality, "healthcare_incidents_all_years")
    n_win = quality_value(quality, "healthcare_incidents_main_window")
    n_recent = quality_value(quality, "healthcare_incidents_recent_sample")
    no_cat_all = quality_value(quality, "no_action_category_all_years")
    no_cat_win = quality_value(quality, "no_action_category_main_window")
    hack_win = pct_of(cats, "Hacking", "hc_share_pct")
    hack_recent = pct_of(cats, "Hacking", "recent_share_pct")
    ransom = [r for r in varieties if r["variety"] == "Malware: Ransomware"][0]

    out = ["<h2>Data quality</h2>"]
    out.append(table([r["year"] for r in years if int(r["year"]) >= 2008],
                     [[td(r["healthcare_incidents"], "" if r["in_main_window"] == "yes" else "out")
                       for r in years if int(r["year"]) >= 2008]]))
    out.append('<p class="small">Healthcare incidents per year. Years from 2010 to 2019 are the main window. '
               "Years before 2008 have fewer than 15 incidents each and are not shown.</p>")
    out.append(image_tag("incidents_per_year.png", "Healthcare incidents per year"))
    pts = [
        "From 2018 to 2024 the database has no more than %d healthcare incidents a year, compared with "
        "up to %d a year in the main window. This looks like a gap in how the database was filled, not a real fall in "
        "incidents. Counts rise again in 2025 and 2026, and 2026 is not a full year." % (top_low, peak),
        "I used 2010 to 2019 (%d incidents) because it is the only run of 10 years without a clearly low "
        "year. Even so, 2018 and 2019 are lower than the years before." % n_win,
        "The type of incident changed a lot. Hacking was in %.1f%% of incidents in %s but %.1f%% in %s "
        "(%d incidents). Ransomware went from %s%% to %s%%. The main window therefore shows the older, "
        "mostly people and paper problems, and it understates today's hacking. This is why the register "
        "has a trend rule." % (hack_win, WINDOW, hack_recent, RECENT, n_recent,
                               ransom["hc_share_pct"], ransom["recent_share_pct"]),
        "%d of the %d healthcare incidents (all years) have no action category, and %d of them are in the "
        "main window. They are kept as an \"Unknown\" row in the counts and are not used as a risk." %
        (no_cat_all, n_all, no_cat_win),
    ]
    out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % escape(x) for x in pts))
    return "\n".join(out)


def register_section(risks):
    out = ["<h2>Risk register, highest score first</h2>"]
    rows = []
    for r in risks:
        trend = "Yes" if r["trend_applied"] == "Yes" else "No"
        likelihood = "%d (base %d, trend rule: %s)" % (r["likelihood"], r["base_likelihood"], trend)
        rows.append([td(r["id"]), td(r["description"]), td(likelihood), td(r["impact"]),
                     td(r["score"]), td(r["rating"], r["rating"]), td(r["ecc"]), td(r["nist"]),
                     td(r["treatment"]), td(r["owner"])])
    out.append(table(["ID", "Risk", "Likelihood", "Impact", "Score", "Rating", "ECC subdomain",
                      "NIST CSF 2.0", "Treatment", "Owner"], rows))
    out.append('<p class="small">Likelihood comes from the data. Impact is my judgement. Ratings: Low 1 to 6, '
               "Medium 8 to 12, High 15 to 25. ECC subdomain names and numbers are from the official "
               "ECC-2:2024 document.</p>")
    return "\n".join(out)


def heat_map_section(risks):
    out = ["<h2>Heat map</h2>", '<table class="heat">']
    out.append("<tr><th>Likelihood \\ Impact</th>" + "".join("<th>%d</th>" % i for i in range(1, 6)) + "</tr>")
    for likelihood in range(5, 0, -1):
        cells = []
        for impact in range(1, 6):
            ids = [r["id"] for r in risks if r["likelihood"] == likelihood and r["impact"] == impact]
            cells.append('<td class="%s">%s</td>' % (risk_register.rating_for(likelihood * impact), escape(" ".join(ids))))
        out.append("<tr><th>%d</th>%s</tr>" % (likelihood, "".join(cells)))
    out.append("</table>")
    out.append('<p class="small">Colours follow the rating of the cell (likelihood times impact). '
               "Empty cells have no risk in the register.</p>")
    return "\n".join(out)


def treatment_plan_section(risks):
    out = ["<h2>Treatment plan, in order of priority</h2>"]
    out.append("<p>All ten risks are treated with <b>mitigate</b>. Avoiding them would mean stopping the activity "
               "(for example not keeping patient records), and accepting them is not reasonable at these scores. "
               "The timing below is my suggestion.</p>")
    groups = [("High: start now, aim to finish within about 3 months", "High"),
              ("Medium: plan next, aim for 6 to 12 months", "Medium"),
              ("Low", "Low")]
    n = 0
    for title, rating in groups:
        part = [r for r in risks if r["rating"] == rating]
        if not part:
            continue
        out.append("<h3>%s</h3><ol start=\"%d\">" % (escape(title), n + 1))
        for r in part:
            n += 1
            out.append("<li><b>%s</b> (score %d, owner: %s)<ul>%s</ul></li>" %
                       (escape(r["id"] + " " + r["name"]), r["score"], escape(r["owner"]),
                        "".join("<li>%s</li>" % escape(c) for c in r["controls"])))
        out.append("</ol>")
    raised = [r["id"] for r in risks if r["trend_applied"] == "Yes"]
    out.append("<p>%s had their likelihood raised by the trend rule because they are much more common in the "
               "newest reports. Multi factor authentication and tested offline backups protect against the most "
               "risks for the least effort.</p>" % escape(", ".join(raised)))
    return "\n".join(out)


def method_section():
    out = ["<h2>How the scores work</h2>"]
    out.append("<p>Likelihood (from data, share of healthcare incidents involving the scenario, %s):</p>" % WINDOW)
    rows = []
    for min_share, level, reason in risk_register.LIKELIHOOD_BANDS:
        rows.append([td(level), td("%g%% or more" % min_share if min_share else "under 1%"), td(reason)])
    out.append(table(["Likelihood", "Share of incidents", "Reason"], rows))
    out.append("<p><b>Trend rule.</b> %s</p>" % escape(risk_register.TREND_RULE_TEXT))
    out.append("<p>Impact (my judgement, not data):</p>")
    rows = [[td(v[0]), td(v[1]), td(v[2])] for v in risk_register.IMPACT_RULES.values()]
    out.append(table(["Impact", "Rule", "Reason"], rows))
    out.append('<p class="note">Limits: VCDB only has publicly reported incidents, mostly from the United States, '
               "so counts show what gets reported, not the true chance of an incident. Impact scores are my "
               "judgement. This is a learning project and not advice for a real hospital.</p>")
    return "\n".join(out)


def main():
    cats = read_csv("action_categories.csv")
    varieties = read_csv("action_varieties.csv")
    assets = read_csv("assets.csv")
    data_types = read_csv("data_types.csv")
    years = read_csv("yearly_counts.csv")
    quality = read_csv("data_quality.csv")
    risks = risk_register.build_register()

    parts = [
        "<h1>RiskOne: cyber risk report for a hospital</h1>",
        '<p class="small">Built from the VERIS Community Database (VCDB), mapped to NCA ECC-2:2024 and NIST CSF 2.0.</p>',
        executive_summary(risks, cats, quality),
        findings_section(cats, varieties, assets, data_types, quality),
        data_quality_section(years, cats, quality, varieties),
        register_section(risks),
        heat_map_section(risks),
        treatment_plan_section(risks),
        method_section(),
    ]
    html = ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<title>RiskOne report</title><style>%s</style></head><body>\n%s\n</body></html>" %
            (CSS, "\n".join(parts)))
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", REPORT_FILE, "(%d KB)" % (len(html) // 1024))


if __name__ == "__main__":
    main()
