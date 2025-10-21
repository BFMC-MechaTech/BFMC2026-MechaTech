import numpy as np


class QuinticSteeringSegment:
    AMPLIFIER = 3.5
    WHEELBASE = 0.263
    DISCR_STEP = 1e-2
    STEPS_AMT = 75

    def __init__(self, x0, y0, dy0, x1, y1, dy1):
        self.__x_vals = np.linspace(x0, x1, self.STEPS_AMT)
        self.__coeffs = self.__computeCoeffs(x0, y0, dy0, x1, y1, dy1)
        self.__arc_lengths = self.__computeArcLengths()
        self.path_length = self.__arc_lengths[-1]

    def computeSteeringAngle(self, s):
        s_clipped = np.clip(s, self.DISCR_STEP, self.path_length - self.DISCR_STEP)
        theta1 = np.radians(self.__getHeading(s_clipped - self.DISCR_STEP))
        theta2 = np.radians(self.__getHeading(s_clipped + self.DISCR_STEP))
        curvature = (theta2 - theta1) / (2 * self.DISCR_STEP)
        return -round(self.AMPLIFIER * np.degrees(np.arctan(self.WHEELBASE * curvature)))

    def __getHeading(self, s):
        x = np.interp(s, self.__arc_lengths, self.__x_vals)
        slope = self.__getDerivative(x)
        return np.degrees(np.arctan(slope))

    def __computeCoeffs(self, x0, y0, dy0, x1, y1, dy1):
        A = np.array([
            [1, x0, x0**2, x0**3, x0**4, x0**5],
            [0, 1, 2*x0, 3*x0**2, 4*x0**3, 5*x0**4],
            [0, 0, 2, 6*x0, 12*x0**2, 20*x0**3],
            [1, x1, x1**2, x1**3, x1**4, x1**5],
            [0, 1, 2*x1, 3*x1**2, 4*x1**3, 5*x1**4],
            [0, 0, 2, 6*x1, 12*x1**2, 20*x1**3],
        ])
        B = np.array([y0, dy0, 0, y1, dy1, 0])
        return np.linalg.solve(A, B)

    def __getDerivative(self, x):
        return sum(i * c * x**(i - 1) for i, c in enumerate(self.__coeffs) if i > 0)

    def __computeArcLengths(self):
        dx = self.__x_vals[1] - self.__x_vals[0]
        dy = [self.__getDerivative(x) for x in self.__x_vals]
        return np.cumsum(np.sqrt(1 + np.array(dy) ** 2) * abs(dx))