<img alt="Farah: securing systems, building AI agents" src="https://raw.githubusercontent.com/0xFarah/0xFarah/main/assets/repo-shared.png" width="100%">

# RiskOne

RiskOne is a small Python tool that builds a cyber risk register for a hospital from real incident data. I made it as a learning project while I look for a GRC role in Saudi Arabia, with a focus on healthcare.

When I read about risk registers, the weak spot was always likelihood. Most examples just say "medium" because someone felt it was medium. I wanted to see what happens if likelihood comes from incidents that really happened, and then to map the result to the Saudi NCA Essential Cybersecurity Controls (ECC-2:2024) and NIST CSF 2.0, with a recommended treatment for each risk. The goal is to show how I would build and justify a register, not to ship a product.

The output is `risk_register.csv`, a full `report.html` (executive summary, findings, register, heat map and treatment plan), and the charts in `output/`.

## What VCDB and VERIS are

VERIS is a standard way of describing a security incident: who did it, what action they took, which asset was hit, and what data was affected. The VERIS Community Database (VCDB) is a public collection of incidents written up in that format, from news, breach notifications and other public sources. I used the joined file from the VCDB GitHub repository. It had 11,158 incidents when I downloaded it.

Each incident has an action category (hacking, malware, social, misuse, error, physical) and usually a more specific variety, such as phishing or ransomware. One incident can have more than one category, so the percentages in this project are written as "share of incidents involving X" and they do not add up to 100.

## How I filtered the data

I kept victims with a NAICS industry code starting with 621, 622 or 623. That is ambulatory care, hospitals, and nursing and residential care. NAICS 62 also includes 624, social assistance, which is not healthcare delivery, so I left it out. That gives 2,585 healthcare incidents across all years: 1,354 in 621, 1,120 in 622 and 111 in 623.

I did not filter on confirmed or suspected incidents. In the main window below, 14 are suspected and 1 is a near miss.

For the years, I used 2010 to 2019, which leaves **2,167 incidents**. I did not simply take the last ten years. The reason is in the data quality section below. I also kept a small side sample of 2025 to 2026 (254 incidents) to see whether the picture is changing. To compare with other industries, I used the 6,241 incidents from 2010 to 2019 that are not healthcare.

## Key findings

In 2010 to 2019, the most common action categories in healthcare incidents were physical (29.6%), error (27.7%) and misuse (25.4%). Hacking was involved in 11.0%, malware in 6.9% and social in 5.5%. So in these years, healthcare incidents were mostly about people and paper: stolen laptops and records, mistakes, and staff misusing access.

The most common specific actions were physical theft (28.3%), privilege abuse by staff (16.8%), loss of devices or files (7.9%), disposal errors (7.1%) and misdelivery (6.6%). Ransomware was in 4.6% and phishing in 3.6%. The data type involved most often was medical data (77.0% of incidents), then personal data (25.5%). The asset types listed most were desktops or laptops (23.6%), documents (22.9%) and databases (20.1%).

Compared with all other industries over the same years, the biggest differences were these. Hacking was far less common in healthcare (11.0% against 32.5% elsewhere). Physical incidents were about twice as common (29.6% against 14.8%), and misuse was more common too (25.4% against 17.0%). Error, malware and social were close to the other industries, within about three points.

![Action categories, healthcare compared with other industries](output/action_categories.png)

The recent sample looks very different. In 2025 to 2026, hacking was involved in 85.8% of healthcare incidents, ransomware in 19.7% (up from 4.6%) and stolen credentials in 5.9% (up from 2.1%). Physical theft fell to 0.4%.

![Top action varieties, 2010 to 2019 and 2025 to 2026](output/top_varieties.png)

## Data quality

The number of healthcare incidents per year in VCDB is very uneven. Before 2010 there are very few (25 in 2009). From 2010 to 2017 there are between 157 and 369 a year. Then it drops: 57 in 2018, 87 in 2019, 58 in 2020, 10 in 2021, 2 in 2022, 8 in 2023 and 21 in 2024. In 2025 it rises to 93, and 2026 has 161 so far. The full table is in `output/yearly_counts.csv`.

I think this reflects how the database was filled, not a real drop in incidents, so I did not treat the low years as good news. I chose 2010 to 2019 because it is the only run of ten years in a row without a clearly low year. Even then, 2018 and 2019 are lower than the years before them.

The mix of incidents also changed a lot between periods. That is why the older window understates hacking and ransomware today, and why the register has a trend rule. Also, in the recent sample most hacking incidents (78.0% of incidents) do not say how the attacker got in, so the named hacking varieties are probably undercounted.

Finally, 64 of the 2,585 healthcare incidents have no action category, and 57 of them are in the main window. I kept them as an "Unknown" row in the counts, but I did not use Unknown as a risk, because there is nothing to act on.

## How likelihood and impact are scored

Likelihood comes from the data. The thresholds are in one table at the top of `risk_register.py`, so they are easy to change. They use the share of healthcare incidents (2010 to 2019) that involved the scenario:

| Likelihood | Share of incidents |
|---|---|
| 5 | 12% or more |
| 4 | 6% to under 12% |
| 3 | 3% to under 6% |
| 2 | 1% to under 3% |
| 1 | under 1% |

I applied the thresholds to the one decimal shares that appear in the CSV files, so what you see is what was used. Then there is a simple trend rule. If a scenario's share in 2025 to 2026 is at least double its 2010 to 2019 share, the likelihood goes up by 1, with a maximum of 5. I never lower a likelihood because of the recent data. The recent sample is small and shaped by what gets reported and encoded, so lowering a risk on that basis would be unsafe. Two risks were raised by the rule: ransomware (3 to 4) and stolen credentials (2 to 3). The register shows the base likelihood, whether the rule was applied, and the final likelihood.

Impact is my judgement, not data. I scored it from a second table, also at the top of `risk_register.py`, with a one line reason for each rule. Patient safety or hospital operations stopped scores 5, medical records of many patients scores 5, medical records of several patients scores 4, and data of one or a few patients scores 3. Someone with real knowledge of a hospital would probably score some of these differently, and that is fine. The point is that the reasoning is written down and can be argued with.

The score is likelihood times impact. Low is 1 to 6, Medium is 8 to 12 and High is 15 to 25.

## The risk register

I chose ten scenarios from the most common named actions. I skipped the "Unknown" rows. I left out two that ranked just below the top ten (physical disabled controls, 2.6%, and publishing error, 2.5%) and added stolen credentials (2.1%), because it is the largest named hacking variety and it is rising. That choice is mine and it is in the code comments.

| ID | Scenario | Likelihood | Impact | Score | Rating | ECC subdomain | NIST CSF 2.0 |
|---|---|---|---|---|---|---|---|
| R01 | Theft of devices and paper records | 5 | 4 | 20 | High | 2-14 Physical Security | Protect |
| R02 | Staff abusing their access to patient records | 5 | 4 | 20 | High | 2-2 Identity and Access Management | Protect |
| R03 | Ransomware | 4 (base 3, trend rule) | 5 | 20 | High | 2-9 Backup and Recovery Management | Recover |
| R04 | Loss of devices, media and files | 4 | 4 | 16 | High | 2-6 Mobile Devices Security | Protect |
| R05 | Careless disposal of old records and devices | 4 | 4 | 16 | High | 2-7 Data and Information Protection | Protect |
| R06 | Attacker using stolen staff passwords | 3 (base 2, trend rule) | 5 | 15 | High | 2-2 Identity and Access Management | Protect |
| R07 | Patient data sent to the wrong person | 4 | 3 | 12 | Medium | 2-7 Data and Information Protection | Protect |
| R08 | Phishing emails | 3 | 4 | 12 | Medium | 2-4 Email Protection | Protect |
| R09 | Staff taking patient data home or to personal accounts | 3 | 3 | 9 | Medium | 1-9 Cybersecurity in Human Resources | Govern |
| R10 | Staff storing or sharing patient data in the wrong place | 3 | 3 | 9 | Medium | 1-10 Cybersecurity Awareness and Training Program | Protect |

All ten are treated with mitigate. Avoiding them would mean stopping the activity, for example not keeping patient records, and accepting scores of 15 or 20 is not realistic. Each risk has two or three concrete controls and an owner role (CISO, IT manager, HR manager and so on) in `risk_register.csv`.

I mapped each risk to an ECC subdomain only, not to individual control numbers. I checked the subdomain names and numbers against the official ECC-2:2024 English PDF on the NCA website. This showed one thing to be careful about: in the official document, 1-9 is Cybersecurity in Human Resources and 1-10 is Cybersecurity Awareness and Training Program. I used those. The NIST CSF mapping is at function level only (Govern, Identify, Protect, Detect, Respond, Recover).

## How to run it

You need Python 3 and an internet connection for the first step. On Windows, in PowerShell:

1. `python -m venv .venv`
2. `.venv\Scripts\activate`
3. `pip install -r requirements.txt`
4. `python get_data.py` (downloads the VCDB file into `data/`)
5. `python analyze.py` (writes the summary CSVs and charts into `output/`)
6. `python risk_register.py` (writes `risk_register.csv`)
7. `python report.py` (writes `report.html`)

The `data/` folder is not committed. If the download fails, `get_data.py` says so and stops. It never makes up data. Only matplotlib is needed from outside the standard library.

## Limitations

VCDB only has publicly reported incidents, so it is biased toward incidents that get reported. Many of them are from the United States, where healthcare breaches must be disclosed. In the main window, 1,782 of the 2,167 healthcare incidents (82.2%) have a US victim. A Saudi hospital works under different rules, different systems and different reporting habits, so the numbers may not transfer well.

The counts show what gets reported, not the true probability of an incident. A threat that is rarely reported, or reported without detail, will look less likely than it is. The yearly gap described above adds to this, and the 2010 to 2019 window is old. Counts also come from a community maintained database, so I cannot claim they are complete or free of mistakes.

Impact scores are my judgement. The register describes a typical hospital, not a real one, so it has no asset inventory, no real systems and no existing controls. That means there is no residual risk calculation, and the treatments are general recommendations, not a plan for a specific organization. The ECC and NIST mapping is also at a high level.

## What I would add next

I would like to use data from Saudi or Gulf sources if I can find any, and compare it with the VCDB picture. I would also split hospitals from clinics and nursing homes, to see whether the risks differ. On the GRC side, I would add residual risk after the controls, a risk appetite line, and a mapping to individual ECC controls once I have read them closely. A sensitivity check on the likelihood thresholds would also help, to show how much the ranking changes when the bands move. Finally, I would let the impact scores be read from a small file, so a hospital could replace my judgement with its own.
