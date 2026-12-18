class Node:
    pass


class Program(Node):
    def __init__(self, count, statements):
        self.count = count
        self.statements = statements


class SetColor(Node):
    def __init__(self, target, color):
        self.target = target
        self.color = color


class SetBrightness(Node):
    def __init__(self, target, brightness):
        self.target = target
        self.brightness = brightness


class Turn(Node):
    def __init__(self, target, enabled):
        self.target = target
        self.enabled = enabled


class Wait(Node):
    def __init__(self, duration, unit):
        self.duration = duration
        self.unit = unit
        self.milliseconds = int(duration.value) * (1000 if unit.value == "s" else 1)


class Repeat(Node):
    def __init__(self, count, statements):
        self.count = count
        self.statements = statements
