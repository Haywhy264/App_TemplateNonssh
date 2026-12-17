from __future__ import annotations

import io
import ipaddress
import json
import os
import posixpath
import re
import tarfile
import tempfile
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, TypedDict

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Site Configuration Tool - Version 6",
    layout="wide",
    page_icon="⚙️",
)

# ---------------------------------------------------------------------------
# Template Schemas & Configurations (Full V3 Compatibility)
# ---------------------------------------------------------------------------

logo_path = os.path.join(os.path.dirname(__file__), "assets", "Gridbeyond logo.jpg")
header_col1, header_col2 = st.columns([1.4, 3])
with header_col1:
    if os.path.exists(logo_path):
        st.image(logo_path, width=260)
with header_col2:
    st.markdown(
        "<div style='font-size: 4.2rem; font-weight: 700; letter-spacing: -0.04em; color: #2d3d7b; margin-top: 0.8rem;'>Site Configuration Tool</div>",
        unsafe_allow_html=True,
    )

PAGE_CONFIGS: Dict[str, dict] = {
    "Plant_Tag": {
        "title": "Plant Tag CSV Builder",
        "headers": [
            "Index",
            "Name",
            "Node Index",
            "Enable",
            "Interval",
            "Multiplier",
            "Bit Mask",
            "Word Swap",
            "Byte Swap",
            "Data Type",
            "Tag Type",
            "FC Read",
            "FC Write",
            "Address",
            "Length",
            "Unit",
        ],
        "integer_columns": {
            "Index",
            "Node Index",
            "Bit Mask",
            "Data Type",
            "Tag Type",
            "FC Read",
            "FC Write",
            "Address",
            "Length",
            "Unit",
        },
        "float_columns": {"Multiplier"},
        "boolean_columns": {"Enable", "Word Swap", "Byte Swap"},
        "interval_columns": {"Interval"},
        "required_text_columns": {"Name"},
        "ipv4_columns": set(),
        "default_filename": "Plant_Tag.csv",
    },
    "Plant_Node": {
        "title": "Plant Node CSV Builder",
        "headers": [
            "Index",
            "Name",
            "Node Type",
            "UID",
            "Enable",
            "Serial Port",
            "Baudrate",
            "Parity",
            "Stop Bits",
            "TCP Port",
            "IP Address",
            "Timeout",
        ],
        "integer_columns": {
            "Index",
            "Node Type",
            "UID",
            "Serial Port",
            "Baudrate",
            "Parity",
            "Stop Bits",
            "TCP Port",
        },
        "float_columns": set(),
        "boolean_columns": {"Enable"},
        "interval_columns": {"Timeout"},
        "required_text_columns": {"Name", "IP Address"},
        "ipv4_columns": {"IP Address"},
        "default_filename": "Plant_Node.csv",
    },
    "Plant_Client": {
        "title": "Plant Client CSV Builder",
        "headers": [
            "Tag",
            "Interval",
            "Freewheel",
            "Delta",
            "Initialise",
            "Initialise Value",
        ],
        "integer_columns": {"Tag"},
        "float_columns": {"Initialise Value"},
        "boolean_columns": {"Freewheel", "Delta", "Initialise"},
        "interval_columns": {"Interval"},
        "required_text_columns": set(),
        "ipv4_columns": set(),
        "default_filename": "Plant_Client.csv",
    },
    "MCLHB_Tags": {
        "title": "MCLHB Tags CSV Builder",
        "headers": [
            "Control Tag",
            "Name",
            "Unit",
            "Enable",
            "Toggle or Count",
            "Start Value",
            "End Value",
            "Count Step",
            "Interval",
        ],
        "integer_columns": {"Toggle or Count", "Count Step"},
        "float_columns": {"Start Value", "End Value"},
        "boolean_columns": {"Enable"},
        "interval_columns": {"Interval"},
        "required_text_columns": {"Control Tag", "Name"},
        "ipv4_columns": set(),
        "default_filename": "MCLHB_Tags.csv",
    },
    "MCLHYST_Tags": {
        "title": "MCLHYST Tags CSV Builder",
        "headers": [
            "Control Tag/Enable",
            "Name/Input Low",
            "Unit/Output Low",
            "Input Tag/Mid Enable",
            "Source Tag/Output Mid",
            "Interval/Input High",
            "Blank/Output High",
            "Blank/Plan ID",
        ],
        "integer_columns": set(),
        "float_columns": set(),
        "boolean_columns": set(),
        "interval_columns": set(),
        "required_text_columns": {"Control Tag/Enable"},
        "ipv4_columns": set(),
        "default_filename": "MCLHYST_Tags.csv",
    },
    "MCLHYSTDYN_Tags": {
        "title": "MCLHYSTDYN Tags CSV Builder",
        "headers": [
            "Control Tag",
            "Name",
            "Unit",
            "Input Tag",
            "Interval",
            "Start",
            "End",
            "Step Size",
            "Steps",
            "Default Output",
        ]
        + [f"Output Step {i}" for i in range(1, 55)],
        "integer_columns": {"Steps"},
        "float_columns": {"Start", "End", "Step Size", "Default Output"}
        | {f"Output Step {i}" for i in range(1, 55)},
        "boolean_columns": set(),
        "interval_columns": {"Interval"},
        "required_text_columns": {"Control Tag", "Name"},
        "ipv4_columns": set(),
        "default_filename": "MCLHYSTDYN_Tags.csv",
    },
    "JSON_TCP_Servers": {
        "title": "JSON TCP Servers Config Builder",
        "headers": ["Port", "Enable", "Idle Time", "Authentication"],
        "integer_columns": {"Port"},
        "float_columns": set(),
        "boolean_columns": {"Enable", "Authentication"},
        "interval_columns": {"Idle Time"},
        "required_text_columns": set(),
        "ipv4_columns": set(),
        "default_filename": "JSON_TCP_Servers.csv",
    },
    "MCLFSM_Tags": {
        "title": "MCLFSM Tags CSV Builder",
        "headers": [
            "Control Tag",
            "Name",
            "Unit",
            "State",
            "State Name",
            "Event Tag",
            "Next State",
            "Enable Event",
            "Event Input Value",
            "Event Output Enable",
            "Event Output Value",
            "Timer",
            "Allow Refresh",
        ],
        "integer_columns": {"State", "Next State"},
        "float_columns": {"Event Input Value", "Event Output Value"},
        "boolean_columns": {"Enable Event", "Event Output Enable", "Allow Refresh"},
        "interval_columns": {"Timer"},
        "required_text_columns": {"Control Tag", "Name", "State Name"},
        "ipv4_columns": set(),
        "default_filename": "MCLFSM_Tags.csv",
    },
    "MCLPROP_Tags": {
        "title": "MCLPROP Tags CSV Builder",
        "headers": [
            "Control Tag",
            "Name",
            "Unit",
            "Input Tag",
            "Source Tag",
            "Source Enable Value",
            "Default Enable",
            "Default Value",
            "Interval",
            "P1 Enable",
            "P1 Input",
            "P1 Output",
            "P2 Enable",
            "P2 Input",
            "P2 Output",
            "P3 Enable",
            "P3 Input",
            "P3 Output",
            "P4 Enable",
            "P4 Input",
            "P4 Output",
            "P5 Enable",
            "P5 Input",
            "P5 Output",
            "P6 Enable",
            "P6 Input",
            "P6 Output",
        ],
        "integer_columns": set(),
        "float_columns": {
            "Source Enable Value",
            "Default Value",
            "P1 Input",
            "P1 Output",
            "P2 Input",
            "P2 Output",
            "P3 Input",
            "P3 Output",
            "P4 Input",
            "P4 Output",
            "P5 Input",
            "P5 Output",
            "P6 Input",
            "P6 Output",
        },
        "boolean_columns": {
            "Default Enable",
            "P1 Enable",
            "P2 Enable",
            "P3 Enable",
            "P4 Enable",
            "P5 Enable",
            "P6 Enable",
        },
        "interval_columns": {"Interval"},
        "required_text_columns": {"Control Tag", "Name"},
        "ipv4_columns": set(),
        "default_filename": "MCLPROP_Tags.csv",
    },
    "ModbusTCP_Servers": {
        "title": "ModbusTCP Servers CSV Builder",
        "headers": ["Index", "Enable", "Port"],
        "integer_columns": {"Index", "Port"},
        "float_columns": set(),
        "boolean_columns": {"Enable"},
        "interval_columns": set(),
        "required_text_columns": set(),
        "ipv4_columns": set(),
        "default_filename": "ModbusTCP_Servers.csv",
    },
    "ModbusTCP_Servers_UID": {
        "title": "ModbusTCP Servers UID CSV Builder",
        "headers": ["Index", "Name", "UID"],
        "integer_columns": {"Index", "UID"},
        "float_columns": set(),
        "boolean_columns": set(),
        "interval_columns": set(),
        "required_text_columns": {"Name"},
        "ipv4_columns": set(),
        "default_filename": "ModbusTCP_Servers_UID.csv",
    },
    "MVBOO_Tags": {
        "title": "MVBOO Tags CSV Builder",
        "headers": [
            "Tag",
            "Name",
            "Unit",
            "Input Tag",
            "Source Tag",
            "Source Enable Value",
            "Interval",
        ],
        "integer_columns": set(),
        "float_columns": {"Source Enable Value"},
        "boolean_columns": set(),
        "interval_columns": {"Interval"},
        "required_text_columns": {"Tag", "Name"},
        "ipv4_columns": set(),
        "default_filename": "MVBOO_Tags.csv",
    },
    "MVJSON_Directory": {
        "title": "MVJSON Directory Config Builder",
        "headers": ["Directory", "Retention"],
        "integer_columns": set(),
        "float_columns": set(),
        "boolean_columns": set(),
        "interval_columns": set(),
        "required_text_columns": {"Directory", "Retention"},
        "ipv4_columns": set(),
        "default_filename": "MVJSON_Directory.csv",
    },
    "MVJSON_Tags": {
        "title": "MVJSON Tags CSV Builder",
        "headers": ["Tag", "Name", "Unit", "Feature Tag", "System ID", "Source IP", "Log"],
        "integer_columns": {"System ID"},
        "float_columns": set(),
        "boolean_columns": {"Log"},
        "interval_columns": set(),
        "required_text_columns": {"Tag", "Name"},
        "ipv4_columns": {"Source IP"},
        "default_filename": "MVJSON_Tags.csv",
    },
    "MVPULSE_Tags": {
        "title": "MVPULSE Tags CSV Builder",
        "headers": ["Tag", "Name", "Unit", "Input Tag", "Multiplier", "Interval"],
        "integer_columns": set(),
        "float_columns": {"Multiplier"},
        "boolean_columns": set(),
        "interval_columns": {"Interval"},
        "required_text_columns": {"Tag", "Name"},
        "ipv4_columns": set(),
        "default_filename": "MVPULSE_Tags.csv",
    },
    "MVSENSOR_Tags": {
        "title": "MVSENSOR Tags CSV Builder",
        "headers": [
            "Tag",
            "Name",
            "Unit",
            "Interval",
            "Delta",
            "Limits",
            "Lower Limit Value",
            "Upper Limit Value",
            "Lower Limit Tag",
            "Upper Limit Tag",
        ]
        + [
            name if i == 0 else f"{name}.{i}"
            for i in range(15)
            for name in [
                "Child Tag",
                "Child Include",
                "Child Multiplier",
                "Child Multiplier Tag",
                "Child Offset",
            ]
        ],
        "integer_columns": {"Tag", "Lower Limit Tag", "Upper Limit Tag"}
        | {"Child Tag" if i == 0 else f"Child Tag.{i}" for i in range(15)}
        | {"Child Multiplier Tag" if i == 0 else f"Child Multiplier Tag.{i}" for i in range(15)},
        "float_columns": {"Lower Limit Value", "Upper Limit Value"}
        | {"Child Multiplier" if i == 0 else f"Child Multiplier.{i}" for i in range(15)}
        | {"Child Offset" if i == 0 else f"Child Offset.{i}" for i in range(15)},
        "boolean_columns": {"Delta", "Limits"}
        | {"Child Include" if i == 0 else f"Child Include.{i}" for i in range(15)},
        "interval_columns": {"Interval"},
        "required_text_columns": {"Name"},
        "ipv4_columns": set(),
        "default_filename": "MVSENSOR_Tags.csv",
    },
    "MVUSER_Tags": {
        "title": "MVUSER Tags CSV Builder",
        "headers": ["Tag", "Name", "Unit", "Interval", "Value"],
        "integer_columns": set(),
        "float_columns": {"Value"},
        "boolean_columns": set(),
        "interval_columns": {"Interval"},
        "required_text_columns": {"Tag", "Name"},
        "ipv4_columns": set(),
        "default_filename": "MVUSER_Tags.csv",
    },
    "MCLIPOP_Tags": {
        "title": "MCLIPOP Tags CSV Builder",
        "headers": [
            "Control Tag",
            "Name",
            "Unit",
            "Input Tag",
            "Control Enable",
            "Repeat Mode",
            "Interval",
            "Multiplier",
            "Offset",
            "Minimum Limit Enable",
            "Minimum Limit",
            "Maximum Limit Enable",
            "Maximum Limit",
        ],
        "integer_columns": {"Repeat Mode"},
        "float_columns": {"Multiplier", "Offset", "Minimum Limit", "Maximum Limit"},
        "boolean_columns": {"Control Enable", "Minimum Limit Enable", "Maximum Limit Enable"},
        "interval_columns": {"Interval"},
        "required_text_columns": {"Control Tag", "Name"},
        "ipv4_columns": set(),
        "default_filename": "MCLIPOP_Tags.csv",
    },
    "MCLLOG_Entries": {
        "title": "MCLLOG Entries CSV Builder",
        "headers": ["Log Option Index", "Log Type", "Tag", "Monitor", "Delta", "Interval"],
        "integer_columns": {"Log Option Index", "Log Type", "Tag"},
        "float_columns": set(),
        "boolean_columns": {"Monitor", "Delta"},
        "interval_columns": {"Interval"},
        "required_text_columns": set(),
        "ipv4_columns": set(),
        "default_filename": "MCLLOG_Entries.csv",
    },
    "MCLLOG_Options": {
        "title": "MCLLOG Options CSV Builder",
        "headers": ["Log Option Index", "Log Type", "Name", "Directory", "Enable"],
        "integer_columns": {"Log Option Index", "Log Type"},
        "float_columns": set(),
        "boolean_columns": {"Enable"},
        "interval_columns": set(),
        "required_text_columns": {"Directory"},
        "ipv4_columns": set(),
        "default_filename": "MCLLOG_Options.csv",
    },
    "MCLLOG_Units": {
        "title": "MCLLOG Units CSV Builder",
        "headers": ["Unit", "Interval", "Interval Index"],
        "integer_columns": {"Unit", "Interval Index"},
        "float_columns": set(),
        "boolean_columns": set(),
        "interval_columns": {"Interval"},
        "required_text_columns": set(),
        "ipv4_columns": set(),
        "default_filename": "MCLLOG_Units.csv",
    },
    "WebClient_Destinations": {
        "title": "WebClient Destinations CSV Builder",
        "headers": [
            "Index",
            "Name",
            "URL",
            "Interval",
            "Enable",
            "Timeout",
            "Username",
            "Password",
        ],
        "integer_columns": {"Index"},
        "float_columns": set(),
        "boolean_columns": {"Enable"},
        "interval_columns": {"Interval", "Timeout"},
        "required_text_columns": set(),
        "ipv4_columns": set(),
        "default_filename": "WebClient_Destinations.csv",
    },
    "WebClient_Entries": {
        "title": "WebClient Entries CSV Builder",
        "headers": ["Destination Index", "Tag", "Monitor", "Delta"],
        "integer_columns": {"Destination Index", "Tag"},
        "float_columns": set(),
        "boolean_columns": {"Monitor", "Delta"},
        "interval_columns": set(),
        "required_text_columns": set(),
        "ipv4_columns": set(),
        "default_filename": "WebClient_Entries.csv",
    },
    "AncillaryServices": {
        "title": "AncillaryServices CSV Builder",
        "headers": ["Service", "Value"],
        "integer_columns": set(),
        "float_columns": set(),
        "boolean_columns": set(),
        "interval_columns": set(),
        "required_text_columns": set(),
        "ipv4_columns": set(),
        "default_filename": "AncillaryServices.csv",
    },
    "Plant_Events": {
        "title": "Plant Events CSV Builder",
        "headers": [
            "Index/Enabled",
            "Name/Value",
            "Entry Count/Tolerance",
            "Contact List/Detail",
        ],
        "integer_columns": set(),
        "float_columns": set(),
        "boolean_columns": set(),
        "interval_columns": set(),
        "required_text_columns": set(),
        "ipv4_columns": set(),
        "default_filename": "Plant_Events.csv",
    },
    "Plant_Events_Tags": {
        "title": "Plant Events Tags CSV Builder",
        "headers": ["Tag", "Event Group"],
        "integer_columns": set(),
        "float_columns": set(),
        "boolean_columns": set(),
        "interval_columns": set(),
        "required_text_columns": set(),
        "ipv4_columns": set(),
        "default_filename": "Plant_Events_Tags.csv",
    },
}

TEMPLATE_KEYS = list(PAGE_CONFIGS.keys())
TEMPLATE_NAME_TO_KEY = {PAGE_CONFIGS[key]["default_filename"]: key for key in TEMPLATE_KEYS}
TEMPLATE_NAMES = list(TEMPLATE_NAME_TO_KEY.keys())
BOOL_VALUES = {"TRUE", "FALSE"}
INTERVAL_PATTERN = re.compile(r"^T#\d+(ms|s|m|h)$", flags=re.IGNORECASE)
PROFILE_DIRECTORY = Path(__file__).resolve().parent / "device_profiles"
DEVICE_PROFILE_TEMPLATES = ("Plant_Tag", "Plant_Node")


class DeviceProfile(TypedDict):
    id: str
    name: str
    templates: Dict[str, List[Dict[str, str]]]


def validate_device_profile(data: object) -> DeviceProfile:
    if not isinstance(data, dict):
        raise ValueError("Profile must be a JSON object.")
    profile_id = data.get("id")
    name = data.get("name")
    templates = data.get("templates")
    if templates is None and "template" in data and "rows" in data:
        template = data["template"]
        if not isinstance(template, str):
            raise ValueError(f"Unknown profile template: {template!r}.")
        templates = {template: data["rows"]}
    if not isinstance(profile_id, str):
        raise ValueError("Profile ID is missing.")
    try:
        if str(uuid.UUID(profile_id)) != profile_id:
            raise ValueError("Profile ID must be a canonical UUID.")
    except ValueError as exc:
        raise ValueError("Profile ID must be a canonical UUID.") from exc
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Profile name is required.")
    if not isinstance(templates, dict) or not templates:
        raise ValueError("A profile must contain template data.")
    if len(templates) > 1 and set(templates) != set(DEVICE_PROFILE_TEMPLATES):
        raise ValueError("A multi-template profile must contain Plant_Tag and Plant_Node.")
    validated_templates: Dict[str, List[Dict[str, str]]] = {}
    for template, rows in templates.items():
        if not isinstance(template, str) or template not in PAGE_CONFIGS:
            raise ValueError(f"Unknown profile template: {template!r}.")
        headers = PAGE_CONFIGS[template]["headers"]
        if not isinstance(rows, list) or (len(templates) == 1 and not rows):
            raise ValueError(f"{template} must contain a valid list of rows.")
        for row in rows:
            if (
                not isinstance(row, dict)
                or set(row) != set(headers)
                or not all(isinstance(value, str) for value in row.values())
            ):
                raise ValueError(f"{template} rows must match its columns and contain text values.")
        validated_templates[template] = rows
    return {"id": profile_id, "name": name.strip(), "templates": validated_templates}


def load_device_profiles() -> Tuple[List[DeviceProfile], List[str]]:
    profiles: List[DeviceProfile] = []
    errors: List[str] = []
    try:
        paths = sorted(path for path in PROFILE_DIRECTORY.iterdir() if path.suffix == ".json")
        for path in paths:
            try:
                profile = validate_device_profile(json.loads(path.read_text(encoding="utf-8")))
                if path.stem != profile["id"]:
                    raise ValueError("Profile filename does not match its ID.")
                profiles.append(profile)
            except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
                errors.append(f"{path.name}: {exc}")
    except FileNotFoundError:
        pass
    except OSError as exc:
        errors.append(f"Cannot read profile directory {PROFILE_DIRECTORY}: {exc}")
    return sorted(profiles, key=lambda profile: (profile["name"].casefold(), profile["id"])), errors


def save_device_profile(profile: DeviceProfile) -> None:
    profile = validate_device_profile(profile)
    PROFILE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    temp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=PROFILE_DIRECTORY, delete=False, suffix=".tmp"
        ) as temp_file:
            temp_path = Path(temp_file.name)
            json.dump(profile, temp_file, ensure_ascii=False, indent=2)
            temp_file.write("\n")
        os.replace(temp_path, PROFILE_DIRECTORY / f"{profile['id']}.json")
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def apply_device_profile(profile: DeviceProfile, replace: bool) -> None:
    profile = validate_device_profile(profile)
    st.session_state["device_profile_undo"] = {
        "name": profile["name"],
        "tables": {
            page_key: st.session_state[get_state_key(page_key)].copy(deep=True)
            for page_key in profile["templates"]
        },
        "ignored_validation_templates": set(st.session_state["ignored_validation_templates"]),
    }
    for page_key, profile_rows in profile["templates"].items():
        state_key = get_state_key(page_key)
        rows = pd.DataFrame(profile_rows, columns=PAGE_CONFIGS[page_key]["headers"])
        current = st.session_state[state_key]
        st.session_state[state_key] = to_text_dataframe(
            rows if replace else pd.concat([current, rows], ignore_index=True)
        )
        st.session_state.pop(f"editor_{page_key}", None)
        st.session_state["ignored_validation_templates"].discard(page_key)
    filenames = ", ".join(PAGE_CONFIGS[key]["default_filename"] for key in profile["templates"])
    add_audit_log(f"Applied device profile '{profile['name']}' to {filenames}")


def undo_device_profile_application() -> None:
    undo_state = st.session_state.pop("device_profile_undo")
    for page_key, dataframe in undo_state["tables"].items():
        st.session_state[get_state_key(page_key)] = dataframe.copy(deep=True)
        st.session_state.pop(f"editor_{page_key}", None)
    st.session_state["ignored_validation_templates"] = set(undo_state["ignored_validation_templates"])
    add_audit_log(f"Undid application of device profile '{undo_state['name']}'")


# ---------------------------------------------------------------------------
# Dataframe Utilities & Validation
# ---------------------------------------------------------------------------


def to_text_dataframe(dataframe: pd.DataFrame) -> pd.DataFrame:
    text_df = dataframe.copy()
    for column in text_df.columns:
        text_df[column] = text_df[column].astype("string").fillna("")
    return text_df


def validate_dataframe(
    dataframe: pd.DataFrame,
    integer_columns: Set[str],
    float_columns: Set[str],
    boolean_columns: Set[str],
    interval_columns: Set[str],
    required_text_columns: Set[str],
    ipv4_columns: Set[str],
) -> Tuple[bool, Dict[int, List[str]]]:
    errors: Dict[int, List[str]] = {}

    for idx, row in dataframe.iterrows():
        row_errors: List[str] = []

        for column in integer_columns:
            value = str(row[column]).strip()
            if not value:
                row_errors.append(f"{column}: required integer is empty")
                continue
            if not re.fullmatch(r"[-+]?\d+", value):
                row_errors.append(f"{column}: '{value}' is not a valid integer")

        for column in float_columns:
            value = str(row[column]).strip()
            if not value:
                row_errors.append(f"{column}: required number is empty")
                continue
            try:
                float(value)
            except ValueError:
                row_errors.append(f"{column}: '{value}' is not a valid number")

        for column in boolean_columns:
            value = str(row[column]).strip().upper()
            if value not in BOOL_VALUES:
                row_errors.append(f"{column}: value must be one of {sorted(BOOL_VALUES)}")

        for column in interval_columns:
            value = str(row[column]).strip()
            if not value:
                row_errors.append(f"{column}: interval is required")
                continue
            if not INTERVAL_PATTERN.fullmatch(value):
                row_errors.append(f"{column}: '{value}' must match pattern T#<number><ms|s|m|h>")

        for column in required_text_columns:
            if not str(row[column]).strip():
                row_errors.append(f"{column}: required text is empty")

        for column in ipv4_columns:
            value = str(row[column]).strip()
            if not value:
                continue
            try:
                parsed_ip = ipaddress.ip_address(value)
                if parsed_ip.version != 4:
                    row_errors.append(f"{column}: '{value}' is not a valid IPv4 address")
            except ValueError:
                row_errors.append(f"{column}: '{value}' is not a valid IPv4 address")

        if row_errors:
            errors[idx] = row_errors

    return len(errors) == 0, errors


def normalize_headers(columns: List[str]) -> List[str]:
    return [str(column).strip() for column in columns]


def ensure_template_columns(dataframe: pd.DataFrame, headers: List[str]) -> pd.DataFrame:
    return dataframe.reindex(columns=headers)


def parse_key_value_csv_text(csv_text: str, headers: List[str]) -> pd.DataFrame:
    raw_df = pd.read_csv(io.StringIO(csv_text), header=None, dtype="string").fillna("")
    values: Dict[str, str] = {}
    for _, row in raw_df.iterrows():
        row_values = [str(item).strip() for item in row.tolist() if str(item).strip()]
        if len(row_values) >= 2:
            values[row_values[0]] = row_values[1]
    data = {header: values.get(header, "") for header in headers}
    return pd.DataFrame([data], columns=headers)


def parse_csv_content(csv_text: str, page_key: str, headers: List[str]) -> pd.DataFrame:
    if page_key in {"JSON_TCP_Servers", "MVJSON_Directory"}:
        return parse_key_value_csv_text(csv_text, headers)

    incoming_df = pd.read_csv(io.StringIO(csv_text), dtype="string").fillna("")
    incoming_headers = normalize_headers(list(incoming_df.columns))
    incoming_df.columns = incoming_headers

    if incoming_headers != headers:
        raise ValueError(
            f"Header mismatch in {PAGE_CONFIGS[page_key]['default_filename']}. "
            f"Expected {len(headers)} columns ({', '.join(headers[:3])}...), "
            f"got {len(incoming_headers)} columns ({', '.join(incoming_headers[:3])}...)"
        )

    return ensure_template_columns(incoming_df, headers)


def parse_uploaded_template(
    uploaded_file: io.BytesIO, page_key: str, headers: List[str]
) -> pd.DataFrame:
    uploaded_file.seek(0)
    csv_text = uploaded_file.read().decode("utf-8", errors="replace")
    return parse_csv_content(csv_text, page_key, headers)


def get_state_key(page_key: str) -> str:
    return f"table_df_{page_key}"


def ensure_state_initialized(page_key: str) -> None:
    state_key = get_state_key(page_key)
    headers = PAGE_CONFIGS[page_key]["headers"]
    if state_key not in st.session_state:
        st.session_state[state_key] = pd.DataFrame(columns=headers)


def validate_all_templates() -> Tuple[bool, Dict[str, Dict[int, List[str]]]]:
    all_errors: Dict[str, Dict[int, List[str]]] = {}

    for page_key, config in PAGE_CONFIGS.items():
        state_key = get_state_key(page_key)
        df = to_text_dataframe(st.session_state[state_key])
        if len(df) == 0:
            continue

        is_ignored = page_key in st.session_state.get("ignored_validation_templates", set())
        if is_ignored:
            continue

        is_valid, validation_errors = validate_dataframe(
            df,
            integer_columns=config["integer_columns"],
            float_columns=config["float_columns"],
            boolean_columns=config["boolean_columns"],
            interval_columns=config["interval_columns"],
            required_text_columns=config["required_text_columns"],
            ipv4_columns=config["ipv4_columns"],
        )
        if not is_valid:
            all_errors[page_key] = validation_errors

    return len(all_errors) == 0, all_errors


def merge_csv_payloads(current_files: Dict[str, str], incoming_files: Dict[str, str]) -> Dict[str, str]:
    """Merges CSV payloads while preserving every loaded file.

    The write workflow should include both the in-memory session tables and any files that
    were loaded from the source directory, even when they are unvalidated, empty, or not
    currently represented as a template in the editor.
    """
    merged = dict(current_files)
    for filename, content in incoming_files.items():
        merged[filename] = content
    return merged


def build_local_directory_summary(
    directory: str,
    connection_time: Optional[str] = None,
) -> Dict[str, str]:
    """Creates a compact summary for the latest local directory operation."""
    stamp = connection_time or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {
        "directory": str(Path(directory).expanduser()),
        "time": stamp,
    }


def build_pulled_config_backup_zip(files_dict: Optional[Dict[str, str]] = None) -> bytes:
    """Builds a ZIP archive of the most recently pulled config directory contents."""
    payload = files_dict if files_dict is not None else st.session_state.get("last_pulled_csv_payload", {})
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for filename, content in sorted(payload.items()):
            zf.writestr(filename, content.encode("utf-8"))
    zip_buffer.seek(0)
    return zip_buffer.getvalue()


def get_all_template_csv_dict() -> Dict[str, str]:
    """Generates a dict of filename -> CSV string for all templates and any pulled extras."""
    csv_dict: Dict[str, str] = {}
    for page_key, config in PAGE_CONFIGS.items():
        state_key = get_state_key(page_key)
        csv_buffer = io.StringIO()
        st.session_state[state_key].to_csv(csv_buffer, index=False, lineterminator="\n")
        csv_dict[config["default_filename"]] = csv_buffer.getvalue()

    loaded_payload = st.session_state.get("last_pulled_csv_payload", {})
    if loaded_payload:
        csv_dict = merge_csv_payloads(loaded_payload, csv_dict)

    return csv_dict


def get_loaded_config_csv_dict() -> Dict[str, str]:
    """Returns updated contents for files loaded from the source directory only."""
    loaded_payload = st.session_state.get("last_pulled_csv_payload", {})
    current_files = get_all_template_csv_dict()
    return {
        filename: current_files.get(filename, content)
        for filename, content in loaded_payload.items()
    }


def load_all_template_csv_dict(files_dict: Dict[str, str]) -> Tuple[int, List[str], List[str]]:
    """Loads a dictionary of filename -> CSV content into session_state tables."""
    loaded_count = 0
    loaded_files: List[str] = []
    skipped_files: List[str] = []

    for filename, content in files_dict.items():
        clean_name = posixpath.basename(filename.strip())
        if clean_name in TEMPLATE_NAME_TO_KEY:
            page_key = TEMPLATE_NAME_TO_KEY[clean_name]
            config = PAGE_CONFIGS[page_key]
            try:
                parsed_df = parse_csv_content(content, page_key, config["headers"])
                st.session_state[get_state_key(page_key)] = to_text_dataframe(parsed_df)
                loaded_count += 1
                loaded_files.append(f"{clean_name} ({len(parsed_df)} rows)")
            except Exception as e:
                skipped_files.append(f"{clean_name}: {e}")
        else:
            skipped_files.append(f"{clean_name} (unknown template)")

    return loaded_count, loaded_files, skipped_files


def build_config_zip_bytes() -> bytes:
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        csv_dict = get_all_template_csv_dict()
        for filename, content in csv_dict.items():
            zf.writestr(filename, content.encode("utf-8"))
    zip_buffer.seek(0)
    return zip_buffer.getvalue()


def inspect_local_config_folder(directory: str) -> Tuple[bool, str, List[str], List[str]]:
    """Lists CSV and other entries in a directory on the app's local machine."""
    if not directory.strip():
        return False, "Enter a source directory path.", [], []
    path = Path(directory).expanduser()
    try:
        if not path.exists():
            return False, f"Directory does not exist: {path}", [], []
        if not path.is_dir():
            return False, f"Path is not a directory: {path}", [], []
        entries = sorted(item.name for item in path.iterdir())
        csv_files = [name for name in entries if name.lower().endswith(".csv")]
        return True, f"Directory is accessible: {path}", csv_files, entries
    except OSError as exc:
        return False, f"Could not inspect directory '{path}': {exc}", [], []


def pull_local_config_folder(directory: str) -> Tuple[bool, str, Dict[str, str]]:
    """Loads all CSV files from a local directory into memory."""
    if not directory.strip():
        return False, "Enter a source directory path.", {}
    success, message, csv_files, _ = inspect_local_config_folder(directory)
    if not success:
        return False, message, {}
    if not csv_files:
        return False, f"No .csv files were found in local directory '{Path(directory).expanduser()}'.", {}

    path = Path(directory).expanduser()
    try:
        files_dict = {
            filename: (path / filename).read_text(encoding="utf-8", errors="replace")
            for filename in csv_files
        }
        return True, f"Successfully loaded {len(files_dict)} CSV config files from '{path}'.", files_dict
    except OSError as exc:
        return False, f"Failed to read config files from '{path}': {exc}", {}


def push_local_config_folder(
    directory: str,
    files_dict: Dict[str, str],
    create_dir: bool = True,
    backup_first: bool = True,
) -> Tuple[bool, str, List[str]]:
    """Writes config CSVs locally, optionally archiving the directory first."""
    if not directory.strip():
        return False, "Enter a destination directory path.", []
    path = Path(directory).expanduser()
    transfer_logs: List[str] = []
    try:
        if path.exists() and not path.is_dir():
            raise NotADirectoryError(f"Destination is not a directory: {path}")
        if create_dir:
            path.mkdir(parents=True, exist_ok=True)
            transfer_logs.append(f"✓ Ensured local directory '{path}' exists.")

        if backup_first and path.exists():
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = path.parent / f"{path.name}_backup_{ts}.tar.gz"
            with tarfile.open(backup_path, "w:gz") as backup:
                backup.add(path, arcname=".")
            transfer_logs.append(f"✓ Backup created: {backup_path}")

        for filename, content in files_dict.items():
            if Path(filename).name != filename or "/" in filename or "\\" in filename:
                raise ValueError(f"Invalid config filename: {filename}")
            (path / filename).write_text(content, encoding="utf-8")
            transfer_logs.append(f"✓ Transferred {filename} ({len(content.splitlines())} lines)")

        return True, f"Successfully wrote {len(files_dict)} config files to '{path}'.", transfer_logs
    except (OSError, ValueError, tarfile.TarError) as exc:
        transfer_logs.append(f"❌ Error during local folder write: {exc}")
        return False, f"Failed to write config folder to '{path}': {exc}", transfer_logs


# ---------------------------------------------------------------------------
# Streamlit Session State Initialization
# ---------------------------------------------------------------------------

for key in TEMPLATE_KEYS:
    ensure_state_initialized(key)

if "audit_logs" not in st.session_state:
    st.session_state["audit_logs"] = []

if "source_config_summary" not in st.session_state:
    st.session_state["source_config_summary"] = None

if "loaded_source_directory" not in st.session_state:
    st.session_state["loaded_source_directory"] = None

if "last_source_connection" not in st.session_state:
    st.session_state["last_source_connection"] = None

if "last_target_connection" not in st.session_state:
    st.session_state["last_target_connection"] = None

if "last_pulled_csv_payload" not in st.session_state:
    st.session_state["last_pulled_csv_payload"] = {}

if "target_config_summary" not in st.session_state:
    st.session_state["target_config_summary"] = None

if "ignored_validation_templates" not in st.session_state:
    st.session_state["ignored_validation_templates"] = set()


def add_audit_log(entry: str) -> None:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state["audit_logs"].insert(0, f"[{now_str}] {entry}")


def get_template_validation_state(page_key: str) -> Tuple[bool, Dict[int, List[str]]]:
    config = PAGE_CONFIGS[page_key]
    state_key = get_state_key(page_key)
    df = to_text_dataframe(st.session_state[state_key])
    return validate_dataframe(
        df,
        integer_columns=config["integer_columns"],
        float_columns=config["float_columns"],
        boolean_columns=config["boolean_columns"],
        interval_columns=config["interval_columns"],
        required_text_columns=config["required_text_columns"],
        ipv4_columns=config["ipv4_columns"],
    )


def is_template_effectively_valid(page_key: str) -> bool:
    state_key = get_state_key(page_key)
    row_count = len(st.session_state.get(state_key, pd.DataFrame(columns=PAGE_CONFIGS[page_key]["headers"])))

    if row_count == 0:
        return True

    is_valid, _ = get_template_validation_state(page_key)
    is_ignored = page_key in st.session_state.get("ignored_validation_templates", set())
    return is_valid or is_ignored


def build_template_status_dropdown_options() -> Tuple[List[str], Dict[str, str]]:
    options: List[str] = []
    value_map: Dict[str, str] = {}

    for page_key in TEMPLATE_KEYS:
        filename = PAGE_CONFIGS[page_key]["default_filename"]
        state_key = get_state_key(page_key)
        row_count = len(st.session_state.get(state_key, pd.DataFrame(columns=PAGE_CONFIGS[page_key]["headers"])))

        if row_count == 0:
            label = f"{filename} - ❌ Not uploaded"
        else:
            effective_valid = is_template_effectively_valid(page_key)
            label = f"{filename} - {'✅ Validated' if effective_valid else '❌ Needs validation'}"

        options.append(label)
        value_map[label] = filename

    return options, value_map


# ---------------------------------------------------------------------------
# UI View 1: Template CSV Editor (V3 Core Feature)
# ---------------------------------------------------------------------------


def render_page_editor(page_key: str) -> None:
    config = PAGE_CONFIGS[page_key]
    headers: List[str] = config["headers"]
    default_filename: str = config["default_filename"]
    state_key = get_state_key(page_key)

    st.subheader(f"📝 {config['title']}")
    st.caption(
        f"File: `{default_filename}` • Total columns: {len(headers)} • Current rows: {len(st.session_state[state_key])}"
    )

    if page_key == "Plant_Node":
        st.info("💡 IP Address examples: `192.168.1.11`, `10.0.0.5`")
    elif page_key == "MVJSON_Tags":
        st.info("💡 Source IP is validated as strict IPv4 (for example `192.168.1.10`).")

    ucol1, ucol2 = st.columns([2, 1])
    with ucol1:
        uploaded_file = st.file_uploader(
            f"Upload replacement CSV for `{default_filename}`",
            type=["csv"],
            key=f"uploader_{page_key}",
        )
        upload_state_key = f"processed_upload_{page_key}"
        if uploaded_file is None:
            st.session_state.pop(upload_state_key, None)
        elif st.session_state.get(upload_state_key) != uploaded_file.file_id:
            try:
                incoming_df = parse_uploaded_template(uploaded_file, page_key, headers)
                st.session_state[state_key] = to_text_dataframe(incoming_df)
                st.session_state.pop(f"editor_{page_key}", None)
                st.session_state[upload_state_key] = uploaded_file.file_id
                st.success(f"Loaded {len(incoming_df)} rows from {uploaded_file.name}")
                add_audit_log(f"Uploaded {uploaded_file.name} ({len(incoming_df)} rows)")
            except Exception as exc:
                st.error(f"Unable to load CSV: {exc}")

    with ucol2:
        st.write(" ")
        st.write(" ")
        if st.button("🗑️ Reset to Empty Table", key=f"empty_btn_{page_key}"):
            st.session_state[state_key] = pd.DataFrame(columns=headers)
            st.rerun()

    if "Index" in headers:
        if st.button(
            "🔢 Auto-number Index (1..N)",
            key=f"autonum_btn_{page_key}",
            help="Sequentially fills the Index column starting from 1 to N",
        ):
            numbered_df = st.session_state[state_key].copy()
            numbered_df["Index"] = [str(i) for i in range(1, len(numbered_df) + 1)]
            st.session_state[state_key] = to_text_dataframe(numbered_df)
            st.rerun()

    edited_df = st.data_editor(
        st.session_state[state_key],
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
        key=f"editor_{page_key}",
    )
    st.session_state[state_key] = to_text_dataframe(edited_df)

    is_valid, validation_errors = get_template_validation_state(page_key)
    is_ignored = page_key in st.session_state.get("ignored_validation_templates", set())

    st.markdown("#### Validation Status")
    if is_valid or is_ignored:
        st.success("✅ All rows passed strict validation.")
    else:
        st.warning("⚠️ Validation issues found. Please fix them before downloading or deploying.")

        ignore_key = f"ignore_validation_{page_key}"
        if st.button(
            "Ignore validation requirement for this file",
            key=ignore_key,
            help="This keeps the validation check active while suppressing the blocking requirement for this session.",
        ):
            ignored_set = st.session_state.setdefault("ignored_validation_templates", set())
            if page_key in ignored_set:
                ignored_set.remove(page_key)
            else:
                ignored_set.add(page_key)
            st.rerun()

        if is_ignored:
            st.info("ℹ️ Ignored status is active for this file; validation remains active and the file is still checked.")

        with st.expander(f"View {len(validation_errors)} row error(s)", expanded=True):
            for row_index, row_errors in validation_errors.items():
                st.markdown(f"**Row {row_index + 1}:**")
                for issue in row_errors:
                    st.write(f"- {issue}")

    output_buffer = io.StringIO()
    st.session_state[state_key].to_csv(output_buffer, index=False, lineterminator="\n")
    output_csv = output_buffer.getvalue().encode("utf-8")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_stem = default_filename.rsplit(".", 1)[0]

    allow_download = is_valid or is_ignored

    dcol1, dcol2 = st.columns(2)
    with dcol1:
        st.download_button(
            label=f"💾 Download {default_filename}",
            data=output_csv,
            file_name=default_filename,
            mime="text/csv",
            disabled=not allow_download,
            key=f"download_default_{page_key}",
        )

    with dcol2:
        st.download_button(
            label=f"🕒 Download Timestamped ({file_stem}_{ts}.csv)",
            data=output_csv,
            file_name=f"{file_stem}_{ts}.csv",
            mime="text/csv",
            disabled=not allow_download,
            key=f"download_time_{page_key}",
        )


# ---------------------------------------------------------------------------
# UI View 2: Local Folder Sync
# ---------------------------------------------------------------------------


def render_local_folder_sync_view() -> None:
    st.title("📁 Local Configuration Folder Sync")
    st.markdown(
        f"""
        Load CSV configuration files from a local folder,
        review & edit all {len(TEMPLATE_KEYS)} template tables directly in this web app,
        and write the updated configuration to a local destination folder.
        """
    )
    st.info(
        "Directories are read and written on the machine running Streamlit. "
        "The app can access only paths allowed by that process's operating-system permissions."
    )

    # Overview Pipeline Card
    all_valid, all_errors = validate_all_templates()
    total_rows = sum(len(st.session_state[get_state_key(k)]) for k in TEMPLATE_KEYS)
    non_empty_templates = sum(
        1 for k in TEMPLATE_KEYS if len(st.session_state[get_state_key(k)]) > 0
    )

    pcol1, pcol2, pcol3 = st.columns(3)
    with pcol1:
        st.metric(label="📦 Active Config Tables", value=f"{non_empty_templates} / {len(TEMPLATE_KEYS)} loaded")
    with pcol2:
        st.metric(label="📊 Total Tag/Server Rows", value=f"{total_rows} rows")
    with pcol3:
        if all_valid:
            st.metric(label="🛡️ Global Validation", value="PASSED", delta="Ready to Deploy")
        else:
            st.metric(
                label="🛡️ Global Validation",
                value=f"{len(all_errors)} Errors",
                delta="Fix before Deploy",
                delta_color="inverse",
            )

    st.divider()

    # Two Main Folder Columns: Source (Load) & Target (Write)
    col_source, col_target = st.columns(2)

    # ------------------ SOURCE DIRECTORY (LOAD) ------------------
    with col_source:
        st.markdown("### 📥 1. Source Folder (Load Config)")
        st.caption("Read CSV files from a directory on this machine.")

        src_dir = st.text_input(
            "Local Source Directory",
            value="/opt/config",
            key="src_dir",
            help="Path containing CSV config files, for example /opt/config or /home/user/config",
        )

        bcol1, bcol2 = st.columns(2)
        with bcol1:
            if st.button(
                "🔍 Inspect Source Folder", key="btn_test_src", use_container_width=True
            ):
                success, msg, csv_list, _ = inspect_local_config_folder(src_dir)
                if success:
                    st.success(f"✅ {msg}")
                    if csv_list:
                        st.info(f"Found {len(csv_list)} CSV files: {', '.join(csv_list)}")
                    else:
                        st.warning(f"No .csv files found in `{Path(src_dir).expanduser()}`.")
                else:
                    st.error(f"❌ {msg}")

        with bcol2:
            if st.button(
                "📥 Load Config from Folder",
                key="btn_pull_src",
                type="primary",
                use_container_width=True,
            ):
                with st.spinner(f"Loading config files from {src_dir}..."):
                    success, msg, pulled_files = pull_local_config_folder(src_dir)
                    if success and pulled_files:
                        loaded_count, loaded_names, skipped = load_all_template_csv_dict(
                            pulled_files
                        )
                        st.success(
                            f"✅ Successfully loaded {loaded_count} matching templates into the web app!"
                        )
                        add_audit_log(
                            f"Loaded {loaded_count} config CSVs from local folder ({src_dir})"
                        )
                        st.session_state["last_pulled_csv_payload"] = pulled_files
                        st.session_state["loaded_source_directory"] = str(
                            Path(src_dir).expanduser()
                        )
                        st.session_state["source_config_summary"] = {
                            "directory": str(Path(src_dir).expanduser()),
                            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "loaded": loaded_names,
                            "skipped": skipped,
                            "pulled_files": list(pulled_files.keys()),
                        }
                        st.session_state["last_source_connection"] = build_local_directory_summary(
                            directory=src_dir,
                            connection_time=st.session_state["source_config_summary"]["time"],
                        )
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

        if st.session_state.get("source_config_summary"):
            summary = st.session_state["source_config_summary"]
            with st.expander(
                f"ℹ️ Last Loaded from {summary['directory']} at {summary['time']}", expanded=False
            ):
                st.write("**Loaded Templates:**")
                for item in summary["loaded"]:
                    st.write(f"- {item}")
                if summary["skipped"]:
                    st.write("**Unmapped/Skipped Files:**")
                    for item in summary["skipped"]:
                        st.write(f"- {item}")

            if st.session_state.get("last_source_connection"):
                source_summary = st.session_state["last_source_connection"]
                st.caption("**Last source folder summary**")
                st.write(
                    f"Directory: {source_summary['directory']} | Loaded: {source_summary['time']}"
                )
                if st.session_state.get("last_pulled_csv_payload"):
                    backup_label = (
                        f"💾 Download Loaded Config Backup ({len(st.session_state['last_pulled_csv_payload'])} files)"
                    )
                    if hasattr(st, "popover"):
                        with st.popover("💾 Immediate backup option"):
                            st.write("Download a ZIP backup of the last loaded configuration folder.")
                            st.download_button(
                                label=backup_label,
                                data=build_pulled_config_backup_zip(
                                    st.session_state.get("last_pulled_csv_payload", {})
                                ),
                                file_name=f"source_config_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                                mime="application/zip",
                                use_container_width=True,
                            )
                    else:
                        with st.expander("💾 Immediate backup option", expanded=False):
                            st.write("Download a ZIP backup of the last loaded configuration folder.")
                            st.download_button(
                                label=backup_label,
                                data=build_pulled_config_backup_zip(
                                    st.session_state.get("last_pulled_csv_payload", {})
                                ),
                                file_name=f"source_config_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                                mime="application/zip",
                                use_container_width=True,
                            )

        loaded_source_directory = st.session_state.get("loaded_source_directory")
        if loaded_source_directory and st.session_state.get("last_pulled_csv_payload"):
            st.info(
                f"Loaded files can be saved back to: `{loaded_source_directory}`"
            )
            save_source_valid = st.checkbox(
                "Enforce strict validation before updating loaded files",
                value=True,
                key="save_source_valid",
            )
            if st.button(
                "💾 Save Edited Templates Back to Loaded Folder",
                key="btn_save_source",
                use_container_width=True,
            ):
                if save_source_valid and not all_valid:
                    st.error(
                        "Save blocked: some templates have validation errors. Fix them or disable strict validation."
                    )
                else:
                    edited_files = get_loaded_config_csv_dict()
                    success, msg, logs = push_local_config_folder(
                        directory=loaded_source_directory,
                        files_dict=edited_files,
                        create_dir=False,
                        backup_first=True,
                    )
                    if success:
                        st.success(msg)
                        add_audit_log(
                            f"Saved {len(edited_files)} edited CSVs back to loaded folder ({loaded_source_directory})"
                        )
                    else:
                        st.error(msg)
                    for log in logs:
                        st.write(log)

    # ------------------ TARGET DIRECTORY (WRITE) ------------------
    with col_target:
        st.markdown("### 🚀 2. Destination Folder (Write Config)")
        st.caption("Write the active configuration to a directory on this machine.")

        tgt_dir = st.text_input(
            "Local Destination Directory",
            value="/opt/config",
            key="tgt_dir",
            help="Destination folder on this machine; it will be created if needed",
        )

        with st.expander("⚙️ Deployment Safety", expanded=False):
            backup_target = st.checkbox(
                "Backup local directory before overwriting",
                value=True,
                help="Creates a timestamped .tar.gz archive next to the destination directory before writing CSV files",
            )
            require_valid = st.checkbox(
                "Enforce strict validation check before writing",
                value=True,
                help="Blocks transfer if any table has validation errors",
            )

        tbcol1, tbcol2 = st.columns(2)
        with tbcol1:
            if st.button(
                "🔍 Inspect Destination", key="btn_test_tgt", use_container_width=True
            ):
                if not tgt_dir.strip():
                    st.error("Enter a destination directory path.")
                else:
                    dest_path = Path(tgt_dir).expanduser()
                    try:
                        if dest_path.exists() and not dest_path.is_dir():
                            st.error(f"Path is not a directory: {dest_path}")
                        elif dest_path.exists():
                            st.success(f"✅ Destination directory is accessible: {dest_path}")
                            st.info(f"Destination currently has {len(list(dest_path.iterdir()))} items.")
                        else:
                            st.info(f"Destination will be created when config files are written: {dest_path}")
                    except OSError as exc:
                        st.error(f"Could not inspect destination directory '{dest_path}': {exc}")

        with tbcol2:
            if st.button(
                "🚀 Write Config to Folder",
                key="btn_push_tgt",
                type="primary",
                use_container_width=True,
            ):
                if require_valid and not all_valid:
                    st.error(
                        "❌ Write blocked: Some templates contain validation errors! Fix them or disable strict validation."
                    )
                else:
                    with st.spinner(f"Writing config files to {tgt_dir}..."):
                        csv_dict = get_all_template_csv_dict()
                        success, msg, logs = push_local_config_folder(
                            directory=tgt_dir,
                            files_dict=csv_dict,
                            create_dir=True,
                            backup_first=backup_target,
                        )
                        if success:
                            st.success(f"✅ {msg}")
                            add_audit_log(
                                f"Wrote {len(csv_dict)} CSVs to local folder ({tgt_dir})"
                            )
                            st.session_state["target_config_summary"] = {
                                "directory": str(Path(tgt_dir).expanduser()),
                                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "logs": logs,
                            }
                            st.session_state["last_target_connection"] = build_local_directory_summary(
                                directory=tgt_dir,
                                connection_time=st.session_state["target_config_summary"]["time"],
                            )
                        else:
                            st.error(f"❌ {msg}")

                        with st.expander("Transfer Log Details", expanded=True):
                            for log in logs:
                                st.write(log)

    st.divider()

    # Activity / Audit Log
    st.subheader("📜 Activity & Folder History")

    if st.session_state.get("last_source_connection") or st.session_state.get("last_target_connection"):
        st.markdown("#### 📁 Last local folder activity")
        cols = st.columns(2)
        if st.session_state.get("last_source_connection"):
            source_summary = st.session_state["last_source_connection"]
            with cols[0]:
                st.info(
                    f"Source directory\nPath: {source_summary['directory']}\nLoaded: {source_summary['time']}"
                )
        if st.session_state.get("last_target_connection"):
            target_summary = st.session_state["last_target_connection"]
            with cols[1]:
                st.info(
                    f"Destination directory\nPath: {target_summary['directory']}\nWritten: {target_summary['time']}"
                )

    if st.session_state["audit_logs"]:
        for log in st.session_state["audit_logs"][:15]:
            st.text(log)
    else:
        st.caption("No folder operations recorded in this session yet.")


# ---------------------------------------------------------------------------
# UI View 3: Batch Config & ZIP Hub
# ---------------------------------------------------------------------------


def render_batch_overview_view() -> None:
    st.title("📦 All Configs Overview & Batch Manager")
    st.caption(
        f"Inspect all {len(TEMPLATE_KEYS)} CSV templates simultaneously, import/export full config bundles, or check global validation."
    )

    all_valid, all_errors = validate_all_templates()

    # Summary table of all templates
    summary_data = []
    for key in TEMPLATE_KEYS:
        cfg = PAGE_CONFIGS[key]
        state_key = get_state_key(key)
        df = st.session_state[state_key]
        is_val, errs = validate_dataframe(
            to_text_dataframe(df),
            integer_columns=cfg["integer_columns"],
            float_columns=cfg["float_columns"],
            boolean_columns=cfg["boolean_columns"],
            interval_columns=cfg["interval_columns"],
            required_text_columns=cfg["required_text_columns"],
            ipv4_columns=cfg["ipv4_columns"],
        )
        summary_data.append(
            {
                "CSV Filename": cfg["default_filename"],
                "Template Key": key,
                "Rows": len(df),
                "Columns": len(cfg["headers"]),
                "Status": "✅ VALID" if is_val else f"⚠️ {len(errs)} invalid row(s)",
            }
        )

    summary_df = pd.DataFrame(summary_data)
    st.dataframe(summary_df, width="stretch", hide_index=True)

    if not all_valid:
        with st.expander("🔍 Detailed Validation Errors across all templates", expanded=True):
            for pkey, perrs in all_errors.items():
                st.markdown(f"**{PAGE_CONFIGS[pkey]['default_filename']} ({pkey}):**")
                for row_idx, r_errors in perrs.items():
                    st.write(f"- Row {row_idx + 1}: {', '.join(r_errors)}")

    st.divider()

    # Bulk Zip Import & Export
    st.subheader("Combined Config Zip Bundle")
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 📤 Export Config.zip")
        st.write(f"Generates a single ZIP archive containing all {len(TEMPLATE_KEYS)} template CSV files.")
        zip_bytes = build_config_zip_bytes()
        st.download_button(
            label="💾 Download Config.zip",
            data=zip_bytes,
            file_name="Config.zip",
            mime="application/zip",
            disabled=not all_valid,
            key="btn_download_zip_batch",
            use_container_width=True,
        )
        if not all_valid:
            st.warning("Fix validation errors above to enable Config.zip download.")

    with col2:
        st.markdown("#### 📥 Import Config.zip")
        st.write(f"Upload a `Config.zip` bundle to populate all {len(TEMPLATE_KEYS)} template tables at once.")
        zip_upload = st.file_uploader("Upload Config.zip", type=["zip"], key="zip_batch_uploader")
        if zip_upload is not None:
            if st.button("Apply ZIP to Session Tables", key="btn_apply_zip"):
                try:
                    with zipfile.ZipFile(zip_upload, "r") as zf:
                        zip_files_dict = {}
                        for zinfo in zf.infolist():
                            if not zinfo.is_dir() and zinfo.filename.lower().endswith(".csv"):
                                with zf.open(zinfo.filename) as zf_file:
                                    zip_files_dict[zinfo.filename] = zf_file.read().decode(
                                        "utf-8", errors="replace"
                                    )

                        loaded_cnt, loaded_names, skipped = load_all_template_csv_dict(
                            zip_files_dict
                        )
                        st.success(f"Loaded {loaded_cnt} template files from ZIP!")
                        add_audit_log(f"Imported {loaded_cnt} files from uploaded ZIP")
                        st.rerun()
                except Exception as exc:
                    st.error(f"Failed to extract and parse ZIP: {exc}")


def profile_template_label(profile: DeviceProfile) -> str:
    return " + ".join(PAGE_CONFIGS[key]["default_filename"] for key in profile["templates"])


def check_profile_name(name: str, profiles: List[DeviceProfile], current_id: Optional[str] = None) -> None:
    if not name.strip():
        raise ValueError("Profile name is required.")
    if any(
        item["name"].casefold() == name.strip().casefold() and item["id"] != current_id
        for item in profiles
    ):
        raise ValueError("A profile with this name already exists.")


def render_uploaded_profile_creator(profiles: List[DeviceProfile]) -> None:
    st.write("Upload both template CSV files to create a device profile.")
    name = st.text_input("Profile name", key="profile_upload_name")
    uploads = {
        key: st.file_uploader(
            f"Upload {PAGE_CONFIGS[key]['default_filename']}",
            type=["csv"],
            key=f"profile_upload_{key}",
        )
        for key in DEVICE_PROFILE_TEMPLATES
    }
    if st.button("Create Profile", type="primary", use_container_width=True):
        try:
            check_profile_name(name, profiles)
            if any(upload is None for upload in uploads.values()):
                raise ValueError("Upload both Plant_Tag.csv and Plant_Node.csv.")
            templates: Dict[str, List[Dict[str, str]]] = {}
            for key, upload in uploads.items():
                if upload is None:
                    raise ValueError(f"Upload {PAGE_CONFIGS[key]['default_filename']}.")
                try:
                    rows = parse_uploaded_template(upload, key, PAGE_CONFIGS[key]["headers"])
                except (ValueError, UnicodeError, pd.errors.ParserError) as exc:
                    raise ValueError(f"{PAGE_CONFIGS[key]['default_filename']}: {exc}") from exc
                templates[key] = to_text_dataframe(rows).to_dict(orient="records")
            profile: DeviceProfile = {
                "id": str(uuid.uuid4()),
                "name": name,
                "templates": templates,
            }
            save_device_profile(profile)
        except (OSError, ValueError) as exc:
            st.error(f"Could not create profile: {exc}")
        else:
            st.session_state["profile_notice"] = f"Created profile '{name.strip()}'."
            st.session_state["pending_profile_choice"] = profile["id"]
            st.session_state["pending_apply_profile"] = profile["id"]
            st.rerun()


def render_device_profiles_view(profiles: List[DeviceProfile]) -> None:
    st.title("Device Profiles")
    if notice := st.session_state.pop("profile_notice", None):
        st.success(notice)

    profiles_by_id = {profile["id"]: profile for profile in profiles}
    new_upload, new_single = "new_upload", "new"
    options = [new_upload, new_single] + list(profiles_by_id)
    pending_choice = st.session_state.pop("pending_profile_choice", None)
    if pending_choice in options:
        st.session_state["profile_choice"] = pending_choice
    if st.session_state.get("profile_choice") not in options:
        st.session_state["profile_choice"] = new_upload
    labels = {
        new_upload: "Create a profile from Plant CSV uploads",
        new_single: "Create a single-template profile",
        **{
            profile["id"]: f"{profile['name']} ({profile_template_label(profile)})"
            for profile in profiles
        },
    }
    choice = st.selectbox("Profile to edit", options, format_func=lambda value: labels[value], key="profile_choice")
    if choice == new_upload:
        st.session_state.pop("profile_draft_choice", None)
        render_uploaded_profile_creator(profiles)
        return

    existing = profiles_by_id.get(choice)
    if st.session_state.get("profile_draft_choice") != choice:
        st.session_state["profile_draft_choice"] = choice
        st.session_state["profile_name_input"] = existing["name"] if existing else ""
        st.session_state["profile_target_input"] = (
            next(iter(existing["templates"])) if existing else TEMPLATE_KEYS[0]
        )
        st.session_state.pop("profile_draft_templates", None)

    name = st.text_input("Profile name", key="profile_name_input")
    if existing and len(existing["templates"]) > 1:
        page_keys = list(existing["templates"])
    else:
        page_keys = [st.selectbox(
            "Target template",
            TEMPLATE_KEYS,
            format_func=lambda key: PAGE_CONFIGS[key]["default_filename"],
            disabled=existing is not None,
            key="profile_target_input",
            help="A saved profile always targets the template it was created for.",
        )]
    if st.session_state.get("profile_draft_templates") != page_keys:
        st.session_state["profile_draft_templates"] = page_keys
        st.session_state["profile_draft_rows"] = {
            key: pd.DataFrame(
                existing["templates"][key] if existing else [],
                columns=PAGE_CONFIGS[key]["headers"],
            )
            for key in page_keys
        }
        for key in page_keys:
            editor_key = f"profile_rows_editor_{key}" if len(page_keys) > 1 else "profile_rows_editor"
            st.session_state.pop(editor_key, None)

    edited_templates: Dict[str, List[Dict[str, str]]] = {}
    for page_key in page_keys:
        filename = PAGE_CONFIGS[page_key]["default_filename"]
        editor_key = f"profile_rows_editor_{page_key}" if len(page_keys) > 1 else "profile_rows_editor"
        if len(page_keys) > 1:
            st.subheader(filename)
        capture_label = (
            f"Capture current {filename} rows" if len(page_keys) > 1 else "Capture current template rows"
        )
        if st.button(capture_label, key=f"capture_profile_{page_key}", use_container_width=True):
            current = st.session_state[get_state_key(page_key)]
            if current.empty:
                st.warning(f"{filename} has no rows to capture.")
            else:
                st.session_state["profile_draft_rows"][page_key] = current.copy()
                st.session_state.pop(editor_key, None)
                st.success(f"Captured {len(current)} rows. Save the profile to keep them.")

        edited_rows = st.data_editor(
            to_text_dataframe(st.session_state["profile_draft_rows"][page_key]),
            num_rows="dynamic",
            width="stretch",
            hide_index=True,
            key=editor_key,
        )
        edited_templates[page_key] = to_text_dataframe(edited_rows).to_dict(orient="records")

    if st.button("Save Profile", type="primary", use_container_width=True):
        try:
            check_profile_name(name, profiles, existing["id"] if existing else None)
            profile: DeviceProfile = {
                "id": existing["id"] if existing else str(uuid.uuid4()),
                "name": name,
                "templates": edited_templates,
            }
            save_device_profile(profile)
        except (OSError, ValueError) as exc:
            st.error(f"Could not save profile: {exc}")
        else:
            st.session_state["profile_notice"] = f"Saved profile '{name.strip()}'."
            st.session_state["pending_profile_choice"] = profile["id"]
            st.session_state["pending_apply_profile"] = profile["id"]
            st.rerun()

    if existing:
        confirm_delete = st.checkbox("Confirm deletion of this profile")
        if st.button("Delete Profile", disabled=not confirm_delete, use_container_width=True):
            try:
                (PROFILE_DIRECTORY / f"{existing['id']}.json").unlink()
            except OSError as exc:
                st.error(f"Could not delete profile: {exc}")
            else:
                st.session_state["profile_notice"] = f"Deleted profile '{existing['name']}'."
                st.session_state["pending_profile_choice"] = new_upload
                st.rerun()


# ---------------------------------------------------------------------------
# Sidebar Navigation & Main App Router
# ---------------------------------------------------------------------------

profiles, profile_errors = load_device_profiles()
pending_navigation = st.session_state.pop("pending_navigation", None)
if pending_navigation:
    st.session_state["navigation_mode"] = pending_navigation
pending_editor = st.session_state.pop("pending_editor", None)

with st.sidebar:
    st.caption("Version 6 • Local Folder Sync & Template Editor")

    app_mode = st.radio(
        "Navigation Mode",
        options=[
            "📁 Local Folder Sync",
            "📝 Single Template Editor",
            "📦 All Configs & ZIP Hub",
            "🔧 Device Profiles",
        ],
        index=0,
        key="navigation_mode",
    )

    st.divider()

    if app_mode == "📝 Single Template Editor":
        st.subheader("Select Template")
        _, template_status_map = build_template_status_dropdown_options()
        template_labels = {filename: label for label, filename in template_status_map.items()}
        if pending_editor:
            st.session_state["sb_template_select"] = pending_editor
        selected_template_name = st.selectbox(
            "CSV Template File",
            options=list(template_labels),
            format_func=lambda filename: template_labels[filename],
            index=0,
            key="sb_template_select",
        )
        selected_page = TEMPLATE_NAME_TO_KEY[selected_template_name]
    else:
        st.subheader("Quick Switch to Editor")
        _, template_status_map = build_template_status_dropdown_options()
        template_labels = {filename: label for label, filename in template_status_map.items()}
        quick_template_name = st.selectbox(
            "Jump to Template CSV",
            options=list(template_labels),
            format_func=lambda filename: template_labels[filename],
            index=0,
            key="sb_quick_template_select",
        )
        if st.button("Open in Editor", use_container_width=True):
            st.session_state["pending_editor"] = quick_template_name
            st.session_state["pending_navigation"] = "📝 Single Template Editor"
            st.rerun()

    st.divider()
    st.subheader("Device Profiles")
    for error in profile_errors:
        st.error(f"Could not load profile: {error}")
    if profiles:
        profile_ids = [profile["id"] for profile in profiles]
        profiles_by_id = {profile["id"]: profile for profile in profiles}
        for profile in profiles:
            if st.button(profile["name"], key=f"open_profile_{profile['id']}", use_container_width=True):
                st.session_state["pending_profile_choice"] = profile["id"]
                st.session_state["pending_apply_profile"] = profile["id"]
                st.session_state["pending_navigation"] = "🔧 Device Profiles"
                st.rerun()
        pending_apply_profile = st.session_state.pop("pending_apply_profile", None)
        if pending_apply_profile in profiles_by_id:
            st.session_state["selected_device_profile"] = pending_apply_profile
        selected_profile_id = st.selectbox(
            "Select profile",
            profile_ids,
            format_func=lambda value: (
                f"{profiles_by_id[value]['name']} ({profile_template_label(profiles_by_id[value])})"
            ),
            key="selected_device_profile",
        )
        apply_mode = st.radio("Apply mode", ["Append rows", "Replace rows"], horizontal=True)
        if st.button("Apply Profile", use_container_width=True):
            profile = profiles_by_id[selected_profile_id]
            apply_device_profile(profile, replace=apply_mode == "Replace rows")
            first_template = next(iter(profile["templates"]))
            st.session_state["pending_editor"] = PAGE_CONFIGS[first_template]["default_filename"]
            st.session_state["pending_navigation"] = "📝 Single Template Editor"
            st.rerun()
    if "device_profile_undo" in st.session_state:
        if st.button("Undo Profile Application", use_container_width=True):
            undo_device_profile_application()
            st.rerun()
    else:
        if not profiles:
            st.caption("No profiles saved yet.")
    if st.button("Create or Edit Profiles", use_container_width=True):
        st.session_state["pending_navigation"] = "🔧 Device Profiles"
        st.rerun()

if app_mode == "📁 Local Folder Sync":
    render_local_folder_sync_view()
elif app_mode == "📝 Single Template Editor":
    render_page_editor(selected_page)
elif app_mode == "📦 All Configs & ZIP Hub":
    render_batch_overview_view()
elif app_mode == "🔧 Device Profiles":
    render_device_profiles_view(profiles)

