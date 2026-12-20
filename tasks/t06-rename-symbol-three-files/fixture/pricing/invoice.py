from pricing.constants import CURRENCY, TAX_RATE


def invoice_total(net_amounts):
    net = sum(net_amounts)
    return round(net * (1 + TAX_RATE), 2)


def invoice_line(description, net):
    gross = round(net * (1 + TAX_RATE), 2)
    return f"{description}: {gross:.2f} {CURRENCY}"
