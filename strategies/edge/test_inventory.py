from pathlib import Path
import csv


def test_every_documented_variant_has_its_own_result_and_code_links():
    package = Path(__file__).resolve().parent
    sweep = package.parents[1] / "reports/strategy-sweep"
    with (sweep/"all-trials.tsv").open() as stream:
        rows = list(csv.DictReader(stream,delimiter="\t"))
    for page in (sweep/"ideas").glob("*.md"):
        folder = package/"rules"/page.stem
        with (folder/"results.tsv").open() as stream:
            assert list(csv.DictReader(stream,delimiter="\t")) == [
                r for r in rows if r["strategy"]==page.stem]
        assert "Implementation" in (folder/"README.md").read_text()
