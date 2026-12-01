import json, urllib.request, urllib.parse
RID="e88943c0-5968-4972-a15f-38e120d72ec0"; out=open('/home/claude/data/region.jsonl','w'); off=0
while True:
    q=urllib.parse.urlencode({"resource_id":RID,"limit":32000,"offset":off,"fields":"Crash_Ref_Number,Loc_Police_Region,Loc_Police_District","sort":"_id"})
    d=json.load(urllib.request.urlopen("https://www.data.qld.gov.au/api/3/action/datastore_search?"+q,timeout=300))["result"]
    for r in d["records"]: out.write(json.dumps([r["Crash_Ref_Number"],r["Loc_Police_Region"],r["Loc_Police_District"]])+"\n")
    off+=len(d["records"])
    if len(d["records"])<32000: break
print(off)
