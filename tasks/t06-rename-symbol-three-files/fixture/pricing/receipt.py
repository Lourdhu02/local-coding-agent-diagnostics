from pricing import constants


def receipt_tax(net):
    return round(net * constants.TAX_RATE, 2)
