import io
import json
import shutil
import uuid
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "app_V6nonssh.py"
COLUMNS = ["Tag", "Interval", "Freewheel", "Delta", "Initialise", "Initialise Value"]
ROW = {
    "Tag": "7",
    "Interval": "T#1s",
    "Freewheel": "TRUE",
    "Delta": "FALSE",
    "Initialise": "TRUE",
    "Initialise Value": "1.5",
}
TAG_ROW = {
    "Index": "1", "Name": "Power", "Node Index": "1", "Enable": "TRUE",
    "Interval": "T#1s", "Multiplier": "1", "Bit Mask": "0", "Word Swap": "FALSE",
    "Byte Swap": "FALSE", "Data Type": "1", "Tag Type": "1", "FC Read": "3",
    "FC Write": "0", "Address": "100", "Length": "1", "Unit": "1",
}
NODE_ROW = {
    "Index": "1", "Name": "Meter", "Node Type": "1", "UID": "1",
    "Enable": "TRUE", "Serial Port": "1", "Baudrate": "9600", "Parity": "0",
    "Stop Bits": "1", "TCP Port": "502", "IP Address": "192.168.1.1", "Timeout": "T#1s",
}


@pytest.fixture
def app_path(tmp_path):
    path = tmp_path / APP.name
    shutil.copyfile(APP, path)
    return path


def click(app, label):
    next(button for button in app.button if button.label == label).click().run()
    assert not app.exception


def open_manager(app):
    click(app, "Create or Edit Profiles")
    app.selectbox(key="profile_choice").select("new").run()


def csv_upload(filename, rows):
    upload = io.BytesIO(pd.DataFrame(rows).to_csv(index=False).encode("utf-8"))
    upload.name = filename
    upload.file_id = filename
    return upload


def test_manual_create_edit_persist_and_apply(app_path):
    app = AppTest.from_file(str(app_path)).run()
    open_manager(app)
    app.selectbox(key="profile_target_input").select("Plant_Client").run()
    app.text_input(key="profile_name_input").set_value("PA330").run()
    app.session_state["profile_rows_editor"] = {
        "edited_rows": {},
        "added_rows": [ROW],
        "deleted_rows": [],
    }
    click(app, "Save Profile")
    profile_file = next((app_path.parent / "device_profiles").glob("*.json"))
    assert json.loads(profile_file.read_text(encoding="utf-8"))["templates"]["Plant_Client"] == [ROW]

    app.session_state["profile_rows_editor"] = {
        "edited_rows": {0: {"Tag": "9"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    click(app, "Save Profile")
    edited_row = {**ROW, "Tag": "9"}
    assert json.loads(profile_file.read_text(encoding="utf-8"))["templates"]["Plant_Client"] == [edited_row]

    app = AppTest.from_file(str(app_path)).run()
    assert app.selectbox(key="selected_device_profile").value
    app.session_state["table_df_Plant_Client"] = pd.DataFrame([ROW], columns=COLUMNS)
    app.session_state["ignored_validation_templates"].add("Plant_Client")
    click(app, "Apply Profile")
    assert app.session_state["table_df_Plant_Client"].to_dict(orient="records") == [ROW, edited_row]
    assert "Plant_Client" not in app.session_state["ignored_validation_templates"]
    assert app.radio(key="navigation_mode").value == "📝 Single Template Editor"
    assert app.selectbox(key="sb_template_select").value.startswith("Plant_Client.csv")
    app.run()
    assert app.session_state["table_df_Plant_Client"].to_dict(orient="records") == [ROW, edited_row]

    app.session_state["editor_Plant_Client"] = {
        "edited_rows": {0: {"Interval": "invalid"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    app.run()
    assert app.selectbox(key="sb_template_select").value == "Plant_Client.csv"
    assert app.session_state["table_df_Plant_Client"].iloc[0]["Interval"] == "invalid"

    next(radio for radio in app.radio if radio.label == "Apply mode").set_value("Replace rows").run()
    click(app, "Apply Profile")
    assert app.session_state["table_df_Plant_Client"].to_dict(orient="records") == [edited_row]
    app.run()
    assert app.session_state["table_df_Plant_Client"].to_dict(orient="records") == [edited_row]


def test_profile_application_can_be_undone(app_path):
    profile_id = str(uuid.uuid4())
    profiles = app_path.parent / "device_profiles"
    profiles.mkdir()
    profile_row = {**ROW, "Tag": "8"}
    (profiles / f"{profile_id}.json").write_text(
        json.dumps({"id": profile_id, "name": "Device", "template": "Plant_Client", "rows": [profile_row]}),
        encoding="utf-8",
    )
    app = AppTest.from_file(str(app_path)).run()
    original_rows = [{**ROW, "Tag": "3"}]
    app.session_state["table_df_Plant_Client"] = pd.DataFrame(original_rows, columns=COLUMNS)
    app.session_state["ignored_validation_templates"].add("Plant_Client")

    click(app, "Apply Profile")
    assert app.session_state["table_df_Plant_Client"].to_dict(orient="records") == [*original_rows, profile_row]
    assert "Plant_Client" not in app.session_state["ignored_validation_templates"]

    click(app, "Undo Profile Application")
    assert app.session_state["table_df_Plant_Client"].to_dict(orient="records") == original_rows
    assert app.session_state["ignored_validation_templates"] == {"Plant_Client"}
    assert "device_profile_undo" not in app.session_state


def test_capture_validation_and_delete(app_path):
    app = AppTest.from_file(str(app_path)).run()
    app.session_state["table_df_Plant_Client"] = pd.DataFrame([ROW], columns=COLUMNS)
    open_manager(app)
    app.selectbox(key="profile_target_input").select("Plant_Client").run()
    click(app, "Capture current template rows")
    click(app, "Save Profile")
    assert any("Profile name is required" in error.value for error in app.error)
    assert not (app_path.parent / "device_profiles").exists()

    app.text_input(key="profile_name_input").set_value("Captured").run()
    click(app, "Save Profile")
    profile_file = next((app_path.parent / "device_profiles").glob("*.json"))
    assert json.loads(profile_file.read_text(encoding="utf-8"))["templates"]["Plant_Client"] == [ROW]

    next(checkbox for checkbox in app.checkbox if checkbox.label == "Confirm deletion of this profile").check().run()
    click(app, "Delete Profile")
    assert not profile_file.exists()
    assert app.selectbox(key="profile_choice").value == "new_upload"


def test_invalid_profile_file_is_reported(app_path):
    profiles = app_path.parent / "device_profiles"
    profiles.mkdir()
    (profiles / "broken.json").write_text("{invalid", encoding="utf-8")
    app = AppTest.from_file(str(app_path)).run()
    assert not app.exception
    assert any("broken.json" in error.value for error in app.error)
    assert (profiles / "broken.json").read_text(encoding="utf-8") == "{invalid"


def test_apply_profile_does_not_reload_previous_upload(app_path):
    profile_id = str(uuid.uuid4())
    profiles = app_path.parent / "device_profiles"
    profiles.mkdir()
    (profiles / f"{profile_id}.json").write_text(
        json.dumps({"id": profile_id, "name": "Device", "template": "Plant_Client", "rows": [ROW]}),
        encoding="utf-8",
    )
    csv = pd.DataFrame([{**ROW, "Tag": "3"}], columns=COLUMNS).to_csv(index=False)
    uploaded_file = io.BytesIO(csv.encode("utf-8"))
    uploaded_file.name = "Plant_Client.csv"
    uploaded_file.file_id = "upload-id"
    app = AppTest.from_file(str(app_path)).run()
    app.selectbox(key="sb_quick_template_select").select("Plant_Client.csv").run()
    with patch("streamlit.file_uploader", return_value=uploaded_file):
        click(app, "Open in Editor")
        assert app.session_state["table_df_Plant_Client"].iloc[0]["Tag"] == "3"
        click(app, "Apply Profile")
        assert app.session_state["table_df_Plant_Client"]["Tag"].tolist() == ["3", "7"]
        app.run()
        assert app.session_state["table_df_Plant_Client"]["Tag"].tolist() == ["3", "7"]


def test_upload_edit_and_apply_both_device_templates(app_path):
    app = AppTest.from_file(str(app_path)).run()
    click(app, "Create or Edit Profiles")
    app.text_input(key="profile_upload_name").set_value("PA330").run()
    uploads = {
        "profile_upload_Plant_Tag": csv_upload("Plant_Tag.csv", [TAG_ROW]),
        "profile_upload_Plant_Node": csv_upload("Plant_Node.csv", [NODE_ROW]),
    }
    with patch("streamlit.file_uploader", side_effect=lambda *args, **kwargs: uploads.get(kwargs.get("key"))):
        click(app, "Create Profile")
    profile_file = next((app_path.parent / "device_profiles").glob("*.json"))
    profile = json.loads(profile_file.read_text(encoding="utf-8"))
    assert profile["templates"] == {"Plant_Tag": [TAG_ROW], "Plant_Node": [NODE_ROW]}
    assert app.selectbox(key="profile_choice").value == profile["id"]

    app.session_state["profile_rows_editor_Plant_Tag"] = {
        "edited_rows": {0: {"Name": "Updated power"}}, "added_rows": [], "deleted_rows": [],
    }
    app.session_state["profile_rows_editor_Plant_Node"] = {
        "edited_rows": {0: {"Name": "Updated meter"}}, "added_rows": [], "deleted_rows": [],
    }
    click(app, "Save Profile")
    edited_tag = {**TAG_ROW, "Name": "Updated power"}
    edited_node = {**NODE_ROW, "Name": "Updated meter"}
    assert json.loads(profile_file.read_text(encoding="utf-8"))["templates"] == {
        "Plant_Tag": [edited_tag], "Plant_Node": [edited_node],
    }

    other_id = str(uuid.uuid4())
    (profile_file.parent / f"{other_id}.json").write_text(
        json.dumps({"id": other_id, "name": "Other", "template": "Plant_Client", "rows": [ROW]}),
        encoding="utf-8",
    )
    app = AppTest.from_file(str(app_path)).run()
    click(app, "PA330")
    assert app.radio(key="navigation_mode").value == "🔧 Device Profiles"
    assert app.selectbox(key="profile_choice").value == profile["id"]
    assert app.selectbox(key="selected_device_profile").value == profile["id"]
    app.session_state["table_df_Plant_Tag"] = pd.DataFrame([TAG_ROW])
    app.session_state["table_df_Plant_Node"] = pd.DataFrame([NODE_ROW])
    click(app, "Apply Profile")
    assert app.session_state["table_df_Plant_Tag"].to_dict(orient="records") == [TAG_ROW, edited_tag]
    assert app.session_state["table_df_Plant_Node"].to_dict(orient="records") == [NODE_ROW, edited_node]
    app.run()
    assert app.session_state["table_df_Plant_Tag"].to_dict(orient="records") == [TAG_ROW, edited_tag]
    next(radio for radio in app.radio if radio.label == "Apply mode").set_value("Replace rows").run()
    click(app, "Apply Profile")
    assert app.session_state["table_df_Plant_Tag"].to_dict(orient="records") == [edited_tag]
    assert app.session_state["table_df_Plant_Node"].to_dict(orient="records") == [edited_node]
    click(app, "Undo Profile Application")
    assert app.session_state["table_df_Plant_Tag"].to_dict(orient="records") == [TAG_ROW, edited_tag]
    assert app.session_state["table_df_Plant_Node"].to_dict(orient="records") == [NODE_ROW, edited_node]


def test_upload_requires_both_valid_files(app_path):
    app = AppTest.from_file(str(app_path)).run()
    click(app, "Create or Edit Profiles")
    app.text_input(key="profile_upload_name").set_value("Device").run()
    uploads = {"profile_upload_Plant_Tag": csv_upload("Plant_Tag.csv", [TAG_ROW])}
    with patch("streamlit.file_uploader", side_effect=lambda *args, **kwargs: uploads.get(kwargs.get("key"))):
        click(app, "Create Profile")
        assert any("Upload both" in error.value for error in app.error)
        uploads["profile_upload_Plant_Node"] = csv_upload("Plant_Node.csv", [{"Wrong": "column"}])
        click(app, "Create Profile")
        assert any("Plant_Node.csv" in error.value and "Header mismatch" in error.value for error in app.error)
    assert not (app_path.parent / "device_profiles").exists()


def test_existing_single_template_profile_can_be_edited(app_path):
    profile_id = str(uuid.uuid4())
    profiles = app_path.parent / "device_profiles"
    profiles.mkdir()
    profile_file = profiles / f"{profile_id}.json"
    profile_file.write_text(
        json.dumps({"id": profile_id, "name": "Legacy", "template": "Plant_Client", "rows": [ROW]}),
        encoding="utf-8",
    )
    app = AppTest.from_file(str(app_path)).run()
    click(app, "Legacy")
    app.session_state["profile_rows_editor"] = {
        "edited_rows": {0: {"Tag": "12"}}, "added_rows": [], "deleted_rows": [],
    }
    click(app, "Save Profile")
    updated = {**ROW, "Tag": "12"}
    assert json.loads(profile_file.read_text(encoding="utf-8"))["templates"]["Plant_Client"] == [updated]
    click(app, "Apply Profile")
    assert app.session_state["table_df_Plant_Client"].to_dict(orient="records") == [updated]
