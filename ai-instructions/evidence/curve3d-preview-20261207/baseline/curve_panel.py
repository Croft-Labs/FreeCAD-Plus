# Baseline: return the existing native Draft B-Spline task widget unchanged.
class Preview:
    proposed = False
    def __init__(self, native_form, owner, records):
        self.form = native_form
    def verify(self):
        return []
