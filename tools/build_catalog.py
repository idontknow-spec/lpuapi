import json, re, collections

rows=[json.loads(l) for l in open("captures/calls.jsonl") if l.strip()]

GUID=re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
HWID=re.compile(r'\b[0-9a-f]{16}\b')
REG =re.compile(r'\b\d{8}\b')

def templ(path):
    p=GUID.sub('{accessToken}',path)
    p=HWID.sub('{deviceId}',p)
    p=REG.sub('{userId}',p)
    p=re.sub(r'/(CSE|INT|MTH|PEL|ECE|MEC)\w+$', '/{courseCode}', p)
    p=re.sub(r'/\d{4}-\d{4}$','/{session}',p)
    return p

cat=collections.OrderedDict()
for r in rows:
    key=(r['method'],r['host'],templ(r['path']))
    if key in cat: continue
    cat[key]={
        "method":r['method'],"host":r['host'],"path_template":key[2],
        "example_path":GUID.sub('<TOKEN>',HWID.sub('<DEVICE>',r['path'])),
        "req_content_type":r.get('req_content_type'),
        "req_body_shape": r['req_body'] if isinstance(r['req_body'],dict) else (type(r['req_body']).__name__ if r['req_body'] is not None else None),
        "status":r['status'],
        "resp_top_keys": list(r['resp_body'].keys())[:8] if isinstance(r['resp_body'],dict) else type(r['resp_body']).__name__,
    }

out=list(cat.values())
json.dump(out, open("captures/api_catalog.json","w"), indent=2, ensure_ascii=False)

# markdown spec
with open("rea/API_SPEC.md","w") as f:
    f.write("# LPU Touch API — observed spec (from live capture)\n\n")
    f.write("Secrets redacted. Placeholders: {userId}=reg no, {accessToken}=session GUID, {deviceId}=device id.\n\n")
    byhost=collections.defaultdict(list)
    for e in out: byhost[e['host']].append(e)
    for host in sorted(byhost):
        f.write(f"\n## {host}\n\n")
        for e in sorted(byhost[host],key=lambda x:x['path_template']):
            f.write(f"- `{e['method']} {e['path_template']}` → {e['status']}\n")
            if isinstance(e['req_body_shape'],dict):
                f.write(f"    - body keys: {list(e['req_body_shape'].keys())}\n")
            if isinstance(e['resp_top_keys'],list):
                f.write(f"    - resp keys: {e['resp_top_keys']}\n")
print("catalog entries:", len(out))
print("hosts:", sorted({e['host'] for e in out}))
