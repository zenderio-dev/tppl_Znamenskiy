class PascalError(Exception):
    def __init__(self, category, line, column, message):
        super().__init__(message)
        self.category = category
        self.line = line
        self.column = column
