import math


def rectangle_perimeter(width, height):
    return 2 * (width + height)


def circle_area(radius):
    return math.pi * radius * radius


def circle_circumference(radius):
    return 2 * math.pi * radius


def describe(radius):
    area = circle_area(radius)
    circumference = circle_circumference(radius)
    return f"area={area:.2f} circumference={circumference:.2f}"


def summary(radii):
    return [round(circle_area(r), 2) for r in radii]
