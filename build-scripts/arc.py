import json, urllib.request, urllib.parse, sys
base, where, fields, out, off_ = sys.argv[1:6]
feats=[]; o=0
while True:
    q=urllib.parse.urlencode({"where":where,"outFields":fields,"outSR":4326,"f":"geojson","resultOffset":o,"resultRecordCount":1000,"geometryPrecision":5,"maxAllowableOffset":off_,"returnGeometry":"true","orderByFields":"objectid"})
    d=json.load(urllib.request.urlopen(base+"/query?"+q,timeout=300))
    fs=d.get("features",[]); feats+=fs; o+=len(fs)
    if len(fs)<1000: break
json.dump({"type":"FeatureCollection","features":feats},open(out,"w"))
print(out,len(feats))
