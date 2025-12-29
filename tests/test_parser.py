from formats.parser import parse_cars


def test_parse_cars_reads_required_fields():
    with open("tests/fixtures/sample.xml", "rb") as f:
        data = f.read()

    cars = parse_cars(data)
    assert len(cars) == 1
    car = cars[0]
    assert car.mark_id == "Toyota"
    assert car.folder_id == "123"
    assert car.modification_id == "Corolla"
    assert car.year == 2018
    assert car.price == 750000
    assert car.url == "http://example.com/car/123"