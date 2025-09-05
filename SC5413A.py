from ctypes import *

"""
 ****************************** MIXER ***********************************
 * USB functions for SignalCore Inc SC5413A products using "libusb"
 * functions and driver
 *
 * "libusb" license is covered by the LGPL 
 *	
 *	Copyright (c) 2013-2019 SignalCore Inc.
 *	
 ****************************************************************************
 * SC5413A header file 
"""

MAXDESCRIPTORSIZE = 64
MAXDEVICES = 1
#  Define USB SignalCore ID

SCI_USB_VID = 0x277C		# SignalCore USB Vendor ID
SCI_USB_PID = 0x0017		# Product ID SC5413A
SCI_SN_LENGTH = 0x08
SCI_PRODUCT_NAME = "SC5413A"

#  Define SignalCore USB endpoints
SCI_ENDPOINT_IN_INT = 0x81
SCI_ENDPOINT_OUT_INT = 0x02
SCI_ENDPOINT_IN_BULK = 0x83
SCI_ENDPOINT_OUT_BULK = 0x04

# 	Define for control endpoints
USB_ENDPOINT_IN = 0x80
USB_ENDPOINT_OUT = 0x00
USB_TYPE_VENDOR = (0x02 << 5)
USB_RECIP_INTERFACE = 0x01

# Calibration EEPROM parameters dimensions

# Define labels
CH_I = 0x00
CH_Q = 0x01
RF_ATTEN1 = 0x00
RF_ATTEN2 = 0x01
RF_ATTEN3 = 0x02
RF_ATTEN3 = 0x02

# EEPROM SIZE
CALEEPROMSIZE = 32768		# bytes
USEREEPROMSIZE = 32768		# bytes

# Define error codes used
error_dict = {'0':'SUCCESS',
              '-1':'USB_DEVICE_ERROR',
              '-2':'USB_TRANSFER_ERROR',
              '-3':'INPUT_NULL',
              '-4':'COMM_ERROR',
              '-5':'INPUT_NOT_ALLOC',
              '-6':'EEPROM_OUT_BOUNDS',
              '-7':'INVALID_ARGUMENT',
              '-8':'INPUT_OUT_OF_RANGE',
              '-9':'NO_REF_WHEN_LOCK',
              '-10':'NO_RESOURCE_FOUND',
              '-11':'INVALID_COMMAND',
              }

# Define device registers
INITIALIZE = 0x01		# Initialize the devices
SET_SYSTEM_ACTIVE = 0x02		# Set the System Active light
#
RF_FREQUENCY =      0x10		# Using Frequency to set up the the LO and RF filters automatically
RF_GAIN =           0x11		# Set Gain (Not Implemented)
RF_AMPLIFIER =      0x12		# Selects the RF amplifiers (2) to enable/disable
RF_ATTENUATION =    0x13		# Set the RF attenuation for the 3 DSA
RF_PATH =           0x14		# Select the main (0) or auxillary (1) rf input path
RF_FILTER_SELECT =  0x15		# Allows the user to manually select the RF filter in the RF filter bank
LO_FILTER_SELECT =  0x16		# Allows the user to manually select the LO filter
LO_OUT_ENABLE =     0x17		# Enable LO output)
DC_OFFSET_DAC =     0x1A		# Sets the DC offset on each of the differential I and Q channels (0 to 0xFFF)
LINEARITY_DAC =     0x1B		# Sets the Linearity DAC (0to0xFFF)
STORE_STARTUP_STATE = 0x1D		# Store the current state as default
USER_EEPROM_WRITE = 0x1F		# calibration EEPROM write

GET_DEVICE_STATUS = 0x20		# Get Device Status
GET_TEMPERATURE =   0x21		# Get Temperature
USER_EEPROM_READ =  0x23		# Read user EEPROM byte
CAL_EEPROM_READ =   0x24		# Read Cal EEPROM byte
FETCH_RF_PARAMETERS = 0x26		# Fetch RF Parameters


class DeviceInfoT(Structure):
    _fields_ = [('product_serial_number', c_uint),
                ('rf_module_serial_number', c_uint),
                ('firmware_revision', c_float),
                ('hardware_revision', c_float),
                ('cal_date', c_uint),
                ('man_date', c_uint)]
device_info_t = DeviceInfoT()


class DeviceStatus(Structure):
    _fields_ = [('rf_amp_enable', c_bool),
                ('rf_path', c_bool),
                ('lo_enable', c_bool),
                ('device_access', c_bool)]
device_status_t = DeviceStatus()


class RfParams(Structure):
    _fields_ = [('frequency', c_ulonglong),
                ('atten0', c_ubyte),
                ('atten1', c_ubyte),
                ('atten2', c_ubyte),
                ('atten3', c_ubyte),
                ('rf_filter', c_ubyte),
                ('lo_filter', c_ubyte),
                ('offset_dac_I', c_ushort),
                ('offset_dac_Q', c_ushort),
                ('linear_dac_I', c_ushort),
                ('linear_dac_Q', c_ushort)]
rf_params_t = RfParams()


class DeviceHandle(Structure):
    # handle_t = HANDLE()
    _fields_ = [('handle', c_char_p),
                ('context', c_char_p)]
device_handle_t = DeviceHandle()
device_handle_p = pointer(device_handle_t)


class SC5413A:
    __doc__ = 'Driver for Signal Core SC5413A Mixer'

    def __init__(self):
        # args
        # print('init')
        self._dll = CDLL('sc5413a')

        # effectively declaring variable types
        # self._devices_number = c_uint()
        self._handle = device_handle_p
        # buffer for instrument search - to allow for multiple sc55413's
        buffers = [create_string_buffer(MAXDESCRIPTORSIZE + 1) for bid in range(MAXDEVICES)]
        self.buffer_pointer_array = (c_char_p * MAXDEVICES)()
        for device in range(MAXDEVICES):
            self.buffer_pointer_array[device] = cast(buffers[device], c_char_p)
        self._buffer_pointer_array_p = cast(self.buffer_pointer_array, POINTER(c_char_p))

        # Find the serial numbers of all SignalCore devices with
        # the same product ID
        # print('Searching for SC5506 devices')

        n_found = self._dll.sc5413a_SearchDevices(self._buffer_pointer_array_p)
        # print(n_found, "devices found")
        # print(self.buffer_pointer_array[0])
        if n_found == 0:
            # doesn't return zero
            raise RuntimeError('Error searching for SC5413A device')
        # print('open')
        self.open()
        # print('ready')

    def open(self) -> None:
        # open the first device found
        # print(self.buffer_pointer_array[0])
        # print(type(self.buffer_pointer_array[0]))
        self._dll.sc5413a_OpenDevice.restype = type(device_handle_p)
        self._handle = self._dll.sc5413a_OpenDevice(self.buffer_pointer_array[0])

    def close(self) -> None:
        msg = self._dll.sc5413a_CloseDevice(self._handle)
        self._error_handler(msg)

    def _error_handler(self, msg: int) -> None:
        """Display error when setting the device fail.

        Args:
            msg (int): error key, see error_dict dict.

        Raises:
            BaseException
        """
        if msg != 0:
            raise BaseException("Couldn't set the device due to {}.".format(error_dict[str(msg)]))
        else:
            pass

    def usb_transfer(self, size, buffer_out, buffer_in):
        """generic USB transfer function

        :param size: (int) byte count (?)
        :param buffer_out: pointer to c_ubyte buffer to write from
        :param buffer_in: pointer to c_ubyte buffer for read to
        :return: None
        """
        msg = self._dll.UsbTransfer(self._handle, c_int(size), byref(buffer_out), byref(buffer_in))

    def register_write(self, command_byte, instruction_word):
        """	Writing the register

        :param command_byte: c_uchar commandByte contains the target register address,
            eg 0x10 is the frequency register
        :param instrution_word: c_ulonglong 64 bit instructWord contains necessary
            data for the specified register address
        :return: None
        """
        msg = self._dll.sc5413a_RegWrite(self._handle, c_ubyte(command_byte),
                                         c_ulonglong(instruction_word))
        self._error_handler(msg)

    def register_read(self, command_byte, instruction_word, received_word):
        """ Reading the register

        :param command_byte: commandByte contains the target register address,
            eg 0x10 is the frequency register
        :param instruction_word: 64 bit instructWord contains necessary data
            for the specified register address
        :param received_word: 32 bit receivedWord is the return data request
            through the commandByte and instructWord
        :return: reply string
        """
        reply = c_ulonglong()
        msg = self._dll.sc5413a_RegRead(self._handle, c_ubyte(command_byte),
                                         c_ulonglong(instruction_word), byref(reply))
        self._error_handler(msg)
        return reply

    ######################################################################
    # configuration

    def init_device(self, mode):
        """Initializes the device

        :param mode: 	0: 	The device initializes to the power up state
                        1:	The device reprograms all internal components to
                            the current device state
        :return: None
        """
        msg = self._dll.sc5413a_InitDevice(self._handle, c_bool(mode))
        self._error_handler(msg)

    def set_frequency(self, frequency):
        """Sets the device frequency so the device can automatically use the
        information to set the optimal filters in the LO and RF filter banks.

        :param frequency: frequency in Hz up to 3,900,000,000 Hz
        :return: frequency value rounded to nearest 1 Hz.
        """
        intf = round(frequency)
        msg = self._dll.sc5413a_SetFrequency(self._handle, c_ulonglong(intf))
        self._error_handler(msg)
        return intf

    def set_rf_gain(self, gain):
        """Sets the device gain

        :param gain: gain in dB
        :return: None
        """
        msg = self._dll.sc5413a_SetRfGain(self._handle, c_float(gain))
        self._error_handler(msg)

    def set_rf_amplifier(self, mode):
        """Enable Amplifier.

        :param mode: Enables/disable the Amplifier
        :return:
        """
        msg = self._dll.sc5413a_SetRfAmplifier(self._handle, c_bool(mode))
        self._error_handler(msg)

    def set_rf_path(self, path):
        """Set the input RF path

        :param mode: 0 Selects the main path, 1 selects the auxilliary path.
               The auxilliary path is usually selected as a calibration path
               without breaking the DUT which is usually attached to the main path.
        :return:
        """
        msg = self._dll.sc5413a_SetRfPath(self._handle, c_bool(path))
        self._error_handler(msg)

    def set_lo_out(self, mode):
        """ Enables/disables the LO output

        :param mode: 0 disables the LO output, 1 Enables it for common LO drive in phase coherent
                    application where more than one demodulator/modulator is used.
        :return: None
        """
        msg = self._dll.sc5413a_SetLoOut(self._handle, c_bool(mode))
        self._error_handler(msg)

    def set_rf_attenuation(self, attenuator, atten):
        """ Sets the Attenuation

        :param attenuator: 0,1,2,3
        :param atten: the level of attenuation (0-30, 1 dB step)
        :return: None
        """
        msg = self._dll.sc5413a_SetRfAttenuation(self._handle, c_ubyte(attenuator), c_ubyte(atten))
        self._error_handler(msg)

    def set_rf_filter(self, filter):
        """ Select the RF filter from the RF filter bank

        :param filter: 0-8, 9 filters in all
        :return: None
        """
        msg = self._dll.sc5413a_SetRfFilter(self._handle, c_ubyte(filter))
        self._error_handler(msg)

    def set_lo_filter(self):
        """ Select the LO filter from the LO filter bank

        :param filter: 0-8, 9 filters in all
        :return: None
        """
        msg = self._dll.sc5413a_SetLoFilter(self._handle, c_ubyte(filter))
        self._error_handler(msg)

    def set_dc_offset_dac(self, channel, dac_value):
        """ Set the DC offset of the differential output

        :param channel: channel		I or Q
        :param dac_value: sets the DC offset voltage at the IQ modulator core. Voltage adjust is
            approximately +/- 0.05 V. The default factory setting is 8038
        :return:
        """
        msg = self._dll.sc5413a_SetDcOffsetDac(self._handle, c_ubyte(channel), c_ushort(dac_value))
        self._error_handler(msg)

    def set_linearity_dac(self, channel, dac_value):
        """ Set the linearity of the IQ modulator

        :param channel:     I or Q
        :param dac_value: 	Sets the bias point of the IQ modulator, which affects the linearity of the device
            This Voltage is typically set to 0.6V. V_linearity = (dacValue/4095)*5V.
            A DAC value of 3935 is recommended and is also the default factory setting.
        :return: None
        """
        msg = self._dll.sc5413a_SetLinearityDac(self._handle, c_ubyte(channel), c_ushort(dac_value))
        self._error_handler(msg)

    def write_user_eeprom(self, address, byte_data):
        """Write User EEPROM

        :param address: the address of the EEPROM memory to write to
        :param byte_data: the byte data to write to the specified memory address
        :return: None
        """
        msg = self._dll.sc5413a_WriteUserEeprom(self._handle, c_uint(address), c_ubyte(byte_data))
        self._error_handler(msg)

    def store_current_state(self):
        """ Store the current state of the signal source into EEPROM as the default startup state

        :return: None
        """
        msg = self._dll.sc5413a_StoreCurrentState(self._handle)
        self._error_handler(msg)

    ######################################################
    # Read functions

    def get_device_info(self):
        """ retrives the device attributes

        Function retrives the device attributes such as product serial, calibration dates,
        firmware revisions

        :return: device information as DeviceInfoT structure
        """
        msg = self._dll.sc5413a_GetDeviceInfo(self._handle, byref(device_info_t))
        self._error_handler(msg)
        return device_info_t

    def get_device_status(self):
        """ retrieves the device status

        retrives the device status - PLL locks status, ref clk config, etc see
        deviceStatus_t type

        :return: device status as a DeviceStatusT structure
        """
        msg = self._dll.sc5413a_GetDeviceStatus(self._handle, byref(device_status_t))
        self._error_handler(msg)
        return device_status_t

    def get_temperature(self):
        """ Retrieves the device temperature in degrees Celsius

        :return: temperature as float
        """
        temperature = c_float()
        msg = self._dll.sc5413a_GetTemperature(self._handle, byref(temperature))
        self._error_handler(msg)
        return temperature.value

    def read_cal_eeprom(self, address):
        """ Retrieves a single byte from Cal-EEPROM address

        :param address: memory address
        :return: 1 byte
        """
        data_byte = c_ubyte()
        msg = self._dll.sc5413a_ReadUserEeprom(self._handle, c_uint(address), byref(data_byte))
        self._error_handler(msg)
        return data_byte.value

    def read_user_eeprom(self, address):
        """ Retrieves a single byte from User-EEPROM address

        :param address: memory address
        :return: 1 byte
        """
        data_byte = c_ubyte()
        msg = self._dll.sc5413a_ReadUserEeprom(self._handle, c_uint(address), byref(data_byte))
        self._error_handler(msg)
        return data_byte.value

    def get_rf_params(self):
        """ Retrieves the current device rf parameters

        :return: rf parameters as an RfParamsT structure
        """
        msg = self._dll.sc5413a_FetchRfParams(self._handle, byref(rf_params_t))
        self._error_handler(msg)
        return rf_params_t


if __name__ == '__main__':
    mixer = SC5413A()

    mixer.init_device(0)
    mixer.set_dc_offset_dac(CH_I, 8038)
    mixer.set_dc_offset_dac(CH_Q, 8038)
    mixer.set_linearity_dac(CH_I, 3935)
    mixer.set_linearity_dac(CH_Q, 3935)

    info = mixer.get_device_info()
    print("product_serial_number: ", hex(info.product_serial_number))
    print("rf_module_serial_number: ", hex(info.rf_module_serial_number))
    print('firmware: ', info.firmware_revision)
    print("hardware: ", info.hardware_revision)
    print('cal_date: ', hex(info.cal_date))
    print('mfr date: ', hex(info.man_date))

    temp = mixer.get_temperature()
    print('\nTemperature: ', temp)

    status = mixer.get_device_status()
    print('\nrf_amp_enable: ', status.rf_amp_enable)
    print('rf_path: ', status.rf_path),
    print('lo_enable', status.lo_enable),
    print('device_access', status.device_access)

    mixer.close()