from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def evaluar_xml(ruta_xml: Path) -> tuple[bool, list[str]]:
    errores: list[str] = []
    if not ruta_xml.exists():
        return False, [f"No se encontró el archivo XML: {ruta_xml}"]

    tree = ET.parse(ruta_xml)
    root = tree.getroot()

    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    total_tests = 0
    total_failures = 0
    total_errors = 0

    for suite in suites:
        tests = int(suite.attrib.get("tests", len(suite.findall("testcase"))))
        failures = int(suite.attrib.get("failures", 0))
        errors = int(suite.attrib.get("errors", 0))
        total_tests += tests
        total_failures += failures
        total_errors += errors

        for case in suite.findall("testcase"):
            name = case.attrib.get("name", "test_sin_nombre")
            if case.find("failure") is not None:
                errores.append(f"FALLO en {name}")
            if case.find("error") is not None:
                errores.append(f"ERROR en {name}")

    if total_tests == 0:
        errores.append("No se ejecutaron pruebas en el XML")

    aprobado = total_tests > 0 and total_failures == 0 and total_errors == 0 and not errores
    return aprobado, errores


def main() -> int:
    xml_files = sorted(Path(".").glob("*.xml"))
    if not xml_files:
        print("GATE FALLIDO: No hay reportes XML para evaluar.")
        return 1

    todo_ok = True
    for xml_file in xml_files:
        ok, detalles = evaluar_xml(xml_file)
        if ok:
            print(f"GATE OK: {xml_file.name}")
        else:
            todo_ok = False
            print(f"GATE FALLIDO: {xml_file.name} -> {', '.join(detalles)}")

    return 0 if todo_ok else 1


if __name__ == "__main__":
    sys.exit(main())