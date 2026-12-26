import ast
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import pandas as pd


PROJECT = Path(__file__).resolve().parents[1]
NOTEBOOK = json.loads((PROJECT / "starter.ipynb").read_text(encoding="utf-8"))


def code_cell(fragment):
    matches = [
        "".join(cell["source"])
        for cell in NOTEBOOK["cells"]
        if cell["cell_type"] == "code" and fragment in "".join(cell["source"])
    ]
    if len(matches) != 1:
        raise AssertionError(f"Expected one code cell containing {fragment!r}")
    return matches[0]


class ProjectTests(unittest.TestCase):
    def test_notebook_and_workflow_syntax(self):
        for index, cell in enumerate(NOTEBOOK["cells"]):
            if cell["cell_type"] == "code":
                source = "\n".join(
                    line
                    for line in cell["source"]
                    if not line.lstrip().startswith(("!", "%"))
                )
                ast.parse(source, filename=f"notebook cell {index}")
        ast.parse((PROJECT / "lambda.py").read_text(encoding="utf-8"))
        with (PROJECT / "step_function.json").open(encoding="utf-8") as file:
            json.load(file)

    def test_metadata_uses_discovered_labels(self):
        namespace = {"pd": pd, "bicycle_label": 42, "motorcycle_label": 7}
        source = code_cell("def to_metadata_file(")
        function = source.split("\nto_metadata_file(", 1)[0]
        exec(function, namespace)
        data = pd.DataFrame(
            {"row": [10, 11], "labels": [42, 7], "filenames": ["bike.png", "moto.png"]}
        )
        with tempfile.TemporaryDirectory() as directory:
            prefix = Path(directory) / "train"
            namespace["to_metadata_file"](data, str(prefix))
            self.assertEqual(
                (Path(directory) / "train.lst").read_text(encoding="utf-8").splitlines(),
                ["10\t0\tbike.png", "11\t1\tmoto.png"],
            )

    def test_capture_reader_includes_all_records_in_each_file(self):
        namespace = {"json": json, "Path": Path}
        exec(code_cell("def load_capture_records("), namespace)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "nested").mkdir()
            (root / "first.jsonl").write_text('{"id": 1}\n\n{"id": 2}\n', encoding="utf-8")
            (root / "nested" / "second.jsonl").write_text('{"id": 3}\n', encoding="utf-8")
            (root / "ignore.txt").write_text('{"id": 4}\n', encoding="utf-8")
            self.assertEqual(
                namespace["load_capture_records"](root),
                [{"id": 1}, {"id": 2}, {"id": 3}],
            )
            (root / "first.jsonl").write_text("{invalid}\n", encoding="utf-8")
            with self.assertRaises(json.JSONDecodeError):
                namespace["load_capture_records"](root)

    def test_visualizations_match_filter_default_and_boundary(self):
        plt = mock.MagicMock()
        confidence_ax = mock.MagicMock()
        count_ax = mock.MagicMock()
        plt.subplots.return_value = (mock.MagicMock(), (confidence_ax, count_ax))
        namespace = {
            "plt": plt,
            "json_data": [([0.93, 0.07], "first"), ([0.929, 0.071], "second")],
            "simple_getter": lambda record: record,
        }
        exec(code_cell("# Populate the data for the x and y axis"), namespace)
        exec(code_cell("# Build a monitoring view"), namespace)
        self.assertEqual(namespace["THRESHOLD"], 0.93)
        self.assertEqual(plt.scatter.call_args.kwargs["c"], ["b", "r"])
        self.assertEqual(plt.axhline.call_args.kwargs["y"], 0.93)
        self.assertEqual(confidence_ax.axhline.call_args.args[0], 0.93)
        self.assertEqual(count_ax.bar.call_args.args[1], [1, 1])

        with mock.patch.dict("sys.modules", {"boto3": mock.MagicMock()}):
            lambda_namespace = {}
            exec((PROJECT / "lambda.py").read_text(encoding="utf-8"), lambda_namespace)
        with mock.patch.dict(os.environ, {}, clear=True):
            handler = lambda_namespace["filter_inferences_handler"]
            self.assertEqual(handler({"inferences": [0.93, 0.07]}, None)["statusCode"], 200)
            with self.assertRaisesRegex(RuntimeError, "THRESHOLD_CONFIDENCE_NOT_MET"):
                handler({"inferences": [0.929, 0.071]}, None)


if __name__ == "__main__":
    unittest.main()
