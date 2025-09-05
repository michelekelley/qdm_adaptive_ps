from ctypes import *
from ctypes.wintypes import HANDLE
libname = 'sc5506a_usb'

MAXDESCRIPTORSIZE = 64
MAXDEVICES=1
"""
 ************************** RF SIGNAL GENERATOR ****************************
 * USB functions for SignalCore Inc SC5506A products using "libusb"
 * functions and driver
 *
 * "libusb" license is covered by the LGPL 
 *	
 *	Copyright (c) 2013-2018 SignalCore Inc.
 *	
 * Rev 2.0
 *
 * SC5506A header file for USB interface
 *
 ****************************************************************************
 * Changes to Rev 2.0
 * 1) header file renamed from sc5506a.h to sc5506a_usb.h to differentiate between interfaces
 * 2) device handle is type HANDLE (*void) instead of a *struct
 * 3) added Auto Power Level for each channel to the deviceStatus struct. Work only with
 *    firmware versions 4 and higher
 * 4) added function to retrieve parameters such as current channel frequency and power level.
 *    Works with firmware versions 4 and higher.
 *
"""

# ifndef __SC5506A_USB_H__
# define __SC5506A_USB_H__

#  Define USB SignalCore ID

SCI_USB_VID = 0x277C  # SignalCore Vendor ID
SCI_USB_PID = 0x0016  # Product ID SC5506A
SCI_SN_LENGTH = 0x08
SCI_PRODUCT_NAME = "SC5506A"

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

# channel index assignment
CH1 = 0  # channel #1 is 0 (zero)
CH2 = 1  # channel #2 is 1

POWER_OUTPUT_DISABLED = 0
POWER_OUTPUT_ENABLED = 1
ALC_DISABLED = True
ALC_ENABLED = False

# Attenuator assignments
CH1ATTEN0 = 0
CH1ATTEN1 = 1
CH2ATTEN0 = 2
CH2ATTEN1 = 3

# EEPROM SIZE
CALEEPROMSIZE = 65536  # bytes
USEREEPROMSIZE = 32768  # bytes

# The Fine tune frequency stepping modes
DISABLEDALC = 1  # Disable ALC close loop, use open loop level control
DISABLEAUTOLEVEL = 1    # Level correction is disabled when frequency
                        # is tuned, user set the new rf level
DDSFINEMODE = 2  # 1 Hz tuning steps, DDS & PLL implementation

CHANNEL_ACTIVE = 0
CHANNEL_STANDBY = 1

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
INITIALIZE = 0x01  # Initialize the devices
SET_SYSTEM_ACTIVE = 0x02  # Set the System Active light
#
RF_FREQUENCY = 0x10  # set the frequency
RF_POWER = 0x11  # Set Power
RF_OUT_ENABLE = 0x12  # Enable RF output
AUTO_POWER_DISABLE = 0x13  # Disable the auto power correction on freq changes
RF_ALC_MODE = 0x14  # selects the close (0) or open (1) ALC modes
DEVICE_STANDBY = 0x15  # Places the channel in standby mode and powering down the analog circuits
REFERENCE_MODE = 0x16  # Reference Settings
GET_TEMPERATURE = 0x17  # load sensor temperature into the SPI output buffer
GET_DEVICE_STATUS = 0x18  # load the board status into the SPI output buffer
USER_EEPROM_READ = 0x1A  # transfer user EEPROM data to SPI output buffer
USER_EEPROM_WRITE = 0x1B  # calibration EEPROM write
USER_EEPROM_READ64 = 0x1C  # transfer cal EEPROM data to USB in 64 byte chucks
REFERENCE_DAC_SETTING = 0x1D  # set reference DAC
RF_PHASE_ADJUST = 0x1F  # phase adjustment
CAL_EEPROM_READ = 0x21  # reads a byte from the user EEPROM
CAL_EEPROM_READ64 = 0x22  # reads 64 bytes from the user EEPROM
STORE_STARTUP_STATE = 0x23  # store the new default state
SET_ALC_DAC_VALUE = 0x24  # set the rf acl dac value
GET_DEVICE_PARAMS = 0x25  # get frequency and levels parameters of each channel (only firmware >= rev2)
GET_ALC_DAC_VALUE = 0x39  # read back the rf alc dac value


class DeviceInfoT(Structure):
    _fields_ = [('product_serial_number', c_uint),
                ('rf_module_serial_number', c_uint),
                ('firmware_revision', c_float),
                ('hardware_revision', c_float),
                ('cal_date', c_uint),
                ('man_date', c_uint)]
device_info_t = DeviceInfoT()


class DeviceStatus_t(Structure):
    _fields_ = [('ch1_auto_level_enable', c_ubyte),
                ('ch2_auto_level_enable', c_ubyte),
                ('ch1_alc_open', c_ubyte),
                ('ch2_alc_open', c_ubyte),
                ('ch1_rf_out_enable', c_ubyte),
                ('ch2_rf_out_enable', c_ubyte),
                ('ch1_standby_enable', c_ubyte),
                ('ch2_standby_enable', c_ubyte),
                ('ch1_sum_pll_status', c_ubyte),
                ('ch1_crs_pll_status', c_ubyte),
                ('ch1_fine_pll_status', c_ubyte),
                ('ch2_sum_pll_status', c_ubyte),
                ('ch2_crs_pll_status', c_ubyte),
                ('ch2_fine_pll_status', c_ubyte),
                ('vcxo_pll_status', c_ubyte),
                ('tcxo_pll_status', c_ubyte),
                ('ext_ref_detected', c_ubyte),
                ('ext_ref_lock_enable', c_ubyte),
                ('ref_clock_out_enable', c_ubyte),
                ('device_access', c_ubyte)]
device_status_t = DeviceStatus_t()


class _deviceParams(Structure):
    _fields_ = [('ch1_frequency', c_double),
                ('ch2_frequency', c_double),
                ('ch1_power_level', c_double),
                ('ch2_power_level', c_double)]
device_params_t = _deviceParams()


class SC5506A:
    __doc__ = 'Driver for Signal Core SC5506A Signal Generator'

    def __init__(self):
        # args
        # print('init')
        self._dll = CDLL('sc5506a_usb')

        # effectively declaring variable types
        self._devices_number = c_uint()
        self._handle = HANDLE()

        # buffer array for instrument search - to allow for multiple sc5506's
        # one string buffer for each possible device
        buffers = [create_string_buffer(MAXDESCRIPTORSIZE + 1) for bid in range(MAXDEVICES)]
        # create pointers to the string buffers
        self.buffer_pointer_array = (c_char_p * MAXDEVICES)()
        # assign the pointers to the string buffers
        for device in range(MAXDEVICES):
            self.buffer_pointer_array[device] = cast(buffers[device], c_char_p)
        # create a pointer to the pointer array ( like **buffers in C )
        self._buffer_pointer_array_p = cast(self.buffer_pointer_array, POINTER(c_char_p))

        # Find the serial numbers of all SignalCore devices with
        # the same product ID
        # print('Searching for SC5506 devices')
        found = self._dll.sc5506a_SearchDevices(self._buffer_pointer_array_p,
                                                    byref(self._devices_number))
        # print(self.buffer_pointer_array[0])
        if found:
            # doesn't return zero
            raise RuntimeError('Failed to find any device')
        # print('open')
        self.open()
        # print('ready')

    def open(self) -> None:
        self._dll.sc5506a_OpenDevice(self.buffer_pointer_array[0], byref(self._handle))

    def close(self) -> None:
        msg = self._dll.sc5506a_CloseDevice(self._handle)
        self._error_handler(msg)

    ####################################################################
    # Low-level communication operations

    def reg_write(self, commandByte, instructWord) -> \
            None:
        """Writing a register - low level

        :param commandByte: the target register address, eg 0x10 is frequency
        :param instructWord: 64 bit data to write to the address
        :return: error code
        """
        msg = self._dll.sc5506a_RegWrite(self._handle, c_ubyte(commandByte),
                                         c_ulonglong(instructWord))
        self._error_handler(msg)

    def reg_read(self, commandByte, instructWord):
        """Reading the register - low level

        :param commandByte:  the target register address, eg 0x10 is frequency
        :param instructWord: 64 bit instructWord contains necessary data for
        the specified register address  (why does it need an instruction word?)
        :return:  32 bit receivedWord is the return data requested
        through the commandByte and instructWord (why only 32 bits?)
        """
        receivedWord = c_ulong()
        self._dll.sc5506a_RegRead(self._handle, c_ubyte(commandByte),
                                  c_ulonglong(instructWord),
                                  byref(receivedWord))
        return receivedWord.value

    def _error_handler(self, msg: int) -> None:
        """Display error when setting the device fail.

        Args:
            msg (int): error key, see error_dict dict.

        Raises:
            BaseException
        """
        if msg != 0:
            raise BaseException("Couldn't set the device due "
                                "to {}.".format(error_dict[str(msg)]))
        else:
            pass

    ###########################################################################
    # configuration wrapper functions

    def disable_auto_level(self, channel: int, mode: int):
        """Disables auto-adjustment of power level

        :param channel: int		1, 2
        :param mode: mode = 1 disables auto adjustment of the power level
        when frequency is changed. This may be an option for the user to set
        the frequency and power as a pair in some applications.
        :return: None
        """
        msg = self._dll.sc5506a_DisableAutoLevel(self._handle, c_ubyte(
            channel), c_ubyte(mode))
        self._error_handler(msg)

    def enable_power_output(self, channel, mode):
        """Enable/disables Power output

        :param channel: int		1, 2
        :param mode: Bool  enable, disable,  All attenuators are set to max
        attenuation and power is dialed down to minimum level
        :return: None
        """
        msg = self._dll.sc5506a_SetRfOutput(self._handle, c_ubyte(channel),
                                            c_ubyte(mode))
        self._error_handler(msg)

    def init_device(self, mode: int) -> None:
        """ Initializes the device

        :param mode: (int)
            0: 	Mode = 0 resets the device to the default power up state.
            1:	Mode = 1 resets the device but leaves it in its current state.
        :return: None
        """
        msg = self._dll.sc5506a_InitDevice(self._handle,  c_ubyte(mode))
        self._error_handler(msg)

    def set_alc_dac(self, channel, dac_value):
        """  Set the ALC DAC value of the channel

        :param channel: 1, 2
        :param dac_value:
        :return: None
        """
        msg = self._dll.sc5506a_SetAlcDac(self._handle, c_ubyte(channel),
                                          c_ubyte(dac_value))
        self._error_handler(msg)

    def set_alc_mode(self, channel: int, disable_alc: bool):
        """Enables/disable the output rf

        :param channel: int		1, 2
        :param disable_alc: True disables Alc for the channel, and power
        level is performed open loop. The amplitude accuracy may suffer
        slightly however disabling it could reduce amplitude settle times,
        and may improve sideband AM noise due to the loop.
        :return: None
        """
        msg = self._dll.sc5506a_SetAlcMode(self._handle, c_ubyte(channel),
                                           c_ubyte(disable_alc))
        self._error_handler(msg)

    def set_channel_standby(self, channel: int, standby_status: int) -> None:
        """ Puts the device in power standby mode

        :param channel: (int) the output channel
        :param standby_status: (int)
            0  take device out of power standby.  If the device was in standby,
                the device will be reprogrammed to the previous state.  The
                device channel needs about a second to stabilize
            1  The device channel is taken into standby. All power to the channel
                components are turned off. Conserves power consumption when
                not in use.
        :return: None
        """
        msg = self._dll.sc5506a_SetDeviceStandby(self._handle, c_ubyte(channel),
                                                 c_ubyte(standby_status))
        self._error_handler(msg)

    def set_clock_reference(self, lock_ext_enable, ref_out_enable):
            """Set the reference clock configurations

            :param lock_ext_enable: enables the device to lock to an external
            source. If the source not available error code returns. The device
            will not attempt to lock and waits for source.
            :param ref_out_enable: enable the device to send out its reference clock
            :return: None
            """
            msg = self._dll.sc5506a_SetClockReferenc(self._handle, c_ubyte(
                lock_ext_enable), c_ubyte(ref_out_enable))
            self._error_handler(msg)

    def set_frequency(self, channel, frequency) -> None:
        """Sets the device frequency

        :param channel: (int) 1, 2 the output channel
        :param frequency: (float) in Hz
        :return: frequency value rounded to nearest 1 Hz
        """
        intf = round(frequency)
        msg = self._dll.sc5506a_SetFrequency(self._handle, c_ubyte(channel),
                c_ulonglong(intf))
        self._error_handler(msg)
        return intf

    def set_power_level(self, channel: int, power_level: float):
        """Sets the device power level

        :param channel:    channel		1, 2
        :param power_level: power		in dB
        :return: error code
        """
        msg = self._dll.sc5506a_SetPowerLevel(self._handle, c_ubyte(channel),
                c_float(power_level))
        self._error_handler(msg)

    def set_reference_dac(self, dac_value):
        """Sets the value of the Clock reference DAC

        :param dac_value: a 14 bit word Sets the value of the Clock reference DAC
        and hence the reference clock frequency
        :return: None
        """
        msg = self._dll.sc5506a_SetReferenceDAC(self._handle, c_uint(dac_value))
        self._error_handler(msg)


    def set_signal_phase(self, channel, phase):
        """Set the phase of the rf signal

        :param channel:  1, 2
        :param phase:  in degrees rotates the phase of the signal in degrees
        :return: None
        """
        msg = self._dll.sc5506a_SetSignalPhase(self._handle, c_ubyte(channel),
                                               c_float(phase))
        self._error_handler(msg)

    def store_current_state(self, channel: int):
        """Store the current state of the signal source

        Store the current state of the signal source into EEPROM as the
        default startup state

        :param channel: 1, 2
        :return: None
        """
        msg = self._dll.sc5506a_StoreCurrentState(self._handle,
                                                  c_ubyte(channel))
        self._error_handler(msg)

    def write_user_eeprom(self, memAdd, byteData):
        """Write data to a user eeprom address

        :param memAdd: the address of the EEPROM memory to write to
        :param byteData: the byte data to write to the specified memory address
        :return: None
        """
        msg = self._dll.sc5506a_WriteUserEeprom(self._handle, c_int(memAdd),
                                                c_ubyte(byteData))
        self._error_handler(msg)

    #############################################################
    # Read functions

    def get_alc_dac(self):
        """retrieves the current ALC DAC value of the channel

        :return: dacValue
        """
        dac_val = c_uint()
        msg = self._dll.sc5506a_GetAlcDac(self._handle, byref(dac_val))
        self._error_handler(msg)
        return dac_val

    def get_device_info(self):
        """Function fetches the device Info

        return: (_DeviceInfoT) device info
        """
        msg = self._dll.sc5506a_GetDeviceInfo(self._handle, byref(device_info_t))
        self._error_handler(msg)
        return device_info_t

    # for firmware > 4.0
    # def get_device_params(self):
    #     """fetches the device frequency and level
    #
    #     :return: device params as _deviceParams structure
    #     """
    #     msg = self._dll.sc5506a_GetDeviceParams(self._handle, byref(device_params_t))
    #     self._error_handler(msg)
    #     return device_params_t

    def get_device_status(self):
        """retrives the device status
        PLL locks status, ref clk config, etc see deviceStatus_t type
        :return: _DeviceStatus() object
        """
        msg = self._dll.sc5506a_GetDeviceStatus(self._handle, byref(device_status_t))
        self._error_handler(msg)
        return device_status_t

    def get_temperature(self):
        """Reads the device temperature

        :return: Temperature (float)
        """
        temperature = c_float()
        msg = self._dll.sc5506a_GetTemperature(self._handle, byref(temperature))
        self._error_handler(msg)
        return temperature.value

    def read_cal_eeprom(self, memAdd):
        """retrives a single byte from Cal-EEPROM address

        :param memAdd: memory address
        :return: byte
        """
        byteout = c_ubyte()
        msg = self._dll.sc5506a_ReadCalEeprom(self._handle, c_uint(memAdd), byref(byteout))
        return byteout.value

    def read_user_eeprom(self, memAdd):
        """retrives a single byte from User-EEPROM address

        :param memAdd: memory address
        :return: byte
        """
        byteout = c_ubyte()
        msg = self._dll.sc5506a_ReadUserEeprom(self._handle, c_uint(memAdd), byref(byteout))
        return byteout.value

## end of SC5506A class def

if __name__ == '__main__':
    siggen = SC5506A()
    siggen.init_device(0)
    info = siggen.get_device_info()
    print("product_serial_number: ", hex(info.product_serial_number))
    print("rf_module_serial_number: ", hex(info.rf_module_serial_number))
    print('firmware: ', info.firmware_revision)
    print("hardware: ", info.hardware_revision)
    print('cal_date: ', hex(info.cal_date))
    print('mfr date: ', hex(info.man_date))

    temp = siggen.get_temperature()
    print('Temperature: ', temp)

    siggen.close()
