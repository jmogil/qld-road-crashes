import json, urllib.request, urllib.parse, sys, time
RID="e88943c0-5968-4972-a15f-38e120d72ec0"
F=["Crash_Ref_Number","Crash_Severity","Crash_Year","Crash_Month","Crash_Day_Of_Week","Crash_Hour","Crash_Nature","Crash_Type","Crash_Longitude","Crash_Latitude","Crash_Street","Loc_Suburb","Crash_Controlling_Authority","Crash_Speed_Limit","Crash_Lighting_Condition","Crash_Road_Surface_Condition","Crash_DCA_Group_Description","Count_Casualty_Fatality","Count_Casualty_Hospitalised","Count_Casualty_MedicallyTreated","Count_Casualty_MinorInjury","Count_Casualty_Total","Count_Unit_Motorcycle_Moped","Count_Unit_Truck","Count_Unit_Bicycle","Count_Unit_Pedestrian","Count_Unit_Bus"]
out=open(sys.argv[1],"w"); off=0; N=32000
while True:
    q=urllib.parse.urlencode({"resource_id":RID,"limit":N,"offset":off,"fields":",".join(F),"sort":"_id"})
    for a in range(5):
        try:
            d=json.load(urllib.request.urlopen("https://www.data.qld.gov.au/api/3/action/datastore_search?"+q,timeout=300))["result"]; break
        except Exception as e: print("retry",e,flush=True); time.sleep(5)
    recs=d["records"]
    for r in recs: out.write(json.dumps([r[f] for f in F])+"\n")
    off+=len(recs); print(off,flush=True)
    if len(recs)<N: break
