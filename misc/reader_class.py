class Reader():

    def __init__(self):
        """
        define channels for the reader hardware
        """
        pass

    def setup(self):
        """
        set up measuremnt parameters, like number of samples, duration
        :return:
        """
        pass

    def read(self):
        """
        call for data
        :return: counts (array, 2N) readings for alternating signal/background
        """
        pass

    def close(self):
        """
        close the connection to the reader
        :return:
        """
        pass