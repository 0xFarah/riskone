# Builds a cyber risk register for a typical Saudi hospital.
# Likelihood comes from VCDB healthcare data (output/ files made by analyze.py).
# Impact is my own judgement, not data.
# Output: risk_register.csv
import csv
import os

OUT_DIR = "output"
REGISTER_FILE = "risk_register.csv"

# ---------------------------------------------------------------------------
# TABLE 1: likelihood from data
# The number is the share of healthcare incidents (2010 to 2019) that involved
# the scenario. A band applies when the share is at least "min share".
# Shares are the 1 decimal values shown in the CSV files, so what the reader
# sees in the report is what the threshold is applied to.
# ---------------------------------------------------------------------------
LIKELIHOOD_BANDS = [
    # min share %, likelihood, reason
    (12.0, 5, "About 1 in 8 incidents or more. Happens all the time."),
    (6.0, 4, "Roughly 1 in 16 to 1 in 8. Common."),
    (3.0, 3, "Roughly 1 in 33 to 1 in 16. Seen regularly."),
    (1.0, 2, "Around 20 to 65 incidents in the sample. Possible, not frequent."),
    (0.0, 1, "Under 1 percent. Rare in the data."),
]

# ---------------------------------------------------------------------------
# Trend rule (applied after the table above)
# 1. Base likelihood comes from the 2010 to 2019 share (table above).
# 2. If the 2025 to 2026 share is at least TREND_FACTOR times the 2010 to 2019
#    share, add 1 to the likelihood, maximum 5.
# 3. Never lower a likelihood because of the recent data.
# Why: the recent sample is small (254 incidents) and shaped by what gets
# reported and encoded, so it is not safe to lower a risk because of it. But
# when a threat clearly grows, ignoring it would understate the risk.
# ---------------------------------------------------------------------------
TREND_FACTOR = 2
TREND_RULE_TEXT = ("Base likelihood from the 2010 to 2019 share. If the 2025 to 2026 share is at least "
                   "%d times higher, add 1 (maximum 5). Never lower it because of recent data, "
                   "because the recent sample is small and shaped by what gets reported." % TREND_FACTOR)

# ---------------------------------------------------------------------------
# TABLE 2: impact is analyst judgement, NOT data
# Each risk below points at one of these rules.
# ---------------------------------------------------------------------------
IMPACT_RULES = {
    "patient_safety": (5, "Patient safety or hospital operations stopped",
                       "If clinical systems go down, care is delayed and patients can be harmed. This is the worst outcome."),
    "bulk_records": (5, "Medical records of many patients exposed",
                     "Large scale exposure of health data is almost impossible to undo and brings the biggest legal and reputation damage."),
    "several_records": (4, "Medical records of several patients exposed",
                        "Health data is sensitive, but one event usually affects a limited group of patients."),
    "few_records": (3, "Medical or personal data of one or a few patients exposed",
                    "Still a privacy breach that must be handled, but small in scale."),
    "internal_only": (2, "Internal business information only",
                      "Annoying and costly, but no patient harm."),
    "negligible": (1, "Negligible effect",
                   "Little or no effect on patients, money or reputation."),
}

# ---------------------------------------------------------------------------
# The scenarios. Ranked by share in the data, but I picked them by hand:
# - "Unknown" rows are never used as a scenario, they say nothing to act on.
# - I took the top named varieties from action_varieties.csv. Rank 10 and 11
#   (Physical: Disabled controls 2.6 percent, Error: Publishing error 2.5
#   percent) are left out. I added Use of stolen creds (rank 13, 2.1 percent)
#   because it is the biggest named hacking variety and it is rising.
# - ECC: subdomain names and numbers checked against the official ECC-2:2024 PDF.
#   Subdomain only, no control numbers.
# ---------------------------------------------------------------------------
SCENARIOS = [
    {
        "variety": "Physical: Theft",
        "name": "Theft of devices and paper records",
        "description": "Laptops, desktops or paper records holding patient data are stolen from a ward, office or car, exposing medical records and forcing a breach notification.",
        "impact_rule": "several_records",
        "ecc": "2-14 Physical Security",
        "nist": "Protect",
        "controls": ["Full disk encryption on every laptop and desktop",
                     "Locked rooms and cabinets for records, with access logs",
                     "Asset inventory with remote wipe for lost or stolen devices"],
        "owner": "Facilities and Security Manager",
    },
    {
        "variety": "Misuse: Privilege abuse",
        "name": "Staff abusing their access to patient records",
        "description": "A doctor, nurse or admin staff member uses their legitimate access to look up or copy patient records without a work reason, breaching patient confidentiality.",
        "impact_rule": "several_records",
        "ecc": "2-2 Identity and Access Management",
        "nist": "Protect",
        "controls": ["Role based access with least privilege, reviewed every quarter",
                     "Log every access to patient records and alert on unusual lookups",
                     "Remove access on the day a person changes role or leaves"],
        "owner": "CISO",
    },
    {
        "variety": "Error: Loss",
        "name": "Loss of devices, media and files",
        "description": "Staff lose a laptop, USB drive or paper file that holds patient data, so records can end up with someone unauthorized.",
        "impact_rule": "several_records",
        "ecc": "2-6 Mobile Devices Security",
        "nist": "Protect",
        "controls": ["Manage mobile devices centrally, with encryption and remote wipe",
                     "Block unencrypted USB drives",
                     "Sign out and track portable media and files that leave the building"],
        "owner": "IT Manager",
    },
    {
        "variety": "Error: Disposal error",
        "name": "Careless disposal of old records and devices",
        "description": "Old computers, drives or paper records with patient data are thrown away or sold without being wiped or shredded, exposing records to whoever collects them.",
        "impact_rule": "several_records",
        "ecc": "2-7 Data and Information Protection",
        "nist": "Protect",
        "controls": ["Written disposal procedure: shred paper and wipe or destroy drives",
                     "Keep a disposal certificate from the vendor for every batch",
                     "Label records by classification so staff know what needs secure disposal"],
        "owner": "Head of Health Information Management",
    },
    {
        "variety": "Error: Misdelivery",
        "name": "Patient data sent to the wrong person",
        "description": "A report, letter or email with patient details is sent to the wrong person, exposing one or a few patients' data.",
        "impact_rule": "few_records",
        "ecc": "2-7 Data and Information Protection",
        "nist": "Protect",
        "controls": ["Email checks that warn before sending patient data outside the hospital",
                     "Use secure patient portal or encrypted messaging instead of plain email",
                     "Second person check for bulk mailings and printed results"],
        "owner": "Head of Health Information Management",
    },
    {
        "variety": "Malware: Ransomware",
        "name": "Ransomware",
        "description": "Ransomware encrypts hospital servers and workstations, stopping the patient record system and other clinical systems, delaying care and exposing data.",
        "impact_rule": "patient_safety",
        "ecc": "2-9 Backup and Recovery Management",
        "nist": "Recover",
        "controls": ["Offline or immutable backups, with a restore test every quarter",
                     "Separate the network so clinical systems and medical devices are isolated",
                     "Practise downtime procedures so care can continue on paper"],
        "owner": "CISO",
    },
    {
        "variety": "Misuse: Possession abuse",
        "name": "Staff taking patient data home or to personal accounts",
        "description": "Staff copy or take patient records home or to personal devices and accounts, where the hospital has no control over them.",
        "impact_rule": "few_records",
        "ecc": "1-9 Cybersecurity in Human Resources",
        "nist": "Govern",
        "controls": ["Confidentiality clause in every contract and a signed acceptable use policy",
                     "Block copying patient data to personal storage and personal email",
                     "Clear disciplinary steps, applied the same way to all staff"],
        "owner": "HR Manager",
    },
    {
        "variety": "Social: Phishing",
        "name": "Phishing emails",
        "description": "A staff member clicks a phishing email and gives away a password or installs malware, giving an attacker a way into hospital systems and patient records.",
        "impact_rule": "several_records",
        "ecc": "2-4 Email Protection",
        "nist": "Protect",
        "controls": ["Email filtering for phishing links and dangerous attachments",
                     "Multi factor authentication on email and remote access",
                     "Regular phishing tests with short training for staff who click"],
        "owner": "CISO",
    },
    {
        "variety": "Misuse: Data mishandling",
        "name": "Staff storing or sharing patient data in the wrong place",
        "description": "Staff store or share patient data in the wrong place, such as personal chat apps, shared folders without access control or unmarked files.",
        "impact_rule": "few_records",
        "ecc": "1-10 Cybersecurity Awareness and Training Program",
        "nist": "Protect",
        "controls": ["Short role based training on handling patient data, at hiring and every year",
                     "Approved tools for sharing clinical information, with unapproved ones blocked",
                     "Data classification labels on documents"],
        "owner": "Head of Health Information Management",
    },
    {
        "variety": "Hacking: Use of stolen creds",
        "name": "Attacker using stolen staff passwords",
        "description": "An attacker logs in with stolen or guessed staff credentials and reaches the patient record system, with the chance of copying a large number of records.",
        "impact_rule": "bulk_records",
        "ecc": "2-2 Identity and Access Management",
        "nist": "Protect",
        "controls": ["Multi factor authentication for all remote, email and patient system logins",
                     "Extra protection and monitoring for admin and privileged accounts",
                     "Alert on logins from new locations or at odd hours"],
        "owner": "IT Manager",
    },
]


def read_csv(name):
    path = os.path.join(OUT_DIR, name)
    if not os.path.exists(path):
        raise SystemExit(path + " not found. Run analyze.py first.")
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_shares():
    # variety name -> (window share, recent share), both in percent
    shares = {}
    for row in read_csv("action_varieties.csv"):
        shares[row["variety"]] = (float(row["hc_share_pct"]), float(row["recent_share_pct"]))
    return shares


def base_likelihood(share):
    for min_share, level, _reason in LIKELIHOOD_BANDS:
        if share >= min_share:
            return level
    return 1


def apply_trend(base, share, recent_share):
    # Only ever raises the likelihood. See the trend rule at the top.
    if share > 0 and recent_share >= TREND_FACTOR * share:
        return min(base + 1, 5), True
    return base, False


def rating_for(score):
    if score <= 6:
        return "Low"
    if score <= 12:
        return "Medium"
    return "High"


def build_register():
    shares = load_shares()
    risks = []
    for s in SCENARIOS:
        if s["variety"].endswith("Unknown"):
            raise SystemExit("Unknown is not a valid threat scenario: " + s["variety"])
        if s["variety"] not in shares:
            raise SystemExit("Variety not found in action_varieties.csv: " + s["variety"])
        share, recent = shares[s["variety"]]
        base = base_likelihood(share)
        likelihood, trend_applied = apply_trend(base, share, recent)
        impact = IMPACT_RULES[s["impact_rule"]][0]
        score = likelihood * impact
        risks.append({
            "scenario": s["variety"],
            "name": s["name"],
            "description": s["description"],
            "share": share,
            "recent_share": recent,
            "base_likelihood": base,
            "trend_applied": "Yes" if trend_applied else "No",
            "likelihood": likelihood,
            "impact": impact,
            "impact_basis": IMPACT_RULES[s["impact_rule"]][1],
            "score": score,
            "rating": rating_for(score),
            "ecc": s["ecc"],
            "nist": s["nist"],
            "treatment": "Mitigate",
            "controls": s["controls"],
            "owner": s["owner"],
        })
    # highest score first. Ties: higher likelihood, then more common in the data.
    risks.sort(key=lambda r: (-r["score"], -r["likelihood"], -r["share"]))
    for i, r in enumerate(risks, start=1):
        r["id"] = "R%02d" % i
    return risks


def write_register(risks):
    header = ["risk_id", "risk_description", "vcdb_scenario", "share_2010_2019_pct", "share_2025_2026_pct",
              "base_likelihood", "trend_rule_applied", "likelihood", "impact", "impact_basis", "risk_score",
              "rating", "ecc_subdomain", "nist_csf_function", "treatment", "recommended_controls", "risk_owner"]
    with open(REGISTER_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in risks:
            controls = " ".join("%d) %s." % (i, c) for i, c in enumerate(r["controls"], start=1))
            w.writerow([r["id"], r["description"], r["scenario"], r["share"], r["recent_share"],
                        r["base_likelihood"], r["trend_applied"], r["likelihood"], r["impact"],
                        r["impact_basis"], r["score"], r["rating"], r["ecc"], r["nist"],
                        r["treatment"], controls, r["owner"]])
    print("wrote", REGISTER_FILE)


def main():
    risks = build_register()
    write_register(risks)
    print()
    print("%-4s %-30s %6s %6s %5s %4s %4s %5s %-7s" %
          ("ID", "Scenario", "Share", "Recent", "Base", "Trnd", "Fin", "Imp", "Score"))
    for r in risks:
        print("%-4s %-30s %5.1f%% %5.1f%% %5d %4s %4d %5d %3d %s" %
              (r["id"], r["scenario"], r["share"], r["recent_share"], r["base_likelihood"],
               r["trend_applied"], r["likelihood"], r["impact"], r["score"], r["rating"]))


if __name__ == "__main__":
    main()
