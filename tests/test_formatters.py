from formats.yml import format_yml
from formats.parser import parse_cars


def test_format_yml_contains_offer_and_fields():
    with open("tests/fixtures/sample.xml", "rb") as f:
        data = f.read()

    cars = parse_cars(data)
    out = format_yml(cars)
    assert "<offers>" in out
    assert "<offer" in out
    assert "<vendor>Toyota</vendor>" in out
    assert "<price>750000</price>" in out
