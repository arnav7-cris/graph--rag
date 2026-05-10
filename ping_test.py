import urllib.request, json

req = urllib.request.Request(
    'http://localhost:8001/api/analyze',
    data=json.dumps({'patient_id': '8222157', 'drug': 'insulin'}).encode(),
    headers={'Content-Type': 'application/json'},
    method='POST'
)
try:
    res = urllib.request.urlopen(req, timeout=30)
    data = json.loads(res.read())
    print('LLM response preview:', data['llm']['response'][:300])
    print()
    print('GraphRAG response preview:', data['graphRag']['response'][:300])
except Exception as e:
    print('Error:', e)
