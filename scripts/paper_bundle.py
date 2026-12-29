"""Create a flat, portable manuscript source archive after building the paper."""
from pathlib import Path
import tarfile
import tempfile
import shutil

output = Path('build/paper-source.tar.gz')
output.parent.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ('technical-report.tex','technical-report.bbl','refs.bib',
                 'mesh.tex','schedule.tex','banks.tex','efficiency.tex'):
        shutil.copy(Path('docs')/name,root)
    shutil.copy('results/processed/pairs.csv',root)
    plots = Path('docs/projections.tex').read_text()
    (root/'projections.tex').write_text(plots.replace('../results/processed/pairs.csv','pairs.csv'))
    main = root/'technical-report.tex'
    main.write_text(main.read_text().replace(r'\graphicspath{{../results/figures/}}',''))
    with tarfile.open(output,'w:gz') as archive:
        for path in sorted(root.iterdir()):
            archive.add(path,arcname=path.name)
print(output)
