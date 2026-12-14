"""Small inventory example."""


def available_items(products):
    return [item for item in products if item["stock"] > 0]
