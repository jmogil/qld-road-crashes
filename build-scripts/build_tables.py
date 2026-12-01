"""Pack the data.qld aggregate crash tables + QLD ERP by age/sex into data/tables.js."""
import csv, json, sys, collections
D, POP, OUT = sys.argv[1:4]
REGS = ["Brisbane", "Central", "Far Northern", "North Coast", "Northern", "South Eastern", "Southern", "Unknown"]
CSEV = ["Fatal", "Hospitalisation", "Medical treatment", "Minor injury", "Property damage only"]
CASEV = ["Fatality", "Hospitalised", "Medically treated", "Minor injury"]
AGES = ["0 to 16", "17 to 24", "25 to 29", "30 to 39", "40 to 49", "50 to 59", "60 to 74", "75 and over", "Unknown"]
SEXES = ["Male", "Female", "Unknown"]
yr = lambda r: int(r['Crash_Year']) - 2001
reg = lambda v: REGS.index(v)
I = lambda v: int(float(v or 0))
def rd(name): return list(csv.DictReader(open(f'{D}/{name}.csv')))

out = {"years": [2001, 2025], "regions": REGS, "crashSev": CSEV, "casSev": CASEV, "ages": AGES, "sexes": SEXES}

# casualties: year, region, severity, age, sex, road user, count
RU = ["Driver", "Passenger", "Pedestrian", "Motorcyclist", "Bicyclist", "Other"]
out["roadUsers"] = RU
out["casualties"] = [[yr(r), reg(r['Crash_Police_Region']), CASEV.index(r['Casualty_Severity']), AGES.index(r['Casualty_AgeGroup']),
                      SEXES.index(r['Casualty_Gender']), RU.index(r['Casualty_RoadUserType']), I(r['Casualty_Count'])] for r in rd('casualties')]

# restraints
RRU = ["Vehicle Occupant", "Motorcyclist", "Bicyclist"]
USE = ["Restrained", "Unrestrained", "Restraint Use Not determined", "Helmet Worn", "Helmet Not Worn", "Helmet Use Not determined", "Not applicable"]
out["restraintUsers"] = RRU; out["restraintUse"] = USE
out["restraints"] = [[yr(r), reg(r['Crash_PoliceRegion']), CASEV.index(r['Casualty_Severity']), AGES.index(r['Casualty_AgeGroup']),
                      SEXES.index(r['Casualty_Gender']), RRU.index(r['Casualty_Road_User_Type']), USE.index(r['Casualty_Restraint_Helmet_Use']), I(r['Casualty_Count'])] for r in rd('restraints')]

def flagged(name, flags, cnt, cas):
    rows = []
    for r in rd(name):
        b = sum(1 << k for k, f in enumerate(flags) if r[f] == 'Yes')
        rows.append([yr(r), reg(r['Crash_Police_Region']), CSEV.index(r['Crash_Severity']), b, I(r[cnt])] + [I(r[c]) for c in cas])
    return rows
out["driverFlags"] = ["Male driver", "Female driver", "Young driver (16–24)", "Senior driver (60+)", "Provisional licence", "Overseas licence", "Unlicensed driver"]
out["drivers"] = flagged('drivers', ['Involving_Male_Driver', 'Involving_Female_Driver', 'Involving_Young_Driver_16-24', 'Involving_Senior_Driver_60plus',
                                     'Involving_Provisional_Driver', 'Involving_Overseas_Licensed_Driver', 'Involving_Unlicensed_Driver'],
                         'Count_Crashes', ['Count_Casualty_Fatality', 'Count_Casualty_Hospitalised', 'Count_Casualty_MedicallyTreated', 'Count_Casualty_MinorInjury'])
out["vehicleFlags"] = ["Motorcycle/moped", "Truck", "Bus"]
out["vehicles"] = flagged('vehicles', ['Involving_Motorcycle_Moped', 'Involving_Truck', 'Involving_Bus'], 'Count_Crashes',
                          ['Count_Casualty_Fatality', 'Count_Casualty_Hospitalised', 'Count_Casualty_MedicallyTreated', 'Count_Casualty_MinorInjury'])
out["factorFlags"] = ["Drink driving", "Driver speed", "Fatigued driver", "Defective vehicle"]
out["factors"] = flagged('factors', ['Involving_Drink_Driving', 'Involving_Driver_Speed', 'Involving_Fatigued_Driver', 'Involving_Defective_Vehicle'],
                         'Count_Crashes', ['Count_Fatality', 'Count_Hospitalised', 'Count_Medically_Treated', 'Count_Minor_Injury'])

# QLD ERP at 30 June (ERP_Q, June quarter), single year of age x sex -> casualty age bands, plus 16-24 and 60+
bands = [(0, 16), (17, 24), (25, 29), (30, 39), (40, 49), (50, 59), (60, 74), (75, 200)]
pop = collections.defaultdict(lambda: [[0] * 25 for _ in range(len(bands))])  # sex -> band -> year
young = [0] * 25; senior = [0] * 25; total = [0] * 25
for r in csv.DictReader(open(f'{POP}/erpq.csv')):
    if not r['TIME_PERIOD'].endswith('Q2') or not r['AGE'].isdigit(): continue
    y = int(r['TIME_PERIOD'][:4]) - 2001
    if not 0 <= y < 25: continue
    a, v, s = int(r['AGE']), int(float(r['OBS_VALUE'])), int(r['SEX']) - 1
    if a > 115: continue
    for b, (lo, hi) in enumerate(bands):
        if lo <= a <= hi: pop[s][b][y] += v
    total[y] += v
    if 16 <= a <= 24: young[y] += v
    if a >= 60: senior[y] += v
out["erp"] = {"total": total, "male": pop[0], "female": pop[1], "young16_24": young, "senior60": senior, "source": "ABS ERP_Q, 30 June, Queensland"}
print('ERP total 2001, 2025:', total[0], total[-1])
for k in ['casualties', 'restraints', 'drivers', 'vehicles', 'factors']: print(k, len(out[k]))
open(f'{OUT}/tables.js', 'w').write('window.TABLES=' + json.dumps(out, separators=(',', ':')) + ';\n')
