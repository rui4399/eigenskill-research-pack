from pathlib import Path
import zipfile
root=Path(__file__).resolve().parents[1]
doc=root/'EIGENSKILL_COMPLETE_EXPERIMENT_DOSSIER_2026-11-08.md'
archive=root/'EIGENSKILL_COMPLETE_EXPERIMENT_DOSSIER_2026-11-08.zip'
text=doc.read_text(encoding='utf-8')
reports={p.name for p in root.glob('*.md') if p!=doc}
appendix={line.split('`')[1] for line in text.splitlines() if line.startswith('### 原报告 ') and '`' in line}
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    archive_reports={Path(n).name for n in z.namelist() if n.startswith('original_reports/')}
assert reports==appendix==archive_reports,(len(reports),len(appendix),len(archive_reports))
assert all(s in text for s in ['18/24','12/12','+1.7 pp','0/100'])
print({'reports':len(reports),'appendix':len(appendix),'zip_original_reports':len(archive_reports),'sections':sum(line.startswith('## ') for line in text.splitlines()),'bytes':doc.stat().st_size,'zip_valid':True})
