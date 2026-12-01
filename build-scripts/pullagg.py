import json, urllib.request, urllib.parse, sys, csv
rid, out = sys.argv[1:3]
rows=[]; off=0
while True:
    q=urllib.parse.urlencode({"resource_id":rid,"limit":32000,"offset":off})
    d=json.load(urllib.request.urlopen("https://www.data.qld.gov.au/api/3/action/datastore_search?"+q,timeout=300))["result"]
    fields=[f['id'] for f in d['fields'] if f['id']!='_id']; rows+=d['records']; off+=len(d['records'])
    if len(d['records'])<32000: break
w=csv.DictWriter(open(out,'w'),fieldnames=fields,extrasaction='ignore'); w.writeheader(); w.writerows(rows); print(out,len(rows))
