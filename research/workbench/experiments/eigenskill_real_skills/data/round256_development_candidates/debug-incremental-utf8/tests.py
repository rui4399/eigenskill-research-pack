import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import product
for text in ['', 'abc', '\u03bb', '\U0001f642', 'A\u03bb\U0001f642Z', '\u4e2d\u6587']:
    raw=text.encode('utf-8')
    # Every subset of internal byte boundaries, including splits inside code points.
    for cut in product([False,True],repeat=max(0,len(raw)-1)):
        boundaries=[0]+[i+1 for i,yes in enumerate(cut) if yes]+[len(raw)]
        chunks=[raw[a:b] for a,b in zip(boundaries,boundaries[1:])]
        chunks=[b'']+chunks+[b'']; saved=list(chunks)
        assert solution.decode_chunks(chunks)==text and chunks==saved

print('REGRESSION_PASS')
