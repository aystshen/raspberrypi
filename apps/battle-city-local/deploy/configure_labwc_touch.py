#!/usr/bin/env python3
"""Configure the ADS7846 touchscreen for the 480x320 Labwc desktop."""

from __future__ import annotations

import argparse
import os
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

DEVICE_NAME = "ADS7846 Touchscreen"
OUTPUT_NAME = "SPI-1"
CALIBRATION_MATRIX = "1 0 0 0 -1 1"
DEFAULT_NAMESPACE = "http://openbox.org/3.4/rc"


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _namespace(tag: str) -> str:
    if tag.startswith("{"):
        return tag[1:].split("}", 1)[0]
    return ""


def _child(parent: ET.Element, name: str) -> ET.Element | None:
    return next((element for element in parent if _local_name(element.tag) == name), None)


def _direct_children(parent: ET.Element, name: str) -> list[ET.Element]:
    return [element for element in parent if _local_name(element.tag) == name]


def _configure(root: ET.Element, namespace: str) -> None:
    def qname(name: str) -> str:
        return f"{{{namespace}}}{name}" if namespace else name

    touches = [
        element
        for element in _direct_children(root, "touch")
        if element.get("deviceName") == DEVICE_NAME
    ]
    touch = touches[0] if touches else ET.SubElement(root, qname("touch"))
    for duplicate in touches[1:]:
        root.remove(duplicate)
    touch.set("deviceName", DEVICE_NAME)
    touch.set("mapToOutput", OUTPUT_NAME)
    touch.set("mouseEmulation", "yes")

    libinput = _child(root, "libinput")
    if libinput is None:
        libinput = ET.SubElement(root, qname("libinput"))
    devices = [
        element
        for element in _direct_children(libinput, "device")
        if element.get("category") == "touch"
    ]
    device = devices[0] if devices else ET.SubElement(libinput, qname("device"))
    for duplicate in devices[1:]:
        libinput.remove(duplicate)
    device.set("category", "touch")
    matrix = _child(device, "calibrationMatrix")
    if matrix is None:
        matrix = ET.SubElement(device, qname("calibrationMatrix"))
    matrix.text = CALIBRATION_MATRIX


def configure_file(path: Path) -> bool:
    original = path.read_text(encoding="utf-8") if path.exists() else None
    if original is not None:
        parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
        root = ET.parse(path, parser).getroot()
        if _local_name(root.tag) not in ("openbox_config", "labwc_config"):
            raise ValueError(f"unsupported Labwc config root: {root.tag}")
        namespace = _namespace(root.tag)
    else:
        namespace = DEFAULT_NAMESPACE
        root = ET.Element(f"{{{namespace}}}openbox_config")

    if namespace:
        ET.register_namespace("", namespace)
    _configure(root, namespace)
    ET.indent(root, space="  ")
    rendered = '<?xml version="1.0"?>\n' + ET.tostring(
        root, encoding="unicode"
    ) + "\n"
    if rendered == original:
        return False

    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=path.name + ".", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(rendered)
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        default=Path.home() / ".config/labwc/rc.xml",
    )
    args = parser.parse_args()
    changed = configure_file(args.path)
    print(f"{'Updated' if changed else 'Unchanged'} {args.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
