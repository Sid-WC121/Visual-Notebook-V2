from __future__ import annotations

import zipfile
from io import BytesIO

import polars as pl

from visual_notebook.controller import Controller
from visual_notebook.data.loader import load_from_path
from visual_notebook.domain.operations import get_operation


def test_load_from_path_auto_prepares_dirty_dates_and_numbers(tmp_path):
    csv_path = tmp_path / "dirty.csv"
    csv_path.write_bytes(
        b"pickup_time,amount,label\n"
        b"\x962015-01-15 19:05:39,12.5, A \n"
        b"2015-01-15 20:05:39,7.0,B\n"
    )

    df = load_from_path("dirty.csv", csv_path).collect()

    assert df.schema["pickup_time"].is_temporal()
    assert df.schema["amount"].is_float()
    assert df["pickup_time"][0].year == 2015
    assert df["label"].to_list() == ["A", "B"]


def test_controller_can_export_notebook_after_path_upload(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("x,y\n1,a\n2,b\n")

    controller = Controller()
    controller.load_dataset_path("data.csv", csv_path)
    assert controller.last_error is None

    data = controller.export_notebook_zip(
        [{"type": "table", "stateId": controller.history.root.id, "opChain": []}]
    )
    with zipfile.ZipFile(BytesIO(data), "r") as zf:
        assert "data.csv" in zf.namelist()
        assert "notebook.json" in zf.namelist()
        assert zf.read("data.csv") == b"x,y\n1,a\n2,b\n"


def test_generic_derive_operations():
    lf = pl.LazyFrame(
        {
            "a": [1, 2, 3],
            "b": [4, 5, 6],
            "start": [
                "2024-01-01 00:00:00",
                "2024-01-01 01:00:00",
                "2024-01-01 02:00:00",
            ],
            "end": [
                "2024-01-01 02:00:00",
                "2024-01-01 04:00:00",
                "2024-01-01 08:00:00",
            ],
            "code": [1, 2, 3],
        }
    ).with_columns(
        pl.col("start").str.strptime(pl.Datetime, "%Y-%m-%d %H:%M:%S"),
        pl.col("end").str.strptime(pl.Datetime, "%Y-%m-%d %H:%M:%S"),
    )

    lf = get_operation("date_diff").apply(
        lf, {"left": "end", "right": "start", "unit": "hours", "new_name": "hours"}
    )
    lf = get_operation("create_column").apply(
        lf, {"inputs": ["a", "b"], "operator": "+", "new_name": "total"}
    )
    lf = get_operation("derive_datetime_part").apply(
        lf, {"column": "start", "part": "hour", "new_name": "hour"}
    )
    lf = get_operation("recode_values").apply(
        lf, {"column": "code", "new_name": "payment", "mapping": "1 = Card\n2 = Cash"}
    )
    lf = get_operation("derive_conditional_value").apply(
        lf,
        {
            "new_name": "expected",
            "if_column": "a",
            "operator": ">",
            "compare_to": "value",
            "if_value": "1",
            "right_column": "",
            "then_value": "10",
            "else_value": "0",
        },
    )

    df = lf.collect()
    assert df["hours"].to_list() == [2.0, 3.0, 6.0]
    assert df["total"].to_list() == [5, 7, 9]
    assert df["hour"].to_list() == [0, 1, 2]
    assert df["payment"].to_list() == ["Card", "Cash", "3"]
    assert df["expected"].to_list() == [0, 10, 10]


def test_keep_rows_where_supports_column_comparison():
    lf = pl.LazyFrame({"actual": [1.0, 2.0, 3.0], "expected": [1.0, 0.0, 3.0]})

    df = get_operation("filter_range").apply(
        lf,
        {
            "column": "actual",
            "operator": "=",
            "compare_to": "column",
            "value": "",
            "max_value": "",
            "right_column": "expected",
        },
    ).collect()

    assert df["actual"].to_list() == [1.0, 3.0]


def test_taxi_quality_pipeline_with_generic_primitives():
    controller = Controller()
    controller.load_dataset(
        "yellow_sample.csv",
        (
            b"pickup_time,dropoff_time,passenger_count,trip_distance,"
            b"pickup_longitude,pickup_latitude,dropoff_longitude,dropoff_latitude,"
            b"payment_type,fare_amount,overnight_tax,mta_tax,tolls_amount,"
            b"improvement_surcharge,total_amount\n"
            b"\x962016-01-15 01:00:00,2016-01-15 01:30:00,1,2.0,"
            b"-73.9,40.7,-73.8,40.8,1,10.0,1.0,0.5,0.0,0.3,11.8\n"
            b"2016-01-15 01:00:00,2016-01-15 20:30:00,1,2.0,"
            b"-73.9,40.7,-73.8,40.8,2,10.0,1.0,0.5,0.0,0.3,11.8\n"
            b"2016-01-15 10:00:00,2016-01-15 10:30:00,0,2.0,"
            b"-73.9,40.7,-73.8,40.8,2,10.0,0.0,0.5,0.0,0.3,10.8\n"
            b"2016-01-15 10:00:00,2016-01-15 10:30:00,1,8.0,"
            b"-73.9,40.7,-73.8,40.8,2,20.0,0.0,0.5,0.0,0.3,20.8\n"
        ),
    )

    assert controller.last_error is None
    steps = [
        ("recode_values", {"column": "payment_type", "new_name": "payment_label", "mapping": "1 = Credit card\n2 = Cash"}),
        ("filter_range", {"column": "passenger_count", "operator": ">", "compare_to": "value", "value": "0", "max_value": "", "right_column": ""}),
        ("filter_range", {"column": "pickup_latitude", "operator": "between", "compare_to": "value", "value": "38", "max_value": "43", "right_column": ""}),
        ("filter_range", {"column": "pickup_longitude", "operator": "between", "compare_to": "value", "value": "-78", "max_value": "-69", "right_column": ""}),
        ("date_diff", {"left": "dropoff_time", "right": "pickup_time", "unit": "hours", "new_name": "duration_hours"}),
        ("filter_range", {"column": "duration_hours", "operator": "between", "compare_to": "value", "value": "0", "max_value": "12", "right_column": ""}),
        ("derive_datetime_part", {"column": "pickup_time", "part": "hour", "new_name": "pickup_hour"}),
        ("derive_conditional_value", {"new_name": "expected_mta_tax", "if_column": "trip_distance", "operator": "<", "compare_to": "value", "if_value": "5", "right_column": "", "then_value": "0.5", "else_value": "0.0"}),
        ("filter_range", {"column": "mta_tax", "operator": "=", "compare_to": "column", "value": "", "max_value": "", "right_column": "expected_mta_tax"}),
        ("derive_conditional_value", {"new_name": "expected_overnight_tax", "if_column": "pickup_hour", "operator": "<", "compare_to": "value", "if_value": "6", "right_column": "", "then_value": "1.0", "else_value": "0.0"}),
        ("filter_range", {"column": "overnight_tax", "operator": "=", "compare_to": "column", "value": "", "max_value": "", "right_column": "expected_overnight_tax"}),
        ("create_column", {"inputs": ["fare_amount", "overnight_tax", "mta_tax", "tolls_amount", "improvement_surcharge"], "operator": "+", "new_name": "expected_total_amount"}),
        ("filter_range", {"column": "total_amount", "operator": "=", "compare_to": "column", "value": "", "max_value": "", "right_column": "expected_total_amount"}),
    ]

    state_id = None
    for op_id, params in steps:
        result = controller.execute(op_id, params, from_state_id=state_id)
        state_id = result["state_id"]

    assert controller.history is not None
    df = controller.history.current.lf.collect()
    assert df.height == 1
    assert df["payment_label"].to_list() == ["Credit card"]
