# Looks at real VCDB incidents to see what actually hits healthcare organizations.
# Input: data/vcdb.json.zip (run get_data.py first)
# Output: summary CSVs and PNG charts in output/
import csv
import json
import os
import zipfile
from collections import Counter

import matplotlib
matplotlib.use("Agg")  # draw to files only, no window needed
import matplotlib.pyplot as plt

DATA_FILE = os.path.join("data", "vcdb.json.zip")
OUT_DIR = "output"

# NAICS 621 ambulatory care, 622 hospitals, 623 nursing and residential care.
# 624 (social assistance) is left out on purpose, it is not healthcare delivery.
HEALTHCARE_CODES = ("621", "622", "623")

# Main window. Chosen because these are the only 10 years in a row with no
# clearly low year. See the data quality section in the README.
WINDOW = (2010, 2019)
# Small recent sample, only used to see if the picture is changing.
RECENT = (2025, 2026)

SIX_CATEGORIES = ["Hacking", "Malware", "Social", "Misuse", "Error", "Physical"]


def load_incidents():
    if not os.path.exists(DATA_FILE):
        raise SystemExit("data/vcdb.json.zip not found. Run get_data.py first.")
    z = zipfile.ZipFile(DATA_FILE)
    return json.loads(z.read(z.infolist()[0].filename).decode("utf-8"))


def year_of(r):
    return r["timeline"]["incident"]["year"]


def is_healthcare(r):
    return str(r["victim"].get("industry", "")).startswith(HEALTHCARE_CODES)


def in_years(r, years):
    return years[0] <= year_of(r) <= years[1]


def categories(r):
    # One incident can have several categories (for example phishing then malware).
    # An incident with no known category goes into "Unknown", it is not dropped.
    found = set()
    for key in r.get("action", {}):
        if key == "unknown":
            continue
        found.add(key.capitalize())
    if not found:
        found.add("Unknown")
    return found


def varieties(r):
    # Variety names repeat between categories (many have "Unknown"), so the
    # category is put in front of each one.
    found = set()
    for cat, body in r.get("action", {}).items():
        for v in body.get("variety", []):
            found.add(cat.capitalize() + ": " + v)
    return found


def assets(r):
    return {a["variety"] for a in r.get("asset", {}).get("assets", []) if "variety" in a}


def data_types(r):
    items = r.get("attribute", {}).get("confidentiality", {}).get("data", [])
    return {d["variety"] for d in items if "variety" in d}


def count_per_incident(rows, getter):
    # Each incident counts once per item, even if the item is listed twice.
    c = Counter()
    for r in rows:
        for item in getter(r):
            c[item] += 1
    return c


def ranked(counter, n=None):
    # Biggest first. Ties are sorted by name so every run gives the same files.
    items = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    return items[:n] if n else items


def pct(count, total):
    return round(100.0 * count / total, 1) if total else 0.0


def write_csv(name, header, rows):
    path = os.path.join(OUT_DIR, name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print("  wrote", path)


def make_tables(hc, other, recent):
    n_hc, n_other, n_recent = len(hc), len(other), len(recent)

    # action categories: healthcare vs other industries, plus the recent sample
    c_hc = count_per_incident(hc, categories)
    c_ot = count_per_incident(other, categories)
    c_re = count_per_incident(recent, categories)
    names = SIX_CATEGORIES + ["Environmental", "Unknown"]
    rows = []
    for name in names:
        s_hc, s_ot = pct(c_hc[name], n_hc), pct(c_ot[name], n_other)
        rows.append([name, c_hc[name], s_hc, c_ot[name], s_ot,
                     round(s_hc - s_ot, 1), c_re[name], pct(c_re[name], n_recent)])
    write_csv("action_categories.csv",
              ["category", "hc_count", "hc_share_pct", "other_count", "other_share_pct",
               "diff_points", "recent_count", "recent_share_pct"], rows)

    # action varieties
    v_hc = count_per_incident(hc, varieties)
    v_re = count_per_incident(recent, varieties)
    rows = []
    for name, count in ranked(v_hc):
        rows.append([name, count, pct(count, n_hc), v_re[name], pct(v_re[name], n_recent)])
    write_csv("action_varieties.csv",
              ["variety", "hc_count", "hc_share_pct", "recent_count", "recent_share_pct"], rows)

    # asset types and data types
    for fname, getter, label in [("assets.csv", assets, "asset"),
                                 ("data_types.csv", data_types, "data_type")]:
        c = count_per_incident(hc, getter)
        rows = [[name, count, pct(count, n_hc)] for name, count in ranked(c)]
        write_csv(fname, [label, "hc_count", "hc_share_pct"], rows)


def make_year_table(all_hc):
    c = Counter(year_of(r) for r in all_hc)
    rows = []
    for y in sorted(c):
        in_window = "yes" if WINDOW[0] <= y <= WINDOW[1] else "no"
        rows.append([y, c[y], in_window])
    write_csv("yearly_counts.csv", ["year", "healthcare_incidents", "in_main_window"], rows)


def make_quality_table(all_hc, hc, recent):
    def no_category(rows):
        return sum(1 for r in rows if categories(r) <= {"Unknown", "Environmental"})
    rows = [
        ["healthcare_incidents_all_years", len(all_hc)],
        ["healthcare_incidents_main_window", len(hc)],
        ["healthcare_incidents_recent_sample", len(recent)],
        ["no_action_category_all_years", no_category(all_hc)],
        ["no_action_category_main_window", no_category(hc)],
        ["no_action_category_recent_sample", no_category(recent)],
        ["near_miss_main_window", sum(1 for r in hc if r.get("security_incident") == "Near miss")],
        ["suspected_main_window", sum(1 for r in hc if r.get("security_incident") == "Suspected")],
        ["us_victims_main_window", sum(1 for r in hc if "US" in r["victim"].get("country", []))],
    ]
    write_csv("data_quality.csv", ["item", "value"], rows)


def short(label, width=34):
    return label if len(label) <= width else label[:width - 1] + "..."


def bar_chart_years(all_hc):
    c = Counter(year_of(r) for r in all_hc)
    years = [y for y in range(2008, 2027)]
    values = [c[y] for y in years]
    colors = ["#2b6a99" if WINDOW[0] <= y <= WINDOW[1] else "#b8b8b8" for y in years]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(years, values, color=colors)
    ax.set_title("Healthcare incidents in VCDB per year (blue = main window)")
    ax.set_ylabel("Incidents")
    ax.set_xticks(years)
    ax.tick_params(axis="x", rotation=60)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "incidents_per_year.png"), dpi=130)
    plt.close(fig)


def grouped_barh(ax, labels, series, colors, series_names):
    # series is a list of lists, one list of values per group
    height = 0.8 / len(series)
    for i, values in enumerate(series):
        ys = [j + i * height for j in range(len(labels))]
        ax.barh(ys, values, height=height, color=colors[i], label=series_names[i])
    ax.set_yticks([j + height * (len(series) - 1) / 2 for j in range(len(labels))])
    ax.set_yticklabels(labels)
    ax.invert_yaxis()


def chart_categories(hc, other):
    c_hc = count_per_incident(hc, categories)
    c_ot = count_per_incident(other, categories)
    labels = SIX_CATEGORIES
    fig, ax = plt.subplots(figsize=(8, 4.5))
    grouped_barh(ax, labels,
                 [[pct(c_hc[k], len(hc)) for k in labels], [pct(c_ot[k], len(other)) for k in labels]],
                 ["#2b6a99", "#b8b8b8"],
                 ["Healthcare (%d incidents)" % len(hc), "All other industries (%d)" % len(other)])
    ax.set_xlabel("Share of incidents involving the category (%)")
    ax.set_title("Action categories, %d to %d\n(an incident can have more than one)" % WINDOW)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "action_categories.png"), dpi=130)
    plt.close(fig)


def chart_varieties(hc, recent):
    v_hc = count_per_incident(hc, varieties)
    v_re = count_per_incident(recent, varieties)
    # "Unknown" and "Other" rows stay in the CSV but say nothing in a chart
    top = [name for name, _ in ranked(v_hc)
           if not name.endswith(": Unknown") and not name.endswith(": Other")][:12]
    fig, ax = plt.subplots(figsize=(9, 6))
    grouped_barh(ax, [short(n) for n in top],
                 [[pct(v_hc[n], len(hc)) for n in top], [pct(v_re[n], len(recent)) for n in top]],
                 ["#2b6a99", "#e08a1e"],
                 ["%d to %d (%d incidents)" % (WINDOW + (len(hc),)),
                  "%d to %d (%d incidents)" % (RECENT + (len(recent),))])
    ax.set_xlabel("Share of incidents involving the variety (%)")
    ax.set_title("Top action varieties in healthcare incidents")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "top_varieties.png"), dpi=130)
    plt.close(fig)


def chart_assets_and_data(hc):
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for ax, getter, title in [(axes[0], assets, "Most affected asset types"),
                              (axes[1], data_types, "Most affected data types")]:
        top = ranked(count_per_incident(hc, getter), 8)
        ax.barh([short(n, 28) for n, _ in top], [pct(c, len(hc)) for _, c in top], color="#2b6a99")
        ax.invert_yaxis()
        ax.set_title(title)
        ax.set_xlabel("Share of incidents (%)")
    fig.suptitle("Healthcare incidents %d to %d" % WINDOW)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "assets_and_data.png"), dpi=130)
    plt.close(fig)


def show_top(title, counter, total, n=10):
    print(title)
    for name, count in ranked(counter, n):
        print("  %-42s %5d  %5.1f%%" % (name, count, pct(count, total)))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    data = load_incidents()
    all_hc = [r for r in data if is_healthcare(r)]
    hc = [r for r in all_hc if in_years(r, WINDOW)]
    recent = [r for r in all_hc if in_years(r, RECENT)]
    other = [r for r in data if not is_healthcare(r) and in_years(r, WINDOW)]

    print("All incidents in file:", len(data))
    print("Healthcare (621, 622, 623), all years:", len(all_hc))
    print("Healthcare %d to %d (main window): %d" % (WINDOW + (len(hc),)))
    print("Healthcare %d to %d (recent sample): %d" % (RECENT + (len(recent),)))
    print("Other industries %d to %d: %d" % (WINDOW + (len(other),)))
    print()

    print("Writing tables")
    make_year_table(all_hc)
    make_tables(hc, other, recent)
    make_quality_table(all_hc, hc, recent)

    print("Drawing charts")
    bar_chart_years(all_hc)
    chart_categories(hc, other)
    chart_varieties(hc, recent)
    chart_assets_and_data(hc)
    print()

    show_top("Action categories (share of incidents involving it)", count_per_incident(hc, categories), len(hc), 8)
    show_top("Top action varieties", count_per_incident(hc, varieties), len(hc), 25)
    show_top("Top asset types", count_per_incident(hc, assets), len(hc), 10)
    show_top("Top data types", count_per_incident(hc, data_types), len(hc), 8)


if __name__ == "__main__":
    main()
