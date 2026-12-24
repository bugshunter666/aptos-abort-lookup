"""The error tables, loaded from the JSON generated out of the framework sources."""
import json
import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as handle:
        return json.load(handle)


def errors():
    return load("errors.json")


def categories():
    return load("categories.json")["categories"]


def normalize_address(address):
    """0x0000...01 and 0x1 are the same account; print them the way people write them."""
    value = int(address, 16) if address.lower().startswith("0x") else int(address)
    return "0x%x" % value
