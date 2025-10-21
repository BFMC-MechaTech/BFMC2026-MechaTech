class Filter:
    FILT_COEF = 0.65
    PRESENCE_LOST = 45
    VERIFICATION_LOST = 25

    def __init__(self):
        self.filt_val = None
        self.invoke_flag = True
        self.missing_counter = 0
        self.skipped_counter = 0
        self.verify_val = None

    def expRunningAverage(self, new_val):
        if self.invoke_flag:
            self.filt_val = new_val
            self.invoke_flag = False
        self.filt_val += (new_val - self.filt_val) * self.FILT_COEF

    def updateFiltValue(self, new_val):
        if new_val is not None:
            self.expRunningAverage(new_val)
            self.missing_counter = 0
        else:
            self.missing_counter += 1
            if self.missing_counter >= self.PRESENCE_LOST:
                self.filt_val = None
                self.invoke_flag = True

    def updateVerifyValue(self, new_val):
        if new_val is not None:
            self.verify_val = new_val
            self.skipped_counter = 0
        else:
            self.skipped_counter += 1
            if self.skipped_counter >= self.VERIFICATION_LOST:
                self.verify_val = None

    def reset(self):
        self.filt_val = None
        self.invoke_flag = True
        self.missing_counter = 0