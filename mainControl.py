#Michele Kelley 2023-2025

# Permission is hereby granted, free of charge, to any person 
# obtaining a copy of this software and associated documentation
# files (the "Software"), to deal in the Software without
# restriction, including without limitation the rights to use, copy,
# modify, merge, publish, distribute, sublicense, and/or sell copies
# of the Software, and to permit persons to whom the Software is 
# furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be
# included in all copies or substantial portions of the Software.

# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
# EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
# MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS
# BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN
# ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
# CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.


#Imports
from connectionConfig import *
import SC5506A as sg			# Signal Core signal generator
import SC5413A as mxr			# Signal Core mixer
from reader_daq_PDMR import Reader_DAQ
from pulsestreamer import PulseStreamer, Sequence
import pulsebuilder
import matplotlib.pyplot as plt
import numpy as np
from random import shuffle
from os.path import isdir 
from os import makedirs
import sys
from importlib import import_module
import numpy.random as rng
import nidaqmx 
import time
# import NewPort_Conex as stage
# import TimeTagger as TT
from optbayesexpt import OptBayesExpt, OptBayesExptNoiseParameter
from optbayesexpt.obe_nuisanceparam import OptBayesExptNuisanceParameter
import numpy.random as rng


#Definitions
ns = 1.
us = 1000.
ms = 1000000.
t_min = ns #pulsestreamer has 1 ns resolution

# This function validates the user inputs in the experiment config file
def validateUserInput(expCfg):
    # Check that N_scanPts, N_samples, N_OBEDvals are all integers and N_samples>=1, N_OBEDvals>= 2, N_scanPts>=2
    if (not isinstance(expCfg.N_samples, int)) or (expCfg.N_samples<1):
        print('Error: N_samples must be an integer >= 1.')
        sys.exit()

    if (not isinstance(expCfg.N_scanPts, int)) or (expCfg.N_scanPts<2):
        print('Error: N_scanPts must be an integer >= 2.')
        sys.exit()

    if (not isinstance(expCfg.N_OBEDvals, int)) or (expCfg.N_OBEDvals<2):
        print('Error: N_OBEDvals must be an integer >= 2.')
        sys.exit()

    #Pulse-sequence parameter checks:
    #Check that IQpadding is a multiple of t_min and >5*t_min:
    if expCfg.sequence in ['T2seq','XY8seq','correlSpecSeq']:
        if (expCfg.IQpadding<(5*t_min)) or (expCfg.IQpadding%t_min):
            print('Error: IQpadding is set to', expCfg.IQpadding,'which is either <',5*t_min,'or not a multiple of',t_min,'. Please edit IQpadding to ensure that it is >',5*t_min,'ns and a multiple of',t_min,'.')

    #Check t_duration in ESRseq is a multiple of (2*t_min):
    if expCfg.sequence == 'ESRseq':
        if expCfg.t_duration%(2*t_min):
            print('Warning: t_duration set to ', expCfg.t_duration,'ns, which is not an integer multiple of ',(2*t_min),'ns. Rounding t_duration to nearest multiple of ',(2*t_min),'ns...')
            expCfg.t_duration = (2*t_min)*round(expCfg.t_duration/(2*t_min))
            print('t_duration now set to ', expCfg.t_duration,'ns')

    # #Check that t_readoutDelay and t_AOM are multiples of t_min:
    if expCfg.sequence in ['RabiSeq','T2seq','XY8seq', 'correlSpecSeq', 'T1seq', 'ESRpulsed', 'ESRpulsedrep', 'Ramseyseq']:
        # if expCfg.t_readoutDelay%t_min:
        # 	print('Error: t_readoutDelay is set to ', expCfg.t_readoutDelay,'ns, which is not a multiple of ',t_min,'ns. Please set t_readoutDelay to an integer multiple of ',t_min,'ns.')
        # 	sys.exit()
        #
        # if expCfg.t_AOM%t_min:
        # 	print('Error: t_AOM is set to ', expCfg.t_AOM,'ns, which is not a multiple of ',t_min,'ns. Please set t_AOM to an integer multiple of ',t_min,'ns.')
        # 	sys.exit()

        #Check that t_readoutDelay and t_AOM are >5*t_min:
        if expCfg.t_AOM<(5*t_min):
            print('Error: t_AOM must be >',(5*t_min),'ns!')
            sys.exit()
        if expCfg.t_readoutDelay<(5*t_min):
            print('Error: t_readoutDelay must be >',(5*t_min),'ns!')
            sys.exit()

    #Check that tau0 in the correlation spectroscopy sequence is an integer multiple of 2*t_min:
    if expCfg.sequence == 'correlSpecSeq':
        if expCfg.tau0%(2*t_min):
            print('Error: tau0 is set to ', expCfg.tau0,'ns, which is not a multiple of ',(2*t_min),'ns. Please set tau0 to an integer multiple of ',(2*t_min),'ns.')
            sys.exit()
    #Number of XY8 repeats check:
    if expCfg.sequence in ['XY8seq', 'correlSpecSeq']:
        if expCfg.N<1 or (not isinstance(expCfg.N, int)):
            print('Error: number of XY8 repeats, N, must be an integer >=1.')
            sys.exit()

    #Pi-pulse length checks:
    #check sequences that only contain PI pulses (no PI/2)...
    # if expCfg.sequence in ['T1seq', 'ESRpulsed', 'ESRpulsedrep']:
    # 	if expCfg.t_pi<t_min or expCfg.t_pi%t_min:
    # 		print('Error: requested pi pulse length ',expCfg.t_pi,'ns is either <',t_min,'ns or not an integer multiple of ',t_min,'ns.')
    # 		sys.exit()
    #check sequences with PI/2 pulses...
    if expCfg.sequence in ['T2seq','XY8seq','correlSpecSeq']:
        # Check if the user has input a pi-pulse length which is shorter than (2*t_min) or not a multiple of 2*t_min:
        if expCfg.t_pi<(2*t_min):
            print('Error: requested pi pulse length=',expCfg.t_pi,'ns is <',(2*t_min),'ns. t_pi must be set to at least',(2*t_min),'ns.')
            sys.exit()
        if expCfg.t_pi%(2*t_min):
            print('Warning: t_pi set to ', expCfg.t_pi,'ns, which is not an integer multiple of ',(2*t_min),'ns. Rounding t_pi to nearest multiple of ',(2*t_min),'ns...')
            expCfg.t_pi = (2*t_min)*round(float(expCfg.t_pi)/(2*t_min))
            print('t_pi now set to ', expCfg.t_pi,'ns')
    if expCfg.sequence in ['Ramseyseq']:
        # Check if the user has input a pi-pulse length which is shorter than (2*t_min) or not a multiple of 2*t_min:
        if expCfg.t_piby2<(t_min):
            print('Error: requested pi pulse length=',expCfg.t_piby2,'ns is <',(t_min),'ns. t_pi must be set to at least',(t_min),'ns.')
            sys.exit()
        if expCfg.t_piby2%(t_min):
            print('Warning: t_pi/2 set to ', expCfg.t_piby2,'ns, which is not an integer multiple of ',(t_min),'ns. Rounding t_pi to nearest multiple of ',(t_min),'ns...')
            expCfg.t_piby2 = (t_min)*round(float(expCfg.t_piby2)/(t_min))
            print('t_piby2 now set to ', expCfg.t_piby2,'ns')
    # Scan step-size checks:
    if (expCfg.sequence == 'ESRseq'):
        # Frequencies must be integer multiples of 1 Hz
        # Check first value and stepsize.
        stepSize = expCfg.scannedParam[1] - expCfg.scannedParam[0]
        real_frequencies = False
        if (stepSize % 1):
            real_frequencies = True
        if (expCfg.scannedParam[0] % 1):
            real_frequencies = True
        if real_frequencies is True:
            print('Warning: \nRequested frequencies are not integer multiples '
                  'of the SG5506A resolution of 1 Hz. '
                  '\nRounded frequency values will be used.')
            intfreqs = [round(f) for f in expCfg.scannedParam]
            expCfg.scannedParam = np.array(intfreqs)
    #check step size
    if (expCfg.sequence in ['RabiSeq', 'T1seq', 'Ramseyseq']) or (expCfg.sequence == 'T2seq' and expCfg.numberOfPiPulses==1):
        stepSize = expCfg.scannedParam[1] - expCfg.scannedParam[0]
        if stepSize<t_min:
            print('Error: requested time step is ',stepSize,'ns, which is shorter than ',t_min,'ns. Please change N_OBEDvaks, or ',expCfg.scanStartName,' and ',expCfg.scanEndName,' to increase time step size.')
            sys.exit()
        # If requested step size is >t_min but not a multiple of t_min:
        if (stepSize%t_min):
            roundedStepSize = t_min*round(stepSize/t_min)
            expCfg.scannedParam[-1] = (expCfg.N_scanPts-1)*roundedStepSize + expCfg.scannedParam[0]
            print('Warning: requested time step is ',stepSize,'ns, which is not an integer multiple of ',t_min,'ns. Rounding step size to the nearest multiple of ',t_min,':\nStep size is now',roundedStepSize,'\n',expCfg.scanStartName,'= ',expCfg.scannedParam[0],' and \n',expCfg.scanEndName,'= ',expCfg.scannedParam[-1])
            expCfg.scannedParam = np.linspace(expCfg.scannedParam[0],expCfg.scannedParam[-1], expCfg.N_scanPts,endpoint= True)
    #check step-size of multiple pulse sequences
    if (expCfg.sequence == 'XY8seq') or (expCfg.sequence=='T2seq' and expCfg.numberOfPiPulses > 1):
        #Check if requested scan step is too short or not a multiple of 2*t_min:
        stepSize = expCfg.scannedParam[1] - expCfg.scannedParam[0]
        if stepSize<(2*t_min):
            print('Error: requested time step is ',stepSize,'ns, which is shorter than ', (2*t_min),'ns. Please change N_scanPts, or ',expCfg.scanStartName,' and ',expCfg.scanEndName,' to increase time step size.')
            sys.exit()
        # If requested step size is >2*t_min but not a multiple of t_min, round to nearest multiple of (2*t_min) and warn user:
        if (stepSize%(2*t_min)):
            roundedStepSize = (2*t_min)*round(stepSize/(2*t_min))
            expCfg.scannedParam[-1] =  (expCfg.N_scanPts-1)*roundedStepSize + expCfg.scannedParam[0]
            print('Warning: requested time step is ',stepSize,'ns, which is not an integer multiple of ',(2*t_min),'ns. Rounding step size to the nearest multiple of ',(2*t_min),':\n Step size is now ',roundedStepSize,'\n ',expCfg.scanStartName,'= ',expCfg.scannedParam[0],' and \n',expCfg.scanEndName,'= ',expCfg.scannedParam[-1])
            expCfg.scannedParam = np.linspace(expCfg.scannedParam[0],expCfg.scannedParam[-1], expCfg.N_scanPts,endpoint= True)

    # Scan-start (minimum delay duration) checks:
    if (expCfg.sequence in ['RabiSeq', 'correlSpecSeq', 'Ramseyseq']) or (expCfg.sequence == 'T2seq' and expCfg.numberOfPiPulses==1):
    # Check if requested start delay/pulse length is positive and a multiple of t_min:
        if expCfg.scannedParam[0]<0:
            print('Error: requested ',expCfg.scanStartName,' = ',expCfg.scannedParam[0],'is <0. ',expCfg.scanStartName,' must be >=0.')
            sys.exit()
        # if expCfg.scannedParam[0]%t_min:
        # 	print('Error: ',expCfg.scanStartName,' is set to ', expCfg.scannedParam[0],', which is not a multiple of ',t_min,'ns. Please set', expCfg.scanStartName,' to an integer multiple of ',t_min,'ns.')
        # 	sys.exit()
    if expCfg.sequence == 'T1seq':
        if expCfg.scannedParam[0] < (expCfg.t_readoutDelay + t_min * round((1 * us) / t_min)):
            print('Error: requested ', expCfg.scanStartName, ' is too short. Start delay must be >=',
                  (expCfg.t_readoutDelay + t_min * round((1 * us) / t_min)))
            sys.exit()

    #Check minimum delay for multi-pulse sequences:
    if (expCfg.sequence == 'XY8seq') or (expCfg.sequence=='T2seq' and expCfg.numberOfPiPulses > 1):
    # Check if requested delay is a multiple of 2*t_min:
        if expCfg.scannedParam[0]%(2*t_min):
            print('Error: ',expCfg.scanStartName,' is set to ', expCfg.scannedParam[0],', which is not a multiple of ',(2*t_min),'ns. Please set', expCfg.scanStartName,' to an integer multiple of ',(2*t_min),'ns.')
            sys.exit()

    #Check if requested start delay is shorter than 3*(5*t_min):  #not sure why this was here... MK 7/30/2025
    if expCfg.sequence in ['T2seq','XY8seq']:
        if expCfg.scannedParam[0]<3*(5*t_min):
            print('Error: requested ',expCfg.scanStartName,' of ',expCfg.scannedParam[0],'ns is too short. For this pulse sequence, ',expCfg.scanStartName,' must be set to at least',3*(5*t_min),'ns')
            sys.exit()

    #Check start delay and if num of PI pulses is integer
    if expCfg.sequence == 'T2seq':
        if (not isinstance(expCfg.numberOfPiPulses, int)) or (expCfg.numberOfPiPulses<1):
            print('Error: numberOfPiPulses must be a positive integer!')
            sys.exit()
        if expCfg.numberOfPiPulses == 1:
            if expCfg.scannedParam[0]<(2*expCfg.IQpadding + (3/4)*expCfg.t_pi + (5*t_min)):
                # Check if start delay is too short to allow for PB timing resolution:
                print('Error: ',expCfg.scanStartName,' too short. For your pi_pulse length, ',expCfg.scanStartName,' must be at least', (2*expCfg.IQpadding + (3/4)*expCfg.t_pi + (5*t_min)),'ns.')
                sys.exit()
        else: #number of pi pulses>1
            if expCfg.scannedParam[0]<(2*(2*expCfg.IQpadding + (3/4)*expCfg.t_pi + (5*t_min))):
                print('Error: ',expCfg.scanStartName,' too short. For your pi_pulse length, ',expCfg.scanStartName,' must be at least', (2*(2*expCfg.IQpadding + (3/4)*expCfg.t_pi + (5*t_min))),'ns.')
                sys.exit()
    if expCfg.sequence == 'XY8seq':
        if expCfg.scannedParam[0]<(2*(2*expCfg.IQpadding + (3/4)*expCfg.t_pi + (5*t_min))):
            print('Error: ',expCfg.scanStartName,' too short. For your pi_pulse length, ',expCfg.scanStartName,' must be at least', (2*(2*expCfg.IQpadding + (3/4)*expCfg.t_pi + (5*t_min))),'ns.')
            sys.exit()

    #Check delay for pulse overlaps..
    if (expCfg.sequence in ['Ramseyseq']):
        if expCfg.scannedParam[0]<expCfg.t_piby2:
            print('Error: requested ',expCfg.scanStartName,' of ',expCfg.scannedParam[0],'ns is too short. For this pulse sequence, ',expCfg.scanStartName,' must be set to at least',expCfg.t_piby2,'ns')
            sys.exit()
        # Check if start delay is too short to allow for PB timing resolution:
        if expCfg.scannedParam[0] <  expCfg.t_piby2: #(2 * expCfg.IQpadding + (3 / 4) * expCfg.t_pi + (5 * t_min)):
            print('Error: ', expCfg.scanStartName, ' too short. For your pi_pulse length, ', expCfg.scanStartName,
                  ' must be at least', expCfg.t_piby2)#(2 * expCfg.IQpadding + (3 / 4) * expCfg.t_pi + (5 * t_min)), 'ns.')
            sys.exit()

    # Free precession time checks. The spacing between the rising edge of a pi or pi/2 pulse and the rising edge of the subsequent pi
    # or pi/2 pulse in the T2, XY8 and correlation spectroscopy sequences has to be an integer multiple of t_min. The user-input
    # free precession time is defined as the time between the center of subsequent pulses. Hence, for a given pi-pulse length,
    # we check that the user has selected a starting free precession time which produces an edge-to-edge time that is a multiple of t_min.
    # If not, we shift the free precession time vector by t_min/2 and warn the user.

    if (expCfg.sequence=='Ramseyseq'):
        if (expCfg.scannedParam[0]-(expCfg.t_piby2/2))%t_min:
            expCfg.scannedParam = [x+(t_min/2) for x in expCfg.scannedParam]
            expCfg.scannedParam = np.asarray(expCfg.scannedParam)
            print('Warning: Each element of the scanned time vector has been shifted by ',t_min/2,'ns so that the rising-edge-to-rising-edge spacing between microwave pulses is a multiple of ',t_min,'ns.\
\nDetails: The spacing between the rising edge of a pi or pi/2 pulse and the rising edge of the subsequent pi or pi/2 pulse \
has to be an integer multiple of ',t_min,'ns. The user-input free-precession time is defined as the time between the center of subsequent pulses.\
Your pi/2 pulse length,',expCfg.t_piby2,'ns, produces an edge-to-edge time of', (expCfg.scannedParam[0]-(expCfg.t_piby2/2)),'ns (at the start of the scan), which is not a multiple of ',t_min,'ns.\
Hence, we shift the times by ',t_min/2,'ns.')
    if (expCfg.sequence=='T2seq' and expCfg.numberOfPiPulses == 1):
        if (expCfg.scannedParam[0]-(expCfg.t_pi/4))%t_min:
            expCfg.scannedParam = [x+(t_min/2) for x in expCfg.scannedParam]
            expCfg.scannedParam = np.asarray(expCfg.scannedParam)
            print('Warning: Each element of the scanned time vector has been shifted by ',t_min/2,'ns so that the rising-edge-to-rising-edge spacing between microwave pulses is a multiple of ',t_min,'ns.\
\nDetails: The spacing between the rising edge of a pi or pi/2 pulse and the rising edge of the subsequent pi or pi/2 pulse in the T2 and XY8 sequences \
has to be an integer multiple of ',t_min,'ns. The user-input free-precession time is defined as the time between the center of subsequent pulses.\
Your pi pulse length,',expCfg.t_pi,'ns, produces an edge-to-edge time of', (expCfg.scannedParam[0]-(expCfg.t_pi/4)),'ns (at the start of the scan), which is not a multiple of ',t_min,'ns.\
Hence, we shift the times by ',t_min/2,'ns.')
    if (expCfg.sequence =='XY8seq') or (expCfg.sequence=='T2seq' and expCfg.numberOfPiPulses > 1):
        half_t_delay = expCfg.scannedParam[0]/2
        if (half_t_delay-(expCfg.t_pi/4))%t_min:
            expCfg.scannedParam = [x+(t_min/2) for x in expCfg.scannedParam]
            expCfg.scannedParam = np.asarray(expCfg.scannedParam)
            print('Warning: Each element of the scanned time vector has been shifted by ',t_min/2,'ns so that the rising-edge-to-rising-edge spacing between microwave pulses is a multiple of ',t_min,'ns.\
\nDetails: The spacing between the rising edge of a pi or pi/2 pulse and the rising edge of the subsequent pi or pi/2 pulse in the T2 and XY8 sequences \
has to be an integer multiple of ',t_min,'ns. The user-input free-precession time is defined as the time between the center of subsequent pulses.\
Your pi pulse length,',expCfg.t_pi,'ns, produces an edge-to-edge time of', (half_t_delay-(expCfg.t_pi/4)),'ns (at the start of the scan), which is not a multiple of ',t_min,'ns.\
Hence, we shift the times by ',t_min/2,'ns.')
    if expCfg.sequence == 'correlSpecSeq':
        half_t_delay = expCfg.tau0/2
        if (half_t_delay-(expCfg.t_pi/4))%t_min:
            expCfg.tau0 = expCfg.tau0 +(t_min/2)*ns
            print('Warning: tau0 has been shifted by ',t_min/2,'ns so that the rising-edge-to-rising-edge spacing between microwave pulses is a multiple of ',t_min,'ns. tau0 is now set to', expCfg.tau0,'\
\nDetails: The spacing between the rising edge of a pi or pi/2 pulse and the rising edge of the subsequent pi or pi/2 pulse in the XY8 sequence \
has to be an integer multiple of ',t_min,'ns. The user-input tau0 is defined as the time between the center of subsequent pi pulses in the XY8 sequence.\
For your pi pulse length,',expCfg.t_pi,'ns, your chose tau0 produces an edge-to-edge time of', half_t_delay-(expCfg.t_pi/4),'ns, which is not a multiple of ',t_min,'ns.\
Hence, we shift the tau0 by ',t_min/2,'ns.')

#This function defines the contrast mode
def calculateContrast(contrastMode,signal,background):
# Calculates contrast based on the user's chosen contrast mode (configured in the experiment config file e.g. ESRconfig, Rabiconfig, etc)
    if contrastMode =='ratio_SignalOverReference':
        contrast = signal/background
    elif contrastMode =='ratio_DifferenceOverSum':
        contrast = (signal-background)/(signal+background)
    elif contrastMode == 'signalOnly':
        contrast = signal
    else:
        print('Error: Unrecognised contrast mode. Valid contrast modes are: \'ratio_SignalOverReference\',\'ratio_DifferenceOverSum\' or \'signalOnly\'. Please edit contrastMode variable in config script to match a valid contrast mode.')
        sys.exit()
    return contrast

#This function sets up the MWs
def initializeMW(mixer, siggen, output_power):
    # Initialize rf
    # mixer.set_lo_out(1) #enables lo out
    mixer.set_lo_out(0)  # diables lo out
    siggen.init_device(0)  # default power up state
    siggen.set_channel_standby(sg.CH2, sg.CHANNEL_ACTIVE)
    siggen.set_channel_standby(sg.CH1, sg.CHANNEL_STANDBY)
    siggen.enable_power_output(sg.CH2, sg.POWER_OUTPUT_ENABLED)
    siggen.set_alc_mode(sg.CH2, sg.ALC_ENABLED)

    RF_amp_gain = 46 #the RF amplifier (mini circuits ZHL-15W-422-S+) has 46 dB of gain!
    if output_power>36:
        output_power=36
        print("Requested output power was lowered to 36 dbm. Don't kill my amplifier...or your device :). If you know what you are doing, you can go up to 46... but you have to change the siggen_power...")
    else:
        pass
    input_power = output_power - RF_amp_gain #power that should be going into the RF amplifier!

    #this is a backup check, the limit above should prevent it from getting that high...
    if input_power > 7:
        print('input power into RF amp is too high! Max 7 dbm. Reducing to 7 dbm')
        input_power = 7

    #divide the input power over the siggen and the mixer attenuators
    siggen_power = -10  # in dbm
    siggen.set_power_level(sg.CH2, siggen_power)  # set output power of the siggen to RF_amp_power --- we will further attenuate in the mixer
    mixer.set_rf_amplifier(0)  # disables mixer's RF amplifier

    attenuation_total = siggen_power - input_power            #note attenuation is defined to be positive
    print('Attenuation total: ',attenuation_total)
    if attenuation_total < 3:
        attenuation1 = attenuation_total
        attenuation2 = 0
        attenuation3 = 0

    else:
        attenuation1 = round(attenuation_total/3)
        attenuation2 = round(attenuation_total/3)
        attenuation3 = attenuation_total - attenuation2 - attenuation1
    print(attenuation1,attenuation2,attenuation3)

    print('RF power before amplifier is:', -(attenuation_total-siggen_power), ' dBm', 'and with a gain of 46 dBm the delivered power is: ', output_power, 'dBm')

    #set the attenuators to control output power
    mixer.set_rf_attenuation(1, attenuation1)
    mixer.set_rf_attenuation(2, attenuation2)
    mixer.set_rf_attenuation(3, attenuation3)

#This function creates an instance of OBED
def OBED(expCfg):

    class OptBayesExptTime(OptBayesExpt):

        def __init__(self, coil_model, sets, params, cons,
                    **kwargs):
            OptBayesExpt.__init__(self, coil_model, sets, params,
                                cons, **kwargs)
        def enforce_parameter_constraints(self):
            if expCfg.sequence in ['T2seq']:
                changes = False
                for param in [self.parameters[0], self.parameters[3]]:
                    # find the violators
                    bad_ones = np.argwhere(param < 0).flatten()
                    if len(bad_ones) > 0:
                        print('bad ones in obed...')
                        changes = True
                        for violator in bad_ones:
                            # effective death penalty.  Next resample will remove
                            self.particle_weights[violator] = 0
            
                if changes is True:
                    # rescale the particle weights
                    self.particle_weights = self.particle_weights \
                                            / np.sum(self.particle_weights)
            else:
                pass
        def cost_estimate(self):
            """
            Estimate the cost of measurements, depending on settings

            The denominator of the *utility* function allows measurement
            resources (e.g. setup time + data collection time) to be entered
            into the utility calculation.

            Returns:
                :obj:`float`, otherwise an :obj:`ndarray` describing how
                    measurement variance depends on settings.
            """
            NA = expCfg.N_samples*2 #total number of averages...
            if expCfg.sequence in ['T2seq']:
                cost = (2*tvals / 1e6 + 0.006)*NA + 320  # in ms - constant is overhead 3.3 us (init) + 0.6 us (readout) + 1 us (uWtolaser) + .2 us (uW)
            else:
                cost = (tvals / 1e6 + 0.006)*NA + 320
            last_setting = self.last_setting_index
            cost[last_setting] -= 220  # if we do reprogram the PB it takes less time...
            return cost

    class OptBayesExptTimeNuisance(OptBayesExptNuisanceParameter):

        def __init__(self, coil_model, sets, params, cons, nuisance_parameter_index,
                        **kwargs):
            OptBayesExptNuisanceParameter.__init__(self, coil_model, sets, params,
                                    cons,nuisance_parameter_index, **kwargs)

        def enforce_parameter_constraints(self):
            if expCfg.sequence in ['T2seq']:
                changes = False
                for param in [self.parameters[0], self.parameters[3]]:
                    # find the violators
                    bad_ones = np.argwhere(param < 0).flatten()
                    if len(bad_ones) > 0:
                        print('bad ones in obed...')
                        changes = True
                        for violator in bad_ones:
                            # effective death penalty.  Next resample will remove
                            self.particle_weights[violator] = 0
            
                if changes is True:
                    # rescale the particle weights
                    self.particle_weights = self.particle_weights \
                                            / np.sum(self.particle_weights)
            else:
                pass
        def cost_estimate(self):
            """
            Estimate the cost of measurements, depending on settings

            The denominator of the *utility* function allows measurement
            resources (e.g. setup time + data collection time) to be entered
            into the utility calculation.

            Returns:
                :obj:`float`, otherwise an :obj:`ndarray` describing how
                    measurement variance depends on settings.
            """
            NA = expCfg.N_samples*2 #total number of averages...
            if expCfg.sequence in ['T2seq']:
                cost = (2*tvals / 1e6 + 0.006)*NA + 320  # in ms - constant is overhead 3.3 us (init) + 0.6 us (readout) + 1 us (uWtolaser) + .2 us (uW)
            else:
                cost = (tvals / 1e6 + 0.006)*NA + 320
            last_setting = self.last_setting_index
            cost[last_setting] -= 220  # if we do reprogram the PB it takes less time...
            return cost
    n_samples = 5000 #number of samples of the distribution

    if expCfg.sequence in ['ESRseq', 'ESRpulsedseq', 'ESRpulsedrepsseq'] and expCfg.n_peaks == 1:

        dx0_mean, dx0_sigma = (expCfg.f_guess_min, expCfg.f_guess_max)  # user will give "best guess"
        dx0_samples = rng.uniform(dx0_mean, dx0_sigma, n_samples)  # normal distribution of d

        a_min, a_max = (-0.04, -0.01)
        a_samples = rng.uniform(a_min, a_max, n_samples)  # uniform distribution of amplitude...

        b_min, b_max = (1, 0.0025)
        b_samples = rng.normal(b_min, b_max, n_samples)  # distribution of background....

        gamma_min, gamma_max = (0.005e9, 0.003e9)
        gamma_samples = rng.normal(gamma_min, gamma_max, n_samples)  # distribution of linewidth....

        constants = ()
        xvals = expCfg.scannedParam  # pulls scanned parameter list from configuration file - this defines available settings
        settings = (xvals, )  # expects tuples
        sigma = np.zeros(expCfg.N_scanPts)  # this will hold the error of resonant frequency...
        fdata = np.zeros(expCfg.N_scanPts) # this will hold resonant frequency

        if expCfg.noiseunknown:
            def my_model_function(sets, pars, cons):
                x, = sets
                dx0, a, gamma, b, noise_samples = pars
                return a*gamma**2/ ((dx0 - x) ** 2 + gamma ** 2) + b

            noise_samples = rng.exponential(expCfg.noisebeta, n_samples)
            parameters = (dx0_samples, a_samples, gamma_samples, b_samples, noise_samples)
            obed = OptBayesExptNoiseParameter(my_model_function, settings, parameters, constants, scale=False, noise_parameter_index=[4])
        else:
            def my_model_function(sets, pars, cons):
                x, = sets
                dx0, a, gamma, b = pars
                return a*gamma**2/ ((dx0 - x) ** 2 + gamma ** 2) + b
            parameters = (dx0_samples, a_samples, gamma_samples, b_samples)
            # obed = OptBayesExpt(my_model_function, settings, parameters, constants, scale=False, utility_method= 'variance_approx' )
            return OptBayesExpt(my_model_function, settings, parameters, constants, scale=False)

    elif expCfg.sequence in ['ESRseq', 'ESRpulsedseq', 'ESRpulsedrepsseq'] and expCfg.n_peaks == 2:

        dx0_min, dx0_max = (expCfg.f_guess_min-expCfg.f_center, expCfg.f_guess_max-expCfg.f_center)  # user will give "best guess"
        dx01_samples = rng.uniform(dx0_min[0], dx0_max[0], n_samples)
        dx02_samples = rng.uniform(dx0_min[1], dx0_max[1], n_samples)

        a_min, a_max = (-5e-5, -4e-4)
        a1_samples = rng.uniform(a_min, a_max, n_samples)  # uniform distribution of amplitude...
        a2_samples = rng.uniform(a_min, a_max, n_samples)

        b_mean, b_sigma = (0.995, 1.005)
        b_samples = rng.uniform(b_mean, b_sigma, n_samples)  # uniform distribution of background....

        gamma_mean, gamma_sigma = (0.001e9, 0.010e9)
        gamma1_samples = rng.uniform(gamma_mean, gamma_sigma, n_samples)  # uniform distribution of linewidth....
        gamma2_samples = rng.uniform(gamma_mean, gamma_sigma, n_samples)

        constants = ()
        xvals = expCfg.scannedParam  # pulls scanned parameter list from configuration file - this defines available settings
        settings = (xvals,)  # expects tuples
        sigma1 = np.zeros(expCfg.N_scanPts)  # this will hold the error of scanned parameter...
        sigma2 = np.zeros(expCfg.N_scanPts)
        f1data = np.zeros(expCfg.N_scanPts)
        f2data = np.zeros(expCfg.N_scanPts)

        if expCfg.noiseunknown:
            def my_model_function(sets, pars, cons):
                x, = sets
                dx01, dx02, a1, a2, gamma1, gamma2, b = pars
                return a1 * gamma1 / (((dx01 + expCfg.f_center) - x) ** 2 + gamma1 ** 2) + a2 * gamma2 / (
                            ((dx02 + expCfg.fcenter) - x) ** 2 + gamma2 ** 2) + b

            noise_samples = rng.exponential(expCfg.noisebeta, n_samples)
            parameters = (dx01_samples, dx02_samples, a1_samples, a2_samples, gamma1_samples, gamma2_samples, b_samples, noise_samples)
            obed = OptBayesExptNoiseParameter(my_model_function, settings, parameters, constants, scale=False, noise_parameter_index=-1)
        else:
            def my_model_function(sets, pars, cons):
                x, = sets
                dx01, dx02, a1, a2, gamma1, gamma2, b, noise = pars
                return a1 * gamma1 / (((dx01 + expCfg.f_center) - x) ** 2 + gamma1 ** 2) + a2 * gamma2 / (
                            ((dx02 + expCfg.fcenter) - x) ** 2 + gamma2 ** 2) + b
            parameters =  (dx01_samples, dx02_samples, a1_samples, a2_samples, gamma1_samples, gamma2_samples, b_samples)
            obed = OptBayesExpt(my_model_function, settings, parameters, constants, scale=False)

    elif expCfg.sequence in ['ESRseq', 'ESRpulsedseq', 'ESRpulsedrepsseq'] and expCfg.n_peaks == 4:

        dx0_min, dx0_max = (expCfg.f_guess_min-expCfg.f_center, expCfg.f_guess_max-expCfg.f_center)  # user will give "best guess"
        dx01_samples = rng.uniform(dx0_min[0], dx0_max[0], n_samples)
        dx02_samples = rng.uniform(dx0_min[1], dx0_max[1], n_samples)
        dx03_samples = rng.uniform(dx0_min[2], dx0_max[2], n_samples)
        dx04_samples = rng.uniform(dx0_min[3], dx0_max[3], n_samples)

        a_min, a_max = (-0.015, -0.005)
        a1_samples = rng.uniform(a_min, a_max, n_samples)  # uniform distribution of amplitude...
        a4_samples = rng.uniform(a_min, a_max, n_samples)

        a_min, a_max = (-0.045, -0.015)
        a2_samples = rng.uniform(a_min, a_max, n_samples)
        a3_samples = rng.uniform(a_min, a_max, n_samples)


        b_min, b_max = (1, 0.001)
        b_samples = rng.normal(b_min, b_max, n_samples)  # distribution of background....

        gamma_min, gamma_max = (0.005e9, 0.003e9)
        gamma1_samples = rng.normal(gamma_min, gamma_max, n_samples)  # distribution of linewidth....
        gamma2_samples = gamma1_samples
        gamma3_samples = gamma1_samples
        gamma4_samples = gamma1_samples


        constants = ()
        xvals = expCfg.scannedParam  # pulls scanned parameter list from configuration file - this defines available settings
        settings = (xvals,)  # expects tuples
        sigma1 = np.zeros(expCfg.N_scanPts)  # this will hold the error of scanned parameter...
        sigma2 = np.zeros(expCfg.N_scanPts)
        sigma3 = np.zeros(expCfg.N_scanPts)  # this will hold the error of scanned parameter...
        sigma4 = np.zeros(expCfg.N_scanPts)
        f1data = np.zeros(expCfg.N_scanPts)
        f2data = np.zeros(expCfg.N_scanPts)
        f3data = np.zeros(expCfg.N_scanPts)
        f4data = np.zeros(expCfg.N_scanPts)


        if expCfg.noiseunknown:
            def my_model_function(sets, pars, cons):
                x, = sets
                dx01, dx02, dx03, dx04, a1, a2, a3, a4, gamma1, gamma2, gamma3, gamma4, b, noise = pars
                return a1 * gamma1**2 / (((dx01 + expCfg.f_center) - x) ** 2 + gamma1 ** 2) + a2 * gamma2**2 / (
                            ((dx02 + expCfg.f_center) - x) ** 2 + gamma2 ** 2) + a3 * gamma3**2 / (
                            ((dx03 + expCfg.f_center) - x) ** 2 + gamma3 ** 2) + a4 * gamma4**2 / (
                            ((dx04 + expCfg.f_center) - x) ** 2 + gamma4 ** 2) + b

            noise_samples = rng.exponential(expCfg.noisebeta, n_samples)
            parameters = (dx01_samples, dx02_samples, dx03_samples, dx04_samples, a1_samples, a2_samples, a3_samples, a4_samples, gamma1_samples, gamma2_samples, gamma3_samples, gamma4_samples, b_samples, noise_samples)
            obed = OptBayesExptNoiseParameter(my_model_function, settings, parameters, constants, scale=False, noise_parameter_index=[])
        else:
            def my_model_function(sets, pars, cons):
                x, = sets
                dx01, dx02, dx03, dx04, a1, a2, a3, a4, gamma1, gamma2, gamma3, gamma4, b = pars
                return a1 * gamma1 ** 2 / (((dx01 + expCfg.f_center) - x) ** 2 + gamma1 ** 2) + a2 * gamma2 ** 2 / (
                        ((dx02 + expCfg.f_center) - x) ** 2 + gamma2 ** 2) + a3 * gamma3 ** 2 / (
                        ((dx03 + expCfg.f_center) - x) ** 2 + gamma3 ** 2) + a4 * gamma4 ** 2 / (
                        ((dx04 + expCfg.f_center) - x) ** 2 + gamma4 ** 2) + b

            parameters = (dx01_samples, dx02_samples, dx03_samples, dx04_samples, a1_samples, a2_samples, a3_samples, a4_samples, gamma1_samples, gamma2_samples, gamma3_samples, gamma4_samples, b_samples)
            #obed = OptBayesExpt(my_model_function, settings, parameters, constants, scale=False, utility_method= 'variance_approx')
            obed = OptBayesExptNuisanceParameter(my_model_function, settings, parameters, constants, nuisance_parameter_index=[4,5,6,7,8,9,10,11,12], scale=False)

    elif expCfg.sequence == 'RabiSeq':

        f_Rabi_mean, f_Rabi_sigma = (expCfg.f_Rabi_guess*1e-9, expCfg.f_Rabi_guess_sigma*1e-9) #covert to per ns...
        f_Rabi_samples = rng.uniform(f_Rabi_mean,f_Rabi_sigma, n_samples)

        T2star_low, T2star_high = (expCfg.T2star_guess_low, expCfg.T2star_guess_high)
        T2star_samples = rng.uniform(T2star_low,T2star_high, n_samples)

        a_min, a_max = (0.02, 0.1)
        a_samples = rng.uniform(a_min, a_max, n_samples)

        b_mean, b_sigma = (1, 0.01)
        b_samples = rng.normal(b_mean, b_sigma, n_samples)

        constants = ()
        tvals = expCfg.scannedParam
        settings = (tvals,)

        # T2star_data = np.zeros(expCfg.N_scanPts)
        # T2star_sigma_data = np.zeros(expCfg.N_scanPts)
        # f_Rabi_data = np.zeros(expCfg.N_scanPts)
        # f_Rabi_sigma_data = np.zeros(expCfg.N_scanPts)

        if expCfg.noiseunknown:
            def my_model_function(sets, pars, cons):
                t, = sets
                f_Rabi, T2star, a, b, noise = pars
                return a * np.cos(2 * np.pi * f_Rabi * t) * np.exp(-t / T2star) + b

            noise_samples = rng.exponential(expCfg.noisebeta, n_samples)
            parameters = (f_Rabi_samples, T2star_samples, a_samples, b_samples, noise_samples)
            obed = OptBayesExptNoiseParameter(my_model_function, settings, parameters, constants, scale=False, noise_parameter_index=-1)
        else:
            def my_model_function(sets, pars, cons):
                t, = sets
                f_Rabi, T2star, a, b = pars
                return a * np.cos(2 * np.pi * f_Rabi * t) * np.exp(-t / T2star) + b

            parameters = (f_Rabi_samples, T2star_samples, a_samples, b_samples)
            # obed = OptBayesExptTimeNuisance(my_model_function, settings, parameters, constants, nuisance_parameter_index=[1,2,3], scale=False)
            obed = OptBayesExpt(my_model_function, settings, parameters, constants, scale=False,  utility_method='variance_approx')

        return obed

    elif expCfg.sequence == 'Ramseyseq':

        f_low, f_high = (expCfg.f_guess_low*1e-9, expCfg.f_guess_high*1e-9) #covert to per ns...
        f_Rabi_samples = rng.uniform(f_low,f_high, n_samples)

        T2star_low, T2star_high = (expCfg.T2star_guess_low, expCfg.T2star_guess_high)
        T2star_samples = rng.uniform(T2star_low,T2star_high, n_samples)

        a_min, a_max = (-0.005, -0.001)
        a_samples = rng.uniform(a_min, a_max, n_samples)

        b_mean, b_sigma = (0, 0.00075)
        b_samples = rng.normal(b_mean, b_sigma, n_samples)

        constants = ()
        tvals = expCfg.scannedParam
        settings = (tvals,)

        T2star_data = np.zeros(expCfg.N_scanPts)
        T2star_sigma_data = np.zeros(expCfg.N_scanPts)
        f_Rabi_data = np.zeros(expCfg.N_scanPts)
        f_Rabi_sigma_data = np.zeros(expCfg.N_scanPts)


        if expCfg.noiseunknown:
            def my_model_function(sets, pars, cons):
                t, = sets
                f_1, f_2, f_3, a1, a2, a3, T2star, b = pars
                return (a1 * np.cos(2 * np.pi * f_1 * t) + a2 * np.cos(2 * np.pi * f_2 * t) + a3 * np.cos(2 * np.pi * f_3 * t)) * np.exp(
                    -t / np.round(T2star)) + b

            noise_samples = rng.exponential(expCfg.noisebeta, n_samples)
            parameters = (f_Rabi_samples, T2star_samples, a_samples, b_samples, noise_samples)
            obed = OptBayesExptNoiseParameter(my_model_function, settings, parameters, constants, scale=False, noise_parameter_index=-1)
        else:
            def my_model_function(sets, pars, cons):
                t, = sets
                f, a1, a2, a3, T2star, b = pars
                return (a1 * np.cos(2 * np.pi * f * t) + a2 * np.cos(2 * np.pi * (f + 0.00216) * t) + a3 * np.cos(2 * np.pi * (f-0.00216) * t)) * np.exp(
                    -t / T2star) + b

            parameters = (f_Rabi_samples, a_samples, a_samples , a_samples, T2star_samples,  b_samples)

            # if xrun in [0,1,2,3,4]:
            # 	obed = OptBayesExptNuisanceParameter(my_model_function, settings, parameters, constants, nuisance_parameter_index=[1,2,3,4,5], scale=False)
            # if xrun in [5,6,7,8,9]:
            # 	obed = OptBayesExptTimeNuisance(my_model_function, settings, parameters, constants, nuisance_parameter_index=[1,2,3,4,5], scale=False)
            # if xrun in [10,11,12,13,14]:
            # 	obed = OptBayesExptNuisanceParameter(my_model_function, settings, parameters, constants, nuisance_parameter_index=[0,1,2,3,5], scale=False)
            # if xrun in [15,16,17,18,19]:
            # 	obed = OptBayesExptTimeNuisance(my_model_function, settings, parameters, constants, nuisance_parameter_index=[0,1,2,3,5], scale=False)

            # if xrun in [0]:
            # 	# randomselect = True
            # 	obed = OptBayesExpt(my_model_function, settings, parameters, constants, scale=False, utility_method='variance_approx')
            # if xrun in [1]:
            # 	# randomselect = False
            # 	obed = OptBayesExptTimeNuisance(my_model_function, settings, parameters, constants, scale=False, utility_method='variance_approx',nuisance_parameter_index=[0,1,2,3,5])
        obed = OptBayesExptNuisanceParameter(my_model_function, settings, parameters, constants, scale=False,
                                        utility_method='variance_approx', nuisance_parameter_index=[0, 1, 2, 3, 5])
        return obed
    elif expCfg.sequence == 'T1seq':

        T1_low, T1_high = (expCfg.T1_guess_low, expCfg.T1_guess_high)
        T1_samples = rng.uniform(T1_low, T1_high, n_samples)

        a_low, a_high = (0.0075, 0.03)
        a_samples = rng.uniform(a_low, a_high, n_samples)

        b_mean, b_sigma = (0, 0.00025)
        b_samples = rng.normal(b_mean, b_sigma, n_samples)

        constants = ()
        tvals = expCfg.scannedParam
        settings = (tvals,)

        T1_data = np.zeros(expCfg.N_scanPts)
        T1_sigma_data = np.zeros(expCfg.N_scanPts)


        if expCfg.noiseunknown:
            def my_model_function(sets, pars, cons):
                t, = sets
                T1, a, b, noise = pars
                return a * np.exp(-t / T1) + b

            noise_samples = rng.exponential(expCfg.noisebeta, n_samples)
            parameters = (T1_samples, a_samples, b_samples, noise_samples)
            obed = OptBayesExptNoiseParameter(my_model_function, settings, parameters, constants, scale=False, noise_parameter_index=-1)
        else:
            def my_model_function(sets, pars, cons):
                t, = sets
                T1, a, b = pars
                return a * np.exp(-t / T1) + b

            parameters = (T1_samples, a_samples, b_samples)

            if xrun in [0,1,2,3,4]:
                randomselect = True
                obed = OptBayesExpt(my_model_function, settings, parameters, constants, scale=False, utility_method= 'variance_approx')

            if xrun in [5,6,7,8,9]:
                randomselect = False
                obed = OptBayesExpt(my_model_function, settings, parameters, constants, scale=False, utility_method= 'variance_approx')

            if xrun in [10,11,12,13,14]:
                randomselect = False
                obed = OptBayesExptTimeNuisance(my_model_function, settings, parameters, constants, scale=False, nuisance_parameter_index=[1,2])

    elif expCfg.sequence == 'T2seq':
        def osc(t, Trev, Tdec, n):
            return sum(np.exp(-((2 * t - j * Trev) / Tdec) ** 2) for j in range(n))

        T2_mean, T2_sigma = (expCfg.T2_guess, expCfg.T2_guess_sigma)
        T2_samples = rng.uniform(T2_mean,T2_sigma, n_samples)

        a_mean, a_sigma = (0.0075, 0.03)
        a_samples = rng.uniform(a_mean, a_sigma, n_samples)

        b_mean, b_sigma = (0, 0.0005)
        b_samples = rng.normal(b_mean, b_sigma, n_samples)  # gaussian distribution of background....

        p_min, p_max = (0.5,3.0)
        p_samples = rng.uniform(p_min, p_max, n_samples)

        Trev_min, Trev_max = (29000,33000)
        Trev_samples = rng.uniform(Trev_min, Trev_max, n_samples)

        Tdec_min, Tdec_max = (4000, 8000)
        Tdec_samples = rng.uniform(Tdec_min, Tdec_max, n_samples)

        constants = ()
        tvals = expCfg.scannedParam
        tvals = np.asarray(tvals)
        settings = (tvals,)

        T2_data = np.zeros(expCfg.N_scanPts)
        T2_sigma_data = np.zeros(expCfg.N_scanPts)
        p_data = np.zeros(expCfg.N_scanPts)
        p_sigma_data = np.zeros(expCfg.N_scanPts)


        if expCfg.short:

            if expCfg.noiseunknown:
                def my_model_function(sets, pars, cons):
                    t, = sets
                    T2, a, b, p, noise = pars
                    return a * np.exp(-np.power((2 * t / T2), p))  + b

                noise_samples = rng.exponential(expCfg.noisebeta, n_samples)
                parameters = (T2_samples, a_samples, b_samples, p_samples, noise_samples)
                obed = OptBayesExptNoiseParameter(my_model_function, settings, parameters, constants, scale=False, noise_parameter_index=-1)
            else:
                def my_model_function(sets, pars, cons):
                    t, = sets
                    T2, a, b, p  = pars

                    return a * np.exp(-np.power((2.0 * t / T2), p)) + b

                parameters = (T2_samples, a_samples, b_samples, p_samples)
                # obed = OptBayesExptTime(my_model_function, settings, parameters, constants, scale=False, utility_method= 'variance_approx')
                obed = OptBayesExpt(my_model_function, settings, parameters, constants,scale=False, utility_method= 'variance_approx')

        else:
            if expCfg.noiseunknown:
                def my_model_function(sets, pars, cons):
                    t, = sets
                    T2, a, b, p, Trev, Tdec, noise = pars
                    return a * np.exp(-np.power((2 * t / T2), p)) * osc(t, Trev, Tdec, 20) + b

                noise_samples = rng.exponential(expCfg.noisebeta, n_samples)
                parameters = (T2_samples, a_samples, b_samples, p_samples, Trev_samples, Tdec_samples, noise_samples)
                obed = OptBayesExptNoiseParameter(my_model_function, settings, parameters, constants, scale=False, noise_parameter_index=-1)
            else:
                def my_model_function(sets, pars, cons):
                    t, = sets
                    T2, a, b, p, Trev, Tdec = pars
                    return a * np.exp(-np.power((2 * t / T2) , np.abs(p))) * osc(t, Trev, Tdec, 50) + b

                parameters = (T2_samples, a_samples, b_samples, p_samples, Trev_samples, Tdec_samples)
                # obed = OptBayesExptTimeNuisance(my_model_function, settings, parameters, constants, scale=False, nuisance_parameter_index=[])

                randomselect = False

                if xrun in [0,1,2,3,4]:
                    randomselect = True
                    obed = OptBayesExpt(my_model_function, settings, parameters, constants, scale=False,  utility_method='variance_approx')
                if xrun in [5,6,7,8,9]:
                    obed = OptBayesExpt(my_model_function, settings, parameters, constants, scale=False, utility_method='variance_approx')
                if xrun in [10,11,12,13,14]:
                    obed = OptBayesExptNuisanceParameter(my_model_function, settings, parameters, constants, scale=False, nuisance_parameter_index=[1,2,4,5])
                if xrun in [15,16,17,18,19]:
                    obed = OptBayesExptTimeNuisance(my_model_function, settings, parameters, constants, scale=False, nuisance_parameter_index=[1,2,4,5])

    else:
        raise Exception('no OBED model available')	

            #define stuffs  --- maybe eventually move this out into another file..

# This function runs the experiment with input parameters configured by the user in the experiment config file (e.g. ESRconfig, Rabiconfig, etc) and plots and saves the data.
def runExperiment(expConfigFile):
    try:
        expCfg = import_module(expConfigFile) #get sequence parameters fromt the configuration file
        sequenceArgs = expCfg.updateSequenceArgs()  #returns pulse sequence arguments pulled from config file
       
        #Error checking...
        validateUserInput(expCfg)

        #Check if save directory exists, and, if not, creates a "Saved Data" folder in the current directory, where all data will be saved.
        if not (isdir(expCfg.savePath)):
            makedirs(expCfg.savePath)
            print('Warning: Save directory did not exist, creating folder named Saved_Data in the working directory. Data will be saved to this directory.')

        #Prep DAQ to control FSM for either just setting to a specific location or correcting for drift....
        write_task_FSM = nidaqmx.Task()
        write_task_FSM.ao_channels.add_ao_voltage_chan("Dev1/ao0") #write to channel 0
        write_task_FSM.ao_channels.add_ao_voltage_chan("Dev1/ao1") #write to channel 1
        write_task_FSM.start()
        write_task_FSM.write([expCfg.x_pos, expCfg.y_pos],auto_start=True)  #set the FSM voltages
        
        # set postion and/or correct for drift
        # if expCfg.driftCorrect:
        #     x_current, y_current, z_current = Drift.fixDrift(expCfg.x_pos, expCfg.y_pos, expCfg.z_pos, expCfg.deltaX, expCfg.deltaY, expCfg.deltaZ, expCfg.xSteps, expCfg.ySteps, expCfg.zSteps, expCfg.driftavgtime)

        #initialize MW
        siggen = sg.SC5506A()
        mixer = mxr.SC5413A()
        initializeMW(mixer=mixer, siggen=siggen, requestedmicrowavepower=expCfg.microwavePower)

        #set inital frequency..
        if expCfg.sequence not in ['ESRseq', 'ESRpulsedseq']: #for all other sequences that are *not* CW or pulsed ODMR, the MW frequency will be constant
            siggen.set_frequency(sg.CH2, expCfg.microwaveFrequency)
            mixer.set_frequency(expCfg.microwaveFrequency) #this will change the filters on the mixers such that they are optimal for that frequency
            seqArgList = [expCfg.scannedParam[-1]] #here just creating a placeholder - the scanned parameter (delay) will be replaced...
            seqArgList.extend(sequenceArgs)

        else:
            siggen.set_frequency(sg.CH2, expCfg.scannedParam[0]) #for ODMR, the frequency is scanned. program the first frequency.
            mixer.set_frequency(expCfg.scannedParam[0]) #this will change the filters on the mixers such that they are optimal for that frequency
            seqArgList = sequenceArgs


        #setup PulseStreamer
        ps = PulseStreamer('169.254.8.2')
        sequence = ps.createSequence()
        channels, duration = pulsebuilder.makeSequence(expCfg.sequence, seqArgList) #generate pulse sequence
        for channel, pattern in channels.items(): #iterate over the channels
            channel = int(eval(channel)) #pulling the dict key and evaluating as labelled in connectionConfig
            sequence.setDigital(channel=channel, channel_sequence=pattern)
        #now stream it
        ps.stream(seq=sequence, n_runs=-1)  #repeat indefinitely!


        #plot pulse sequence if requested! It will generate based off of the first params
        if expCfg.plotPulseSequence:
            sequence.plot()

        #setup DAQ
        reader = Reader_DAQ(n_samples=expCfg.N_samples, sample_rate =(1/(duration*1e-9)) ) #sample_rate is just an estimate of the sampling frequency to prepare the buffers - convert the sequence duration (in ns) to frequency....

        #Initialize data arrays
        meanSignalCurrentRun = np.zeros(expCfg.N_scanPts)
        meanBackgroundCurrentRun = np.zeros(expCfg.N_scanPts)
        contrastCurrentRun = np.zeros(expCfg.N_scanPts)
        meanpdmrCurrentRun = np.zeros(expCfg.N_scanPts)
        x_data = np.zeros(expCfg.N_scanPts) #this will hold the scanned parameters that OBED chooses...
        time_array = np.zeros(expCfg.N_scanPts) #keep track of time at the end of each epoch

        #setup parameter arrays for storing means and std over time/iterations and setup how to save that data....
        if expCfg.sequence in ['RabiSeq', 'Ramseyseq']:
            f_Rabi_data = np.zeros(expCfg.N_scanPts)
            f_Rabi_sigma_data = np.zeros(expCfg.N_scanPts)
            T2star_data = np.zeros(expCfg.N_scanPts)
            T2star_sigma_data = np.zeros(expCfg.N_scanPts)
        elif expCfg.sequence == 'T2seq':
            T2_data = np.zeros(expCfg.N_scanPts)
            T2_sigma_data = np.zeros(expCfg.N_scanPts)
            p_data = np.zeros(expCfg.N_scanPts)
            p_sigma_data = np.zeros(expCfg.N_scanPts)
        elif expCfg.sequence == 'T1seq':
            T1_data = np.zeros(expCfg.N_scanPts)
            T1_sigma_data = np.zeros(expCfg.N_scanPts)
        elif expCfg.sequence in ['ESRseq', 'ESRpulsedseq', 'ESRpulsedrepsseq']:
            fdata = np.zeros(expCfg.N_scanPts)
            sigma = np.zeros(expCfg.N_scanPts)
            if expCfg.n_peaks >= 2:
                f1data = np.zeros(expCfg.N_scanPts)
                sigma1 = np.zeros(expCfg.N_scanPts)
                f2data = np.zeros(expCfg.N_scanPts)
                sigma2 = np.zeros(expCfg.N_scanPts)
            if expCfg.n_peaks == 4:
                f3data = np.zeros(expCfg.N_scanPts)
                sigma3 = np.zeros(expCfg.N_scanPts)
                f4data = np.zeros(expCfg.N_scanPts)
                sigma4 = np.zeros(expCfg.N_scanPts)
        
        def datasave():  # define how to save experiment files
            if expCfg.sequence in ['ESRseq', 'ESRpulsedseq', 'ESRpulsedrepsseq']:
                if expCfg.n_peaks == 1:
                    data = np.zeros([i_scanPoint, 5])
                    data[:, 0] = x_data[0:i_scanPoint]
                    data[:, 1] = meanSignalCurrentRun[0:i_scanPoint]
                    data[:, 2] = meanBackgroundCurrentRun[0:i_scanPoint]
                    data[:, 3] = fdata[0:i_scanPoint]
                    data[:, 4] = sigma[0:i_scanPoint]
                    dataFile = open(expCfg.dataFileName, 'w')
                    for line in data:
                        dataFile.write("%.0f\t%.8f\t%.8f\t%.0f\t%.0f\n" % tuple(line))
                elif expCfg.n_peaks == 2:
                    data = np.zeros([i_scanPoint + 1, 7])
                    data[:, 0] = x_data[0:i_scanPoint + 1]
                    data[:, 1] = meanSignalCurrentRun[0:i_scanPoint + 1]
                    data[:, 2] = meanBackgroundCurrentRun[0:i_scanPoint + 1]
                    data[:, 3] = f1data[0:i_scanPoint + 1]
                    data[:, 4] = sigma1[0:i_scanPoint + 1]
                    data[:, 5] = f2data[0:i_scanPoint + 1]
                    data[:, 6] = sigma2[0:i_scanPoint + 1]
                    dataFile = open(expCfg.dataFileName, 'w')
                    for line in data:
                        dataFile.write("%.0f\t%.8f\t%.8f\t%.0f\t%.0f\t%.0f\t%.0f\n" % tuple(line))
                elif expCfg.n_peaks == 4:
                    data = np.zeros([i_scanPoint, 11])
                    data[:, 0] = x_data[0:i_scanPoint]
                    data[:, 1] = meanSignalCurrentRun[0:i_scanPoint]
                    data[:, 2] = meanBackgroundCurrentRun[0:i_scanPoint]
                    data[:, 3] = f1data[0:i_scanPoint]
                    data[:, 4] = sigma1[0:i_scanPoint]
                    data[:, 5] = f2data[0:i_scanPoint]
                    data[:, 6] = sigma2[0:i_scanPoint]
                    data[:, 7] = f3data[0:i_scanPoint]
                    data[:, 8] = sigma3[0:i_scanPoint]
                    data[:, 9] = f4data[0:i_scanPoint]
                    data[:, 10] = sigma4[0:i_scanPoint]
                    dataFile = open(expCfg.dataFileName, 'w')
                    for line in data:
                        dataFile.write(
                            "%.0f\t%.8f\t%.8f\t%.0f\t%.0f\t%.0f\t%.0f\t%.0f\t%.0f\t%.0f\t%.0f\n" % tuple(line))
            elif expCfg.sequence == 'RabiSeq':
                data = np.zeros([i_scanPoint, 8])
                data[:, 0] = x_data[0:i_scanPoint]
                data[:, 1] = meanSignalCurrentRun[0:i_scanPoint]
                data[:, 2] = meanBackgroundCurrentRun[0:i_scanPoint]
                data[:, 3] = f_Rabi_data[0:i_scanPoint]
                data[:, 4] = f_Rabi_sigma_data[0:i_scanPoint]
                data[:, 5] = T2star_data[0:i_scanPoint]
                data[:, 6] = T2star_sigma_data[0:i_scanPoint]
                data[:, 7] = time_array[0:i_scanPoint]
                dataFile = open(expCfg.dataFileName + '_' + '.txt', 'w')
                for line in data:
                    dataFile.write("%.2f\t%.8f\t%.8f\t%.8f\t%.8f\t%.2f\t%.2f\t%0.5f\n" % tuple(line))
            elif expCfg.sequence == 'Ramseyseq':
                data = np.zeros([i_scanPoint, 8])
                data[:, 0] = x_data[0:i_scanPoint]
                data[:, 1] = meanSignalCurrentRun[0:i_scanPoint]
                data[:, 2] = meanBackgroundCurrentRun[0:i_scanPoint]
                data[:, 3] = f_Rabi_data[0:i_scanPoint]
                data[:, 4] = f_Rabi_sigma_data[0:i_scanPoint]
                data[:, 5] = T2star_data[0:i_scanPoint]
                data[:, 6] = T2star_sigma_data[0:i_scanPoint]
                data[:, 7] = time_array[0:i_scanPoint]
                dataFile = open(expCfg.dataFileName + '_' + '.txt', 'w')
                for line in data:
                    dataFile.write("%.2f\t%.8f\t%.8f\t%.10f\t%.10f\t%.5f\t%.5f\t%0.5f\n" % tuple(line))
            elif expCfg.sequence == 'T2seq':
                data = np.zeros([i_scanPoint, 8])
                data[:, 0] = x_data[0:i_scanPoint]
                data[:, 1] = meanSignalCurrentRun[0:i_scanPoint]
                data[:, 2] = meanBackgroundCurrentRun[0:i_scanPoint]
                data[:, 3] = T2_data[0:i_scanPoint]
                data[:, 4] = T2_sigma_data[0:i_scanPoint]
                data[:, 5] = p_data[0:i_scanPoint]
                data[:, 6] = p_sigma_data[0:i_scanPoint]
                data[:, 7] = time_array[0:i_scanPoint]
                dataFile = open(expCfg.dataFileName + '_' + str(xrun) + '.txt', 'w')
                for line in data:
                    dataFile.write("%.3f\t%.8f\t%.8f\t%.4f\t%.4f\t%0.4f\t%0.4f\t%0.5f\n" % tuple(line))
            elif expCfg.sequence == 'T1seq':
                data = np.zeros([i_scanPoint, 6])
                data[:, 0] = x_data[0:i_scanPoint]
                data[:, 1] = meanSignalCurrentRun[0:i_scanPoint]
                data[:, 2] = meanBackgroundCurrentRun[0:i_scanPoint]
                data[:, 3] = T1_data[0:i_scanPoint]
                data[:, 4] = T1_sigma_data[0:i_scanPoint]
                data[:, 5] = time_array[0:i_scanPoint]
                dataFile = open(expCfg.dataFileName + '_' + str(xrun) + '.txt', 'w')
                for line in data:
                    dataFile.write("%.3f\t%.8f\t%.8f\t%.5f\t%.5f\t%0.5f\n" % tuple(line))
            dataFile.close()

            # save configuration file
            with open(expConfigFile + '.py') as f:
                configdetails = f.read()
                f.close
            paramFile = open(expCfg.paramFileName + '_' + '.txt', 'w')
            paramFile.write(configdetails)
            paramFile.write('\n')
            paramFile.write('total time: ' + str(current_time) + ' mins')
            paramFile.write('\n' + 'mean: ' + np.array_str(params_current))
            paramFile.write('\n' + 'sigma: ' + np.array_str(sigma_current))
            paramFile.close()
        
        #create plot for displaying data....
        plt.ion() #turn on interactive mode
        fig, axs = plt.subplots(2,2, layout="constrained", figsize = (10,8))
        axs = axs.flatten()
        lines = []
        titlearray = ['ODMR', 'PDMR', 'Signal Counts', 'Background Counts' ]
        k=0
        for ax in axs:
            line, = ax.plot([],[], linewidth=0, marker='+')
            lines.append(line)
            # ax.set_xlim(expCfg.scannedParam[0], expCfg.scannedParam[-1])
            ax.set_xlabel(expCfg.xAxisLabel)
            ax.set_title(titlearray[k])
            k += 1

        #create OBED - this also generates arrays for storing parameters
        obed = OBED(expCfg=expCfg)

        #select experiment control (timed or by # of epochs...)
        randomselect = False
        print('Random? ', randomselect)

        #trackers and flags
        current_time = 0 #keep track if experiment time
        i_scanPoint = 0 #keep track of number of scan points
        start_time = time.perf_counter() #get current time
        last_drift_correction = start_time #this a flag used if using drift correction based on time

        #Setup what will govern the experiment
        if expCfg.timeLimited: #if we want a timed run 
            experimentLimit = expCfg.expTime
            tracker = current_time
        else:
            experimentLimit = expCfg.N_scanPts  #if we want run by # of scan points
            tracker = i_scanPoint

        #######################################################################################################################################################################################
#start the experiment...
        while tracker < experimentLimit:
            print('Scan Point: %i of %i' % (i_scanPoint + 1, expCfg.N_scanPts))

            #get new setting...
            if randomselect:
                newsetting = obed.random_setting()
            else:
                if expCfg.scannedExperiment:
                    newsetting = [expCfg.scannedParam[i_scanPoint]] #only will currently work with expCfg.timeLimited false!!!
                else: 	
                    if expCfg.optimal:
                        newsetting = obed.opt_setting()
                    else:
                        newsetting = obed.good_setting(pickiness=expCfg.pickiness)

            # if expCfg.driftCorrect:
            # 	if expCfg.correctAfter >= (current_time - last_drift_correction):
            # 		x_current, y_current, z_current = fixDrift(x_current, y_current, z_current, expCfg.deltaX, expCfg.deltaY, expCfg.deltaZ, expCfg.xSteps, expCfg.ySteps, expCfg.zSteps)
            # 		last_drift_correction = current_time #update the time we last did the correction
            # 		print('drift corrected!')

            #setup next iteration (e.g. for ESR experiment, change microwave frequency; others, reprogram pulseblaster with new delay iff a new delay is select (ie if OBED selects the same delay, we will not reprogram...))
            if expCfg.sequence in ['ESRseq','ESRpulsedseq', 'ESRpulsedrepsseq']:
                siggen.set_frequency(sg.CH2, newsetting[0]) #here we want to set the frequency - the "newsetting" is for delta_f
                mixer.set_frequency(newsetting[0])  # sets filters
            else:
                seqArgList[0] = newsetting[0] #update the sequence argument
                channels, duration = pulsebuilder.makeSequence(expCfg.sequence, seqArgList) #generate pulse sequence
                for channel, pattern in channels.items(): #iterate over the channels
                    channel = int(eval(channel)) #pulling the dict key and evaluating as labelled in connectionConfig
                    sequence.setDigital(channel=channel, channel_sequence=pattern)
                #now stream it
                ps.stream(seq=sequence, n_runs=-1)  #repeat indefinitely!

            #read data
            data = reader.read(expCfg.N_samples) #the DAQ will read in N_samples
            
            #Extract signal and background counts
            pdmr = data[0]
            sig = data[1]
            bkgnd = data[2] 

            #if some error in reading occurs, we just remeasure at same scan point...
            while bkgnd == 0:
                print("remeasuring..there may be an issue as no counts were detected.")
                data = reader.read(expCfg.N_samples) #the DAQ will read in N_samples
                pdmr = data[0]
                sig = data[1]
                bkgnd = data[2] 

            # #calculate contrast
            # if expCfg.sequence in ['T2seq', 'T1seq', 'Ramseyseq']:  #the T2, T1 sequence uses different visibility definition...
            # 	c = (sig - bkgnd) / (sig + bkgnd)
            # else:
            # 	c = sig/bkgnd

            c = sig/bkgnd

            #Make array of signal, background, and contrast
            meanSignalCurrentRun[i_scanPoint] = sig
            meanBackgroundCurrentRun[i_scanPoint] = bkgnd
            contrastCurrentRun[i_scanPoint] = c
            meanpdmrCurrentRun[i_scanPoint] = pdmr


            # #Put data into arrays  --- if you want data printed out, do it here
            if expCfg.sequence in ['ESRseq', 'ESRpulsedseq', 'ESRpulsedrepsseq']:
                if expCfg.n_peaks == 1:
                    sigma_current = obed.std()
                    params_current = obed.mean()
                    print('frequency: ', round((params_current[0])/1e9, 3))
                    # print('sigma: ', round(sigma_current[0]/1e9, 3))
                    x_data[i_scanPoint] = newsetting[0]
                    sigma[i_scanPoint] = sigma_current[0]
                    fdata[i_scanPoint] = params_current[0]
                elif expCfg.n_peaks == 2:
                    sigma_current = obed.std()
                    params_current = obed.mean()
                    print('frequency: ', np.round((params_current[0:expCfg.n_peaks]+expCfg.f_center) / 1e9, 5))
                    print('sigma: ', np.round((sigma_current[0:expCfg.n_peaks+1])/1e9, 5))
                    print()
                    x_data[i_scanPoint] = newsetting[0]
                    sigma1[i_scanPoint] = sigma_current[0]
                    sigma2[i_scanPoint] = sigma_current[1]
                    f1data[i_scanPoint] = params_current[0]
                    f2data[i_scanPoint] = params_current[1]
                elif expCfg.n_peaks == 4:
                    sigma_current = obed.std()
                    params_current = obed.mean()
                    x_data[i_scanPoint] = newsetting[0]
                    sigma1[i_scanPoint] = sigma_current[0]
                    sigma2[i_scanPoint] = sigma_current[1]
                    sigma3[i_scanPoint] = sigma_current[2]
                    sigma4[i_scanPoint] = sigma_current[3]
                    f1data[i_scanPoint] = params_current[0]
                    f2data[i_scanPoint] = params_current[1]
                    f3data[i_scanPoint] = params_current[2]
                    f4data[i_scanPoint] = params_current[3]
            elif expCfg.sequence == 'RabiSeq':
                x_data[i_scanPoint] = newsetting[0]
                params_current = obed.mean()
                sigma_current = obed.std()
                f_Rabi_data[i_scanPoint] = params_current[0]
                f_Rabi_sigma_data[i_scanPoint] = sigma_current[0]
                T2star_data[i_scanPoint] = params_current[1]
                T2star_sigma_data[i_scanPoint] = sigma_current[1]
                print('T1rho:  ', (round(params_current[1]), round(sigma_current[1])))
                print('Rabi Freq:  ', (round(params_current[0],5), round(sigma_current[0],5)))
            elif expCfg.sequence == 'Ramseyseq':
                x_data[i_scanPoint] = newsetting[0]
                params_current = obed.mean()
                sigma_current = obed.std()
                f_Rabi_data[i_scanPoint] = params_current[0]
                f_Rabi_sigma_data[i_scanPoint] = sigma_current[0]
                T2star_data[i_scanPoint] = params_current[4]
                T2star_sigma_data[i_scanPoint] = sigma_current[4]
                print('T2star:  ', (round(params_current[4]), round(sigma_current[4])))
                print('Ramesey Freq:  ', (round(params_current[0],5), round(sigma_current[0],5)))
            elif expCfg.sequence == 'T2seq':
                x_data[i_scanPoint] = newsetting[0]
                params_current = obed.mean()
                sigma_current = obed.std()
                T2_data[i_scanPoint] = params_current[0]
                T2_sigma_data[i_scanPoint] = sigma_current[0]
                p_data[i_scanPoint] = params_current[3]
                p_sigma_data[i_scanPoint] = sigma_current[3]
                # print('Delay (ns): ', newsetting[0])
                # print('T2: ', (round(params_current[0]), round(sigma_current[0])))
                # print('p: ', (round(params_current[3],2), round(sigma_current[3],2)))
            elif expCfg.sequence == 'T1seq':
                x_data[i_scanPoint] = newsetting[0]
                params_current = obed.mean()
                sigma_current = obed.std()
                T1_data[i_scanPoint] = params_current[0]
                T1_sigma_data[i_scanPoint] = sigma_current[0]
                print('Delay (us): ', round(newsetting[0]/1000, 3))
                print('T1: ', (round(params_current[0])/ms, round(sigma_current[0])/ms))


            #update plot result every 10 epochs or at the end of the scan ...
            if expCfg.livePlotUpdate and (i_scanPoint%5==0 or i_scanPoint+1==expCfg.N_scanPts):

                dataUnsortedODMR = np.transpose(np.array([x_data[0:i_scanPoint], contrastCurrentRun[0:i_scanPoint]]))
                sortingIndices = np.argsort(dataUnsortedODMR[:, 0])
                dataSorted = dataUnsortedODMR[sortingIndices]

                xValues = dataSorted[:, 0]
                contrast = dataSorted[:, 1]
                signal = meanSignalCurrentRun[sortingIndices]
                background = meanBackgroundCurrentRun[sortingIndices]
                pdmr = meanpdmrCurrentRun[sortingIndices]

                if i_scanPoint != 0:
                    curvefit.remove()
                #update data for plotting....
                lines[0].set_data(xValues, contrast)
                lines[1].set_data(xValues, pdmr)
                lines[2].set_data(xValues, signal)
                lines[3].set_data(xValues, background)

                currentpars = obed.mean()
                xarray = np.linspace(expCfg.scannedParam[0], expCfg.scannedParam[-1], 1000)

                #plot fit
                curvefit, = axs[0].plot(xarray, obed.model_function([xarray], [*currentpars], []), color='blue')

                xlims = axs[0].get_xlim()
                for ax in axs:
                    ax.set_xlim(xlims)
                    ax.relim()
                    ax.autoscale_view(scaley=True)
                fig.canvas.draw()
                fig.canvas.flush_events()
                
                plt.pause(0.005) #give time to update plot so it does not freak out...


            # Adaptive measurement --- first package result and then update obed...
            if expCfg.noiseunknown:
                measurement = (newsetting, c)
            else:
                measurement = (newsetting, c, expCfg.noiselevel)
            obed.pdf_update(measurement)

            #update trackers
            current_time = (time.perf_counter() - start_time)/60
            time_array[i_scanPoint] = current_time
            i_scanPoint += 1
            if expCfg.timeLimited:
                tracker = current_time
            else:
                tracker = i_scanPoint

        #calculate total experiment time
        end_time = time.perf_counter()
        total_time_mins = (end_time - start_time)/60 # convert from s to minutes...

        print(params_current) #print out measurement results
        print(sigma_current)
        datasave()
        #

        if expCfg.sequence == 'RabiSeq':
            pi_pulse = round(1/(2*f_Rabi_data[i_scanPoint-1]))
            print()
            print('Pi pulse: ', pi_pulse)

        #Turn off RF generator
        siggen.enable_power_output(sg.CH2, sg.POWER_OUTPUT_DISABLED)
        siggen.close()

        #Close mixer
        mixer.close()

        #Close the PS
        ps.reset()

        #Close DAQ
        write_task_FSM.close()
        reader.close()

        #show plot after stopping measurement so everything turns off at the end without closing out plot...
        plt.show(block=True)

    except KeyboardInterrupt:
        print('User cancelled. Quitting...')
        print(params_current)
        print(sigma_current)
        datasave()
        #Turn off everything even when cancelling run
        siggen.enable_power_output(sg.CH2, sg.POWER_OUTPUT_DISABLED)
        siggen.close()
        mixer.close()
        write_task_FSM.close()
        reader.close()
        ps.reset()

        sys.exit()

    #use during normal circumstances except when actively testing - if any errors everything will shut down, but without any error codes...
    except Exception as excpt:
        print('Error... Quitting...Exception details:', type(excpt).__name__, '.', excpt)
        datasave()
        #Turn off everything even when cancelling run
        siggen.enable_power_output(sg.CH2, sg.POWER_OUTPUT_DISABLED)
        siggen.close()
        mixer.close()
        write_task_FSM.close()
        reader.close()
 
        sys.exit()


if __name__ == "__main__":
    if len(sys.argv)>1 and (sys.argv[1] in ['ESRconfig','Rabiconfig','T1config','T2config','XY8config','correlSpecconfig', 'optimReadoutDelay', 'Ramseyconfig', 'ESRpulsedconfig', 'ESRpulsedrepconfig']):
        expConfigFile=sys.argv[1]
    else:
        print('Usage: python mainControl.py <ESRconfig|Rabiconfig|T1config|T2config|XY8config|correlSpecconfig|optimReadoutDelay|Ramseyconfig>')
        sys.exit()
        
    runExperiment(expConfigFile)

